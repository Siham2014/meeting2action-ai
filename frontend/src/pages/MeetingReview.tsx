import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { liveApi } from '../api/live'
import { useToast } from '../components/ToastContainer'
import { useMockMode } from '../hooks/useMockMode'
import type { NotificationConfig, NotificationLogEntry, NotificationPreview, ReviewData, TeamMember } from '../types/live'

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/
const EVENT_LABELS: Record<string, string> = {
  'meeting.tasks_assigned': 'Tâches attribuées (compte rendu)',
  'action.updated': 'Mise à jour des tâches',
  'action.submitted': 'Tâches soumises pour revue',
  'action.approved': 'Tâches approuvées',
  'action.blocked': 'Tâches bloquées',
  'action.reminder': 'Rappel d’échéance',
}
const STATUS_BADGE: Record<string, string> = {
  sent: 'badge-success', simulated: 'badge-info', failed: 'badge-danger', skipped: 'badge-warning', pending: 'badge-gray',
}
const STATUS_LABEL: Record<string, string> = {
  sent: 'envoyé', simulated: 'simulé (aucun e-mail)', failed: 'échec', skipped: 'ignoré', pending: 'en cours',
}

export function MeetingReview() {
  const { id } = useParams()
  const { isMockMode } = useMockMode()
  if (isMockMode) {
    return <div className="card"><div className="card-content"><p className="form-hint">Le mode Mock est actif : cet écran nécessite l'API réelle.</p></div></div>
  }
  return id ? <ReviewRoom meetingId={id} /> : null
}

