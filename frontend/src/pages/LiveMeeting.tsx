import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { spokenOwner } from '../lib/voiceAnswer'
import { RoomSignal, Preparation } from '../components/Studio'
import { LocalDictation, type DictationPhase } from '../components/LocalDictation'
import { api } from '../api'
import { liveApi } from '../api/live'
import { useToast } from '../components/ToastContainer'
import { useMockMode } from '../hooks/useMockMode'
import { useMicCapture, type MicChunk } from '../hooks/useMicCapture'
import { useAgentVoice } from '../hooks/useAgentVoice'
import type { AgentMode, AgentQuestion, Frequency, LiveProposal, LiveState, Segment } from '../types/live'

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/
const DEMO_MEMBERS = [
  { name: 'Sara', email: 'sara.test@example.invalid', role: 'Analyste' },
  { name: 'Youssef', email: 'youssef.test@example.invalid', role: 'Développeur' },
  { name: 'Fatima', email: 'fatima.test@example.invalid', role: 'Responsable qualité' },
]

export function LiveMeeting() {
  const { id } = useParams()
  const { isMockMode } = useMockMode()
  if (isMockMode) {
    return (
      <div className="card"><div className="card-content">
        <h1 className="page-title">Réunion en direct</h1>
        <p className="form-hint">Le mode Mock est actif : la réunion en direct nécessite l'API réelle (bouton « Mock » en haut à droite).</p>
      </div></div>
    )
  }
  return id ? <LiveRoom key={id} meetingId={id} /> : <LiveSetup />
}

/* ------------------------------------------------------------------ préparation */

interface Member { name: string; email: string; role: string }

function LiveSetup() {
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [title, setTitle] = useState('')
  const [members, setMembers] = useState<Member[]>([{ name: '', email: '', role: '' }])
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])

  const update = (index: number, patch: Partial<Member>) =>
    setMembers(prev => prev.map((m, i) => (i === index ? { ...m, ...patch } : m)))

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    const filled = members.filter(m => m.name.trim())
    const problems: string[] = []
    if (!title.trim()) problems.push('Le titre est requis')
    if (!filled.length) problems.push('Au moins un participant est requis')
    filled.forEach(m => {
      if (m.email.trim() && !EMAIL_RE.test(m.email.trim())) problems.push(`E-mail invalide pour ${m.name}`)
    })
    setErrors(problems)
    if (problems.length) return
    try {
      setBusy(true)
      const meeting = await api.meetings.create({ title: title.trim(), transcript: '', participants: filled.map(m => m.name.trim()) })
      const seeded = await liveApi.participants.list(meeting.id)
      for (const m of filled) {
        const record = seeded.items.find(p => p.full_name.toLowerCase() === m.name.trim().toLowerCase())
        if (record) {
          await liveApi.participants.patch(meeting.id, record.id, { email: m.email.trim() || null, role: m.role.trim(), attendance: 'present' })
        }
      }
      navigate(`/meetings/${meeting.id}/live`)
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Création impossible' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="prepare">
      <div className="page-header">
        <div>
          <h1 className="page-title">Réunion en direct</h1>
          <p className="page-subtitle">Nommez votre réunion et ajoutez les personnes qui y participent.</p>
        </div>
      </div>
      <Preparation title={title} names={members.map(m=>m.name)}/>
      <div className="card">
        <form className="card-content" onSubmit={submit} noValidate>
          <div className="form-group">
            <label htmlFor="live-title" className="form-label">Titre de la réunion *</label>
            <input id="live-title" className="form-input" value={title} onChange={e => setTitle(e.target.value)} placeholder="ex: Point rapport mensuel" />
          </div>
          <div className="form-group">
            <label className="form-label">Participants (nom, e-mail facultatif, rôle)</label>
            {members.map((m, index) => (
              <div key={index} className="member-row">
                <input aria-label={`Nom ${index + 1}`} className="form-input" placeholder="Nom complet" value={m.name} onChange={e => update(index, { name: e.target.value })} />
                <input aria-label={`E-mail ${index + 1}`} className="form-input" placeholder="e-mail (test)" value={m.email} onChange={e => update(index, { email: e.target.value })} />
                <input aria-label={`Rôle ${index + 1}`} className="form-input" placeholder="Rôle" value={m.role} onChange={e => update(index, { role: e.target.value })} />
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setMembers(prev => prev.filter((_, i) => i !== index))} disabled={members.length === 1}>Retirer</button>
              </div>
            ))}
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => setMembers(prev => [...prev, { name: '', email: '', role: '' }])}>+ Ajouter</button>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setTitle('Démo : rapport, tableau de bord et validation'); setMembers(DEMO_MEMBERS) }}>
                Charger le scénario de démo (Sara, Youssef, Fatima)
              </button>
            </div>
            <div className="form-hint">Les adresses de démo utilisent le domaine réservé « .invalid » : aucun message ne peut partir vers une vraie boîte.</div>
          </div>
          {errors.length > 0 && <div className="form-error" role="alert">{errors.join(' · ')}</div>}
          <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? 'Création…' : 'Créer et ouvrir la salle'}</button>
        </form>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ salle live */