function ReviewRoom({ meetingId }: { meetingId: string }) {
  const { showToast } = useToast()
  const [members, setMembers] = useState<TeamMember[]>([])
  const [review, setReview] = useState<ReviewData | null>(null)
  const [config, setConfig] = useState<NotificationConfig | null>(null)
  const [eventType, setEventType] = useState('meeting.tasks_assigned')
  const [previews, setPreviews] = useState<NotificationPreview[]>([])
  const [selected, setSelected] = useState<Record<string, boolean>>({})
  const [history, setHistory] = useState<NotificationLogEntry[]>([])
  const [error, setError] = useState<string | null>(null)
  const [confirming, setConfirming] = useState(false)
  const [sending, setSending] = useState(false)
  const [lastResults, setLastResults] = useState<NotificationLogEntry[]>([])

  const loadId=useRef(0)
  const load = useCallback(async () => {
    const turn=++loadId.current
    try {
      // The first participants request can initialize an imported meeting.
      const m = await liveApi.participants.list(meetingId)
      if(turn!==loadId.current)return
      const [r, c, p, h] = await Promise.all([
        liveApi.review(meetingId), liveApi.notifications.config(),
        liveApi.notifications.preview(meetingId, eventType), liveApi.notifications.history(meetingId),
      ])
      if(turn!==loadId.current)return
      setMembers(m.items); setReview(r); setConfig(c); setPreviews(p.items); setHistory(h.items)
      setSelected(prev => Object.fromEntries(p.items.map(item => [item.participant_id, prev[item.participant_id] ?? item.will_send])))
      setError(null)
    } catch (err) {
      if(turn!==loadId.current)return
      setError(err instanceof Error ? err.message : 'Chargement impossible')
    }
  }, [meetingId, eventType])
  useEffect(() => {
    const timer=window.setTimeout(()=>void load(),0)
    return ()=>{window.clearTimeout(timer);loadId.current++}
  }, [load])

  const chosen = previews.filter(p => selected[p.participant_id] && p.will_send)

  const send = async () => {
    if (sending) return
    try {
      setSending(true)
      const response = await liveApi.notifications.send(meetingId, {
        event_type: eventType, participant_ids: chosen.map(p => p.participant_id), confirm: true,
      })
      setLastResults(response.results)
      showToast({ type: 'info', title: 'Notifications traitées', message: `${response.results.length} destinataire(s) — mode ${response.mode}` })
    } catch (err) {
      showToast({ type: 'error', title: 'Envoi refusé', message: err instanceof Error ? err.message : 'Erreur' })
    } finally {
      setSending(false); setConfirming(false); await load()
    }
  }

  if (error) return <div className="error-state" role="alert">{error}</div>
  if (!review || !config) return <div className="loading-state"><div className="spinner" /><span>Chargement…</span></div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{review.title}</h1>
          <p className="page-subtitle">Revue finale · Vérifiez les tâches par personne avant de préparer les notifications.</p>
        </div>
        <Link className="btn btn-secondary" to={`/meetings/${meetingId}/live`}>Retour à la réunion</Link>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-header"><h2 className="card-title">Participants</h2></div>
        <div className="card-content">
          <MemberTable meetingId={meetingId} members={members} onChanged={load} />
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-header">
          <h2 className="card-title">Tâches approuvées par responsable</h2>
          <span className="badge badge-gray">{review.task_count} tâche(s)</span>
        </div>
        <div className="card-content">
          {review.pending_proposals > 0 && (
            <div className="notice notice-warning">
              {review.pending_proposals} proposition(s) non décidée(s) : elles ne sont pas des tâches. <Link to={`/meetings/${meetingId}/proposals`}>Les examiner</Link>
            </div>
          )}
          {review.groups.length === 0 && <div className="empty-state">Aucune tâche approuvée pour l'instant.</div>}
          {review.groups.map(group => (
            <div key={group.assignee} className="review-group">
              <div className="review-group-head">
                <strong>{group.assignee}</strong>
                <span className="form-hint">{group.participant?.email ?? 'e-mail non renseigné'}</span>
                {!group.email_ready && <span className="badge badge-warning">notification impossible</span>}
              </div>
              <table className="table-simple">
                <tbody>
                  {group.tasks.map(task => (
                    <tr key={task.id}><td>{task.title}</td><td>{task.due_date ?? 'sans échéance'}</td><td><span className="badge badge-gray">{task.status}</span></td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-header">
          <h2 className="card-title">Notifications e-mail</h2>
          <span className={`badge ${config.mode === 'real_email' ? 'badge-danger' : 'badge-info'}`}>
            {config.mode === 'real_email' ? 'ENVOI RÉEL (destinataires de test uniquement)' : 'Simulation — aucun e-mail réel'}
          </span>
        </div>
        <div className="card-content">
          <p className="form-hint">
            n8n {config.webhook_configured ? 'configuré' : 'non configuré (journalisation locale seulement)'} · jeton côté serveur uniquement ·
            {config.mode === 'real_email' ? ` liste blanche : ${config.allowed_recipients_count} adresse(s)` : ' mode sûr par défaut'}
          </p>
          <div className="form-group">
            <label className="form-label" htmlFor="event-type">Type de notification</label>
            <select id="event-type" className="form-input" value={eventType} disabled={sending} onChange={e => {setPreviews([]);setConfirming(false);setEventType(e.target.value)}}>
              {config.event_types.map(type => <option key={type} value={type}>{EVENT_LABELS[type] ?? type}</option>)}
            </select>
          </div>
          {previews.length === 0 && <div className="empty-state">Aucune tâche concernée par ce type de notification.</div>}
          {previews.map(p => (
            <div key={p.participant_id} className="preview-card">
              <label className="preview-head">
                <input type="checkbox" checked={Boolean(selected[p.participant_id]) && p.will_send} disabled={!p.will_send}
                  onChange={e => setSelected(prev => ({ ...prev, [p.participant_id]: e.target.checked }))} />
                <strong>{p.name}</strong> <span className="form-hint">&lt;{p.email ?? 'aucune adresse'}&gt;</span>
                {p.already_sent && <span className="badge badge-success">déjà envoyé</span>}
                {p.problems.map(problem => <span key={problem} className="badge badge-warning">{problem}</span>)}
              </label>
              <div className="preview-subject">Objet : {p.subject}</div>
              <pre className="preview-body">{p.body_text}</pre>
            </div>
          ))}
          <button className="btn btn-primary" disabled={chosen.length === 0 || sending} onClick={() => setConfirming(true)}>
            Envoyer les notifications ({chosen.length})
          </button>
          {lastResults.length > 0 && (
            <div className="form-hint" role="status">
              Dernier envoi : {lastResults.map(r => `${r.recipient_name}: ${STATUS_LABEL[r.status] ?? r.status}${r.duplicate ? ' (doublon évité)' : ''}`).join(' · ')}
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header"><h2 className="card-title">Historique des notifications</h2></div>
        <div className="card-content">
          {history.length === 0 ? <div className="empty-state">Aucune notification journalisée.</div> : (
            <div className="table-container">
              <table>
                <thead><tr><th>Date</th><th>Destinataire</th><th>Type</th><th>Statut</th><th>Essais</th><th>Détail</th></tr></thead>
                <tbody>
                  {history.map(h => (
                    <tr key={h.id}>
                      <td>{new Date(h.sent_at ?? h.created_at).toLocaleString('fr-FR')}</td>
                      <td>{h.recipient_name}<div className="form-hint">{h.recipient_email || '—'}</div></td>
                      <td>{EVENT_LABELS[h.event_type] ?? h.event_type}</td>
                      <td><span className={`badge ${STATUS_BADGE[h.status]}`}>{STATUS_LABEL[h.status] ?? h.status}</span></td>
                      <td>{h.attempts}</td>
                      <td className="form-hint">{h.error ?? h.provider_response ?? ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {confirming && (
        <div className="modal-overlay" role="dialog" aria-modal="true" aria-label="Confirmer l'envoi">
          <div className="modal">
            <div className="modal-header"><h3 className="modal-title">Confirmer l'envoi</h3></div>
            <div className="modal-body">
              <p>Mode : <strong>{config.mode === 'real_email' ? 'ENVOI RÉEL' : 'simulation (aucun e-mail réel)'}</strong></p>
              <p>Destinataires :</p>
              <ul>{chosen.map(p => <li key={p.participant_id}>{p.name} — {p.email} ({p.tasks.length} tâche(s))</li>)}</ul>
              <p className="form-hint">Chaque demande identique est enregistrée une seule fois.</p>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setConfirming(false)} disabled={sending}>Annuler</button>
              <button className="btn btn-primary" onClick={() => void send()} disabled={sending}>{sending ? 'Envoi…' : 'Confirmer et envoyer'}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function MemberTable({ meetingId, members, onChanged }: { meetingId: string; members: TeamMember[]; onChanged: () => Promise<void> }) {
  const { showToast } = useToast()
  const [draft, setDraft] = useState({ full_name: '', email: '', role: '' })

  const guard = async (task: () => Promise<unknown>) => {
    try { await task(); await onChanged() } catch (err) {
      showToast({ type: 'error', title: 'Participant', message: err instanceof Error ? err.message : 'Erreur' })
      await onChanged()
    }
  }
  const saveEmail = (member: TeamMember, value: string) => {
    const email = value.trim()
    if (email === (member.email ?? '')) return
    if (email && !EMAIL_RE.test(email)) { showToast({ type: 'warning', title: 'E-mail invalide', message: email }); void onChanged(); return }
    void guard(() => liveApi.participants.patch(meetingId, member.id, { email: email || null }))
  }

  return (
    <div>
      <div className="table-container">
        <table>
          <thead><tr><th>Nom</th><th>E-mail</th><th>Rôle</th><th>Présence</th><th /></tr></thead>
          <tbody>
            {members.map(m => (
              <tr key={`${m.id}-${m.email ?? ''}-${m.role}`}>
                <td>{m.full_name}</td>
                <td><input aria-label={`E-mail de ${m.full_name}`} className="form-input" defaultValue={m.email ?? ''} placeholder="aucune adresse" onBlur={e => saveEmail(m, e.target.value)} /></td>
                <td><input aria-label={`Rôle de ${m.full_name}`} className="form-input" defaultValue={m.role} onBlur={e => { if (e.target.value !== m.role) void guard(() => liveApi.participants.patch(meetingId, m.id, { role: e.target.value })) }} /></td>
                <td>
                  <select aria-label={`Présence de ${m.full_name}`} className="form-input" value={m.attendance} onChange={e => void guard(() => liveApi.participants.patch(meetingId, m.id, { attendance: e.target.value as TeamMember['attendance'] }))}>
                    <option value="unknown">Inconnue</option><option value="present">Présent</option><option value="absent">Absent</option>
                  </select>
                </td>
                <td><button className="btn btn-ghost btn-sm" onClick={() => void guard(() => liveApi.participants.remove(meetingId, m.id))}>Retirer</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <form className="member-row" style={{ marginTop: 12 }} onSubmit={e => {
        e.preventDefault()
        if (!draft.full_name.trim()) return
        if (draft.email.trim() && !EMAIL_RE.test(draft.email.trim())) { showToast({ type: 'warning', title: 'E-mail invalide', message: draft.email }); return }
        void guard(async () => {
          await liveApi.participants.add(meetingId, { full_name: draft.full_name.trim(), email: draft.email.trim() || null, role: draft.role.trim(), attendance: 'present' })
          setDraft({ full_name: '', email: '', role: '' })
        })
      }}>
        <input aria-label="Nouveau nom" className="form-input" placeholder="Nom complet" value={draft.full_name} onChange={e => setDraft({ ...draft, full_name: e.target.value })} />
        <input aria-label="Nouvel e-mail" className="form-input" placeholder="e-mail" value={draft.email} onChange={e => setDraft({ ...draft, email: e.target.value })} />
        <input aria-label="Nouveau rôle" className="form-input" placeholder="Rôle" value={draft.role} onChange={e => setDraft({ ...draft, role: e.target.value })} />
        <button className="btn btn-secondary btn-sm" type="submit">Ajouter</button>
      </form>
    </div>
  )
}