interface QueuedChunk { chunk: MicChunk; clientId: string; tries: number; questionId?: string }

function formatClock(iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function LiveRoom({ meetingId }: { meetingId: string }) {
  const { showToast } = useToast()
  const voice = useAgentVoice()
  const [state, setState] = useState<LiveState | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [connection, setConnection] = useState<'ok' | 'lost'>('ok')
  const [busy, setBusy] = useState(false)
  const [consent, setConsent] = useState(false)
  const [startMode, setStartMode] = useState<AgentMode>('chat')
  const [startFrequency, setStartFrequency] = useState<Frequency>('normal')
  const [sttNotice, setSttNotice] = useState<string | null>(null)
  const [uploadBacklog, setUploadBacklog] = useState(0)
  const [reviewer, setReviewer] = useState(() => localStorage.getItem('m2a-reviewer') || 'Organisateur')
  const [manualText, setManualText] = useState('')
  const [dictation, setDictation] = useState<DictationPhase>('idle')
  const cancelDictation = useRef<() => void>(() => {})
  const [manualSpeaker, setManualSpeaker] = useState('')

  const stateRef = useRef<LiveState | null>(null)
  stateRef.current = state
  const queueRef = useRef<QueuedChunk[]>([])
  const drainingRef = useRef(false)
  const counterRef = useRef(0)
  const runIdRef = useRef(Math.random().toString(36).slice(2, 8))
  const newQuestion = useRef<string | null>(null)
  const replyWindow = useRef({ id: '', until: 0 })
  const analyzingRef = useRef(false)

  const refresh = useCallback(async () => {
    try {
      const next = await liveApi.state(meetingId)
      setState(next)
      setConnection('ok')
      setLoadError(null)
      return next
    } catch (err) {
      if (stateRef.current) setConnection('lost')
      else setLoadError(err instanceof Error ? err.message : 'Chargement impossible')
      return null
    }
  }, [meetingId])

  const answerQuestion = useCallback(async (question: AgentQuestion, text: string, by: string) => {
    try {
      const done = await liveApi.answer(meetingId, question.id, text, by)
      showToast({ type: done.resolved ? 'success' : 'info', title: 'Agent', message: done.agent_reply ?? 'Réponse enregistrée' })
      await refresh()
    } catch (err) {
      showToast({ type: 'error', title: 'Réponse refusée', message: err instanceof Error ? err.message : 'Erreur' })
    }
  }, [meetingId, refresh, showToast])

  /* --- envoi audio : file séquentielle, relances, reprise après coupure --- */
  const drain = useCallback(async () => {
    if (drainingRef.current) return
    drainingRef.current = true
    try {
      while (queueRef.current.length) {
        const item = queueRef.current[0]
        try {
          const result = await liveApi.postAudio(meetingId, item.chunk.wav, item.clientId, item.chunk.startMs, voice.isSpeaking())
          queueRef.current.shift()
          setConnection('ok')
          setSttNotice(null)
          const pending = stateRef.current?.questions.find(q => q.status === 'pending')
          const current = stateRef.current
          if (pending && item.questionId === pending.id && pending.kind === 'assignee'
              && current?.session?.agent_mode === 'voice' && current.session.agent_enabled
              && current.session.status === 'active') {
            const reply = result.segments.map(segment => segment.text).join(' ')
            if (spokenOwner(reply, current.participants)) {
              replyWindow.current.until = 0
              await answerQuestion(pending, reply, result.segments[0]?.speaker || 'Participant (voix)')
            }
          }
          if (result.segments.length) void refresh()
        } catch (err) {
          const message = err instanceof Error ? err.message : ''
          if (/unavailable|installé|désactivé|503|invalide|trop|format/i.test(message)) {
            queueRef.current.shift()
            setSttNotice(`Transcription audio indisponible : ${message}. Utilisez la saisie manuelle.`)
          } else {
            item.tries += 1
            setConnection('lost')
            if (item.tries >= 6) queueRef.current.shift()
            break
          }
        }
      }
    } finally {
      setUploadBacklog(queueRef.current.length)
      drainingRef.current = false
    }
  }, [meetingId, voice, refresh, answerQuestion])

  const mic = useMicCapture({
    muted: () => voice.isSpeaking(),
    onChunk: chunk => {
      counterRef.current += 1
      if (queueRef.current.length >= 20) queueRef.current.shift()
      const { id, until } = replyWindow.current
      queueRef.current.push({ chunk, questionId: Date.now() < until ? id : undefined, clientId: `${runIdRef.current}-${counterRef.current}`, tries: 0 })
      setUploadBacklog(queueRef.current.length)
      void drain()
    },
  })

  useEffect(() => { void refresh() }, [refresh])
  useEffect(() => {
    const timer = window.setInterval(() => { void refresh(); if (queueRef.current.length) void drain() }, 3000)
    const online = () => { void refresh(); void drain() }
    window.addEventListener('online', online)
    return () => { window.clearInterval(timer); window.removeEventListener('online', online) }
  }, [refresh, drain])

  const status = state?.session?.status
  const agentMode = state?.session?.agent_mode ?? 'chat'

  /* --- analyse incrémentale (anti-rebond côté serveur) --- */
  useEffect(() => {
    if (status !== 'active') return
    const timer = window.setInterval(async () => {
      if (analyzingRef.current) return
      analyzingRef.current = true
      try {
        const result = await liveApi.analyze(meetingId, false)
        if (result.question && agentMode === 'voice') newQuestion.current = result.question.id
        if (result.analysis.status === 'ran' || result.question) await refresh()
      } catch { /* le prochain tour réessaiera */ } finally { analyzingRef.current = false }
    }, 5000)
    return () => window.clearInterval(timer)
  }, [status, meetingId, refresh, agentMode])

  /* --- agent vocal : lit les nouvelles questions à voix haute --- */
  useEffect(() => {
    if (!state?.session || agentMode !== 'voice' || !state.session.agent_enabled || status !== 'active') return
    const pending = state.questions.find(q => q.status === 'pending')
    if (!pending || pending.id !== newQuestion.current || pending.kind === 'confirm') return
    newQuestion.current = null
    cancelDictation.current()
    if (voice.supported) voice.speak(pending.text, () => {
      replyWindow.current = { id: pending.id, until: Date.now() + 20000 }
    })
  }, [state, agentMode, status, voice])

  // Annulation uniquement au démontage : la référence évite de dépendre de
  // l'identité de l'objet `voice` (sinon chaque rendu couperait la voix).
  const voiceCancelRef = useRef(voice.cancel)
  voiceCancelRef.current = voice.cancel
  useEffect(() => () => voiceCancelRef.current(), [])

  const transcriptEnd = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const panel=transcriptEnd.current?.parentElement
    if(panel)panel.scrollTop=panel.scrollHeight
  }, [state?.segments.length])

  /* --- commandes de session --- */
  const run = async (task: () => Promise<void>) => {
    try { setBusy(true); await task() } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Action impossible' })
    } finally { setBusy(false) }
  }

  const startSession = () => run(async () => {
    const next = await liveApi.start(meetingId, { mic_consent: consent, agent_mode: startMode, agent_frequency: startFrequency, agent_enabled: true })
    setState(next)
    if (next.stt.available && !(await mic.start())) {
      showToast({ type: 'warning', title: 'Micro indisponible', message: 'La session reste ouverte en saisie manuelle.', duration: 8000 })
    }
  })
  const enableMic = () => run(async () => { if (await mic.start() && status === 'paused') mic.setPaused(true) })
  const pause = () => run(async () => { cancelDictation.current(); mic.setPaused(true); setState(await liveApi.pause(meetingId)) })
  const resume = () => run(async () => { setState(await liveApi.resume(meetingId)); mic.setPaused(false) })
  const stop = () => run(async () => {
    cancelDictation.current(); mic.stop(); voice.cancel()
    setState(await liveApi.stop(meetingId))
    showToast({ type: 'success', title: 'Réunion arrêtée', message: 'Passez à la revue finale pour valider les tâches.' })
  })

  const addManual = (event: React.FormEvent) => {
    event.preventDefault()
    const text = manualText.trim()
    if (!text || busy || dictation !== 'idle' || status !== 'active') return
    void run(async () => {
      counterRef.current += 1
      await liveApi.addSegment(meetingId, { client_id: `${runIdRef.current}-m${counterRef.current}`, text, speaker: manualSpeaker || null })
      setManualText('')
      await refresh()
      void liveApi.analyze(meetingId, false).then(result => {
        if (result.question && agentMode === 'voice') newQuestion.current = result.question.id
        return refresh()
      }).catch(() => undefined)
    })
  }

  const participants = state?.participants ?? []
  const pendingProposals = useMemo(() => (state?.proposals ?? []).filter(p => p.status === 'PROPOSED'), [state])
  const decidedProposals = useMemo(() => (state?.proposals ?? []).filter(p => p.status !== 'PROPOSED'), [state])

  if (loadError) return <div className="error-state" role="alert">{loadError}</div>
  if (!state) return <div className="loading-state"><div className="spinner" /><span>Chargement de la salle…</span></div>

  const session = state.session
  const recording = Boolean(mic.active && status === 'active')

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{state.title}</h1>
          <p className="page-subtitle">Relisez les extraits et confirmez les propositions avant de créer les tâches.</p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <Link className="btn btn-secondary" to={`/meetings/${meetingId}/review`}>Revue finale et notifications</Link>
        </div>
      </div>

      <RoomSignal state={state} level={recording?mic.level:0}/>
      {/* Indicateur d'enregistrement + commandes */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-content">
          <div className="rec-bar">
            <div className={`rec-indicator ${recording || dictation === 'listening' ? 'rec-on' : status === 'paused' ? 'rec-paused' : ''}`} role="status" aria-live="polite">
              <span className="rec-dot" aria-hidden="true" />
              <strong>
                {!session ? 'Session non démarrée'
                  : status === 'stopped' ? 'Réunion terminée'
                  : status === 'paused' ? 'EN PAUSE — le micro est ignoré'
                  : recording ? 'ENREGISTREMENT EN COURS (micro actif)'
                  : dictation === 'listening' ? 'Micro actif · Dictée française'
                  : dictation === 'waiting' ? 'En attente du micro…'
                  : dictation === 'finishing' ? 'Finalisation de la dictée…'
                  : 'Micro coupé · Saisie disponible'}
              </strong>
              {recording && <span className="level-bar" aria-label="Niveau du micro"><span style={{ width: `${Math.round(mic.level * 100)}%` }} /></span>}
            </div>
            <div className="rec-controls">
              {session && status === 'active' && <button className="btn btn-secondary" onClick={pause} disabled={busy}>Pause</button>}
              {session && status === 'paused' && <button className="btn btn-primary" onClick={resume} disabled={busy}>Reprendre</button>}
              {state.stt.available && session && status !== 'stopped' && !mic.active && <button className="btn btn-secondary" onClick={enableMic} disabled={busy}>Activer le micro</button>}
              {session && status !== 'stopped' && <button className="btn btn-danger" onClick={stop} disabled={busy}>Arrêter la réunion</button>}
            </div>
          </div>

          {(!session || status === 'stopped') && (
            <div className="consent-box">
              {state.stt.available && <label className="consent-line">
                <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
                <span>
                  J'autorise explicitement l'usage du micro pour cette réunion. L'audio est traité en mémoire par le moteur
                  local et <strong>n'est jamais enregistré</strong> ; seule la transcription texte est conservée.
                </span>
              </label>}
              <div className="start-options">
                <label>Agent&nbsp;
                  <select className="form-input" value={startMode} onChange={e => setStartMode(e.target.value as AgentMode)}>
                    <option value="chat">Chat (texte)</option><option value="voice">Voix</option>
                  </select>
                </label>
                <label>Fréquence des questions&nbsp;
                  <select className="form-input" value={startFrequency} onChange={e => setStartFrequency(e.target.value as Frequency)}>
                    <option value="low">Faible</option><option value="normal">Normale</option><option value="high">Élevée</option>
                  </select>
                </label>
                <button className="btn btn-primary" disabled={(state.stt.available && !consent) || busy} onClick={startSession}>
                  {status === 'stopped' ? 'Rouvrir la réunion' : 'Démarrer la réunion'}
                </button>
              </div>
            </div>
          )}

          {state.stt.available && session && status !== 'stopped' && !mic.active && !mic.error && (
            <p className="form-hint">Le micro n'est pas actif (nouvelle page ou reprise de session) : cliquez sur « Activer le micro » — le navigateur redemandera votre autorisation.</p>
          )}
          {mic.error && <div className="notice notice-warning" role="alert">{mic.error}</div>}
          {sttNotice && <div className="notice notice-warning" role="alert">{sttNotice}</div>}
          {!state.stt.available && !session && <div className="notice notice-info">Démarrez la réunion pour accéder à la dictée française sur navigateur compatible ou saisir le texte.</div>}
          {connection === 'lost' && <div className="notice notice-danger" role="alert">Connexion au serveur perdue — reprise automatique ({uploadBacklog} extrait(s) audio en attente).</div>}
        </div>
      </div>

      <div className="live-grid">
        {/* Colonne gauche : transcription */}
        <div className="card">
          <div className="card-header"><h2 className="card-title">Transcription</h2><span className="badge badge-gray">{state.segments.length} segment(s)</span></div>
          <div className="card-content">
            <div className="transcript" aria-live="polite">
              {state.segments.length === 0 && <div className="empty-state">Aucun segment pour l'instant. Parlez, ou saisissez une phrase ci-dessous.</div>}
              {state.segments.map(seg => (
                <SegmentRow key={seg.id} seg={seg} participants={participants} meetingId={meetingId} disabled={status === 'stopped'} onChanged={refresh} />
              ))}
              <div ref={transcriptEnd} />
            </div>
            {!state.stt.available && status === 'active' && !voice.speaking && (
              <LocalDictation key={meetingId} phase={dictation} onPhase={setDictation} busy={busy} cancelRef={cancelDictation} onDraft={text => setManualText(prev => [prev, text].filter(Boolean).join(' '))} />
            )}
            <form className="manual-form" onSubmit={addManual}>
              <select aria-label="Locuteur" className="form-input" value={manualSpeaker} onChange={e => setManualSpeaker(e.target.value)} disabled={status !== 'active'}>
                <option value="">Locuteur non identifié</option>
                {participants.map(name => <option key={name} value={name}>{name}</option>)}
              </select>
              <textarea rows={3} aria-label="Saisie manuelle" className="form-input" placeholder={status === 'active' ? 'Brouillon · Saisissez ou corrigez le texte…' : 'Démarrez la réunion pour saisir du texte'}
                value={manualText} onChange={e => setManualText(e.target.value)} disabled={status !== 'active' || busy} />
              <button className="btn btn-primary" type="submit" disabled={status !== 'active' || !manualText.trim() || dictation !== 'idle' || busy}>Ajouter</button>
            </form>
            <p className="form-hint">Les locuteurs ne sont jamais devinés : la voix est transcrite sans identité ; associez un participant à chaque segment pour qu'il soit pris en compte.</p>
          </div>
        </div>

        {/* Colonne droite : propositions, insights, agent */}
        <div className="live-side">
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Propositions détectées</h2>
              <span className="badge badge-warning">{pendingProposals.length} non confirmée(s)</span>
            </div>
            <div className="card-content">
              <div className="form-group">
                <label className="form-label" htmlFor="reviewer">Approuvé par</label>
                <input id="reviewer" className="form-input" value={reviewer} onChange={e => { setReviewer(e.target.value); localStorage.setItem('m2a-reviewer', e.target.value) }} />
              </div>
              {session && <p className="form-hint">Analyse · {session.analysis_status === 'fallback_rules' ? `repli règles (${session.analysis_error ?? 'LLM indisponible'})` : session.analysis_status === 'ok' ? 'terminée' : session.analysis_status === 'running' ? 'en cours' : session.analysis_status === 'error' ? 'indisponible' : 'en attente'}</p>}
              {pendingProposals.length === 0 && <div className="empty-state">Aucune proposition en attente. L'IA ne crée jamais de tâche seule.</div>}
              {pendingProposals.map(p => (
                <ProposalCard key={p.id} proposal={p} participants={participants} reviewer={reviewer} onChanged={refresh} />
              ))}
              {decidedProposals.length > 0 && (
                <details><summary>Décidées ({decidedProposals.length})</summary>
                  {decidedProposals.map(p => (
                    <div key={p.id} className="decided-row">
                      <span className={`badge ${p.status === 'APPROVED' ? 'badge-success' : 'badge-gray'}`}>{p.status === 'APPROVED' ? 'Approuvée' : 'Rejetée'}</span> {p.text}{p.assignee ? ` — ${p.assignee}` : ''}
                    </div>
                  ))}
                </details>
              )}
            </div>
          </div>

          {state.insights.length > 0 && (
            <div className="card">
              <div className="card-header"><h2 className="card-title">Décisions et blocages</h2></div>
              <div className="card-content">
                {state.insights.map(item => (
                  <div key={item.id} className="decided-row">
                    <span className={`badge ${item.kind === 'blocker' ? 'badge-danger' : 'badge-info'}`}>{({ decision: 'Décision', blocker: 'Blocage', completed: 'Travail déclaré terminé', superseded: 'Choix remplacé' })[item.kind]}</span> {item.text}
                    <div className="form-hint">Information détectée — à valider, jamais une tâche automatique.</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <AgentPanel state={state} meetingId={meetingId} voiceSupported={voice.supported} speaking={voice.speaking}
            onChanged={refresh} onAnswer={answerQuestion} onStop={voice.cancel} />
        </div>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ segment */

function SegmentRow({ seg, participants, meetingId, disabled, onChanged }: {
  seg: Segment; participants: string[]; meetingId: string; disabled: boolean; onChanged: () => Promise<unknown>
}) {
  const { showToast } = useToast()
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(seg.text)

  const save = async (patch: { text?: string; speaker?: string | null }) => {
    try {
      await liveApi.patchSegment(meetingId, seg.id, patch)
      // Texte corrigé : on ré-analyse ce segment (les doublons sont filtrés côté serveur).
      if (patch.text !== undefined && patch.text !== seg.text) await liveApi.analyze(meetingId, true, [seg.id])
      await onChanged()
    } catch (err) {
      showToast({ type: 'error', title: 'Correction refusée', message: err instanceof Error ? err.message : 'Erreur' })
    }
  }
  return (
    <div className={`segment ${seg.speaker ? '' : 'segment-unknown'}`}>
      <div className="segment-meta">
        <span className="segment-time">{formatClock(seg.created_at)}</span>
        <select aria-label="Locuteur du segment" className="segment-speaker" value={seg.speaker ?? ''} disabled={disabled}
          onChange={e => void save({ speaker: e.target.value || null })}>
          <option value="">Locuteur non identifié</option>
          {participants.map(name => <option key={name} value={name}>{name}</option>)}
          {seg.speaker && !participants.includes(seg.speaker) && <option value={seg.speaker}>{seg.speaker}</option>}
        </select>
        <span className="badge badge-gray">{seg.source === 'stt' ? 'voix' : seg.source === 'manual' ? 'saisie' : 'réponse'}</span>
        {seg.edited && <span className="badge badge-info">corrigé</span>}
      </div>
      {editing ? (
        <div className="segment-edit">
          <textarea className="form-textarea" value={text} onChange={e => setText(e.target.value)} rows={2} aria-label="Texte du segment" />
          <button className="btn btn-primary btn-sm" onClick={() => { void save({ text }); setEditing(false) }} disabled={!text.trim()}>Enregistrer</button>
          <button className="btn btn-ghost btn-sm" onClick={() => { setText(seg.text); setEditing(false) }}>Annuler</button>
        </div>
      ) : (
        <div className="segment-text">
          {seg.text}
          {!disabled && <button className="btn btn-ghost btn-sm" onClick={() => { setText(seg.text); setEditing(true) }}>Modifier</button>}
        </div>
      )}
    </div>
  )
}

/* ------------------------------------------------------------------ proposition */

function ProposalCard({ proposal, participants, reviewer, onChanged }: {
  proposal: LiveProposal; participants: string[]; reviewer: string; onChanged: () => Promise<unknown>
}) {
  const { showToast } = useToast()
  const [busy, setBusy] = useState(false)
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('Rejetée en réunion')
  const [title, setTitle] = useState(proposal.text)
  useEffect(() => setTitle(proposal.text), [proposal.text])

  const act = async (task: () => Promise<void>) => {
    try { setBusy(true); await task(); await onChanged() } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Action impossible' })
    } finally { setBusy(false) }
  }
  const confidence = proposal.confidence === null ? null : Math.round(proposal.confidence * 100)

  return (
    <div className="proposal-card live-proposal">
      <div className="proposal-header">
        <input aria-label="Titre de la proposition" className="form-input proposal-title-input" value={title} onChange={e => setTitle(e.target.value)}
          onBlur={() => { if (title.trim() && title !== proposal.text) void act(async () => { await api.proposals.update(proposal.id, { text: title.trim() }) }) }} />
        <div className="badge-stack">
          <span className="badge badge-warning">Non confirmée</span>
          {confidence !== null && <span className="badge badge-gray" title="Score heuristique (responsable, échéance, ambiguïté) — pas une probabilité">Confiance {confidence}%</span>}
        </div>
      </div>
      {proposal.evidence_text || proposal.source_quote ? <div className="proposal-source">« {proposal.source_quote} »</div> : null}
      <div className="form-hint">{proposal.engine === 'llm' ? 'LLM et règles de contrôle' : 'Extraction par règles'}</div>
      {proposal.uncertainty && <div className="form-hint">Incertitude : {proposal.uncertainty}</div>}
      {proposal.confirmed_by && <div className="form-hint">Précision confirmée à l'oral par {proposal.confirmed_by} (reste à approuver).</div>}
      <div className="proposal-fields">
        <label>Responsable
          <select className="form-input" value={proposal.assignee ?? ''} disabled={busy}
            onChange={e => void act(async () => { await api.proposals.update(proposal.id, { assignee: e.target.value }) })}>
            <option value="">— à définir —</option>
            {participants.map(name => <option key={name} value={name}>{name}</option>)}
          </select>
        </label>
        <label>Échéance
          <input type="date" className="form-input" value={proposal.due_date ?? ''} disabled={busy}
            onChange={e => void act(async () => { await api.proposals.update(proposal.id, { due_date: e.target.value || null }) })} />
        </label>
      </div>
      {rejecting ? (
        <div className="proposal-actions">
          <input aria-label="Motif du rejet" className="form-input" value={reason} onChange={e => setReason(e.target.value)} />
          <button className="btn btn-danger btn-sm" disabled={busy || !reason.trim()}
            onClick={() => void act(async () => { await api.proposals.reject(proposal.id, { reviewer: reviewer.trim() || 'Organisateur', reason: reason.trim() }); setRejecting(false) })}>Confirmer le rejet</button>
          <button className="btn btn-ghost btn-sm" onClick={() => setRejecting(false)}>Annuler</button>
        </div>
      ) : (
        <div className="proposal-actions">
          <button className="btn btn-success btn-sm" disabled={busy || !proposal.assignee || !reviewer.trim()}
            title={proposal.assignee ? 'Créer la tâche (approbation humaine)' : 'Choisissez un responsable avant d’approuver'}
            onClick={() => void act(async () => {
              await api.proposals.approve(proposal.id, { reviewer: reviewer.trim(), assignee: proposal.assignee as string, due_date: proposal.due_date })
              showToast({ type: 'success', title: 'Tâche créée', message: `Approuvée par ${reviewer.trim()}` })
            })}>Approuver</button>
          <button className="btn btn-secondary btn-sm" disabled={busy} onClick={() => setRejecting(true)}>Rejeter</button>
        </div>
      )}
    </div>
  )
}

/* ------------------------------------------------------------------ agent */

function AgentPanel({ state, meetingId, voiceSupported, speaking, onChanged, onAnswer, onStop }: {
  state: LiveState; meetingId: string; voiceSupported: boolean; speaking: boolean
  onChanged: () => Promise<unknown>; onAnswer: (q: AgentQuestion, text: string, by: string) => Promise<void>; onStop: () => void
}) {
  const { showToast } = useToast()
  const session = state.session
  const [answer, setAnswer] = useState('')
  const [by, setBy] = useState('')
  const pending = state.questions.find(q => q.status === 'pending')

  const update = async (body: Parameters<typeof liveApi.settings>[1]) => {
    try { await liveApi.settings(meetingId, body); await onChanged() } catch (err) {
      showToast({ type: 'error', title: 'Réglage refusé', message: err instanceof Error ? err.message : 'Erreur' })
    }
  }
  if (!session) {
    return <div className="card"><div className="card-header"><h2 className="card-title">Assistant de réunion</h2></div><div className="card-content"><p className="form-hint">Démarrez la réunion pour activer l'agent.</p></div></div>
  }
  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">Assistant de réunion</h2>
        <span className={`badge ${session.agent_enabled ? 'badge-success' : 'badge-gray'}`}>{session.agent_enabled ? 'actif' : 'muet'}</span>
      </div>
      <div className="card-content">
        <div className="agent-settings">
          <button className={`btn btn-sm ${session.agent_enabled ? 'btn-secondary' : 'btn-warning'}`} aria-pressed={!session.agent_enabled}
            onClick={() => { if (session.agent_enabled) onStop(); void update({ agent_enabled: !session.agent_enabled }) }}>
            {session.agent_enabled ? 'Couper l’agent' : 'Réactiver l’agent'}
          </button>
          <select aria-label="Mode de l'agent" className="form-input" value={session.agent_mode} onChange={e => void update({ agent_mode: e.target.value as AgentMode })}>
            <option value="chat">Mode chat</option><option value="voice">Mode voix</option>
          </select>
          <select aria-label="Fréquence des questions" className="form-input" value={session.agent_frequency} onChange={e => void update({ agent_frequency: e.target.value as Frequency })}>
            <option value="low">Questions rares</option><option value="normal">Fréquence normale</option><option value="high">Questions fréquentes</option>
          </select>
        </div>
        {session.agent_mode === 'voice' && !voiceSupported && <div className="notice notice-warning">La synthèse vocale n'est pas disponible dans ce navigateur : les questions restent affichées en texte.</div>}
        {session.agent_mode === 'voice' && speaking && <div className="notice notice-info" role="status">L'agent parle — le micro est ignoré pendant ce temps.</div>}
        <div className="chat" aria-live="polite">
          {state.questions.length === 0 && <div className="form-hint">Pas de question pour l'instant : l'agent n'intervient que si un responsable, une échéance ou une confirmation manque.</div>}
          {state.questions.map(q => (
            <div key={q.id}>
              <div className="bubble bubble-agent"><span className="bubble-who">Agent</span>{q.text}{q.status === 'dismissed' && <em> (ignorée)</em>}</div>
              {q.answer && <div className="bubble bubble-user"><span className="bubble-who">{q.answered_by}</span>{q.answer}</div>}
              {q.agent_reply && <div className="bubble bubble-agent"><span className="bubble-who">Agent</span>{q.agent_reply}</div>}
            </div>
          ))}
        </div>
        {pending && (
          <form className="chat-form" onSubmit={e => { e.preventDefault(); if (answer.trim()) { void onAnswer(pending, answer.trim(), by || 'Participant'); setAnswer('') } }}>
            <select aria-label="Répondant" className="form-input" value={by} onChange={e => setBy(e.target.value)}>
              <option value="">Répondant…</option>
              {state.participants.map(name => <option key={name} value={name}>{name}</option>)}
            </select>
            <input aria-label="Réponse à l'agent" className="form-input" value={answer} onChange={e => setAnswer(e.target.value)}
              placeholder={session.agent_mode === 'voice' ? 'Nom à voix haute ou réponse écrite…' : 'Votre réponse…'} />
            <button className="btn btn-primary btn-sm" type="submit" disabled={!answer.trim()}>Répondre</button>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => void liveApi.dismiss(meetingId, pending.id).then(onChanged)}>Ignorer</button>
          </form>
        )}
        <p className="form-hint">L'agent complète une proposition mais ne l'approuve jamais : seule l'approbation humaine crée une tâche.</p>
      </div>
    </div>
  )
}
