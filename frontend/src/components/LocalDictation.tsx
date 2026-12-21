import { useCallback, useEffect, useRef, useState } from 'react'

interface Result extends ArrayLike<{ transcript: string }> { isFinal: boolean }
interface Recognizer {
  processLocally?: boolean
  lang: string
  continuous: boolean
  interimResults: boolean
  start(): void
  stop(): void
  abort(): void
  onaudiostart: () => void
  onaudioend: () => void
  onresult: (event: { results: ArrayLike<Result> }) => void
  onerror: (event: { error: string }) => void
  onend: () => void
}
interface SpeechAPI {
  new(): Recognizer
  prototype: Recognizer
  available?(options: typeof optionsFR): Promise<string>
  install?(options: typeof optionsFR): Promise<boolean>
}

const optionsFR = { langs: ['fr-FR'], processLocally: true }
const host = window as Window & { SpeechRecognition?: SpeechAPI; webkitSpeechRecognition?: SpeechAPI }
const Speech = window.isSecureContext && (host.SpeechRecognition ?? host.webkitSpeechRecognition)
const errors: Record<string, string> = {
  'not-allowed': 'Accès au micro refusé. Autorisez le micro dans les paramètres du site.',
  'service-not-allowed': 'Service vocal bloqué par le navigateur. Essayez une autre méthode.',
  'audio-capture': 'Micro introuvable ou occupé. Vérifiez le périphérique sélectionné.',
  'no-speech': 'Aucune parole détectée. Relancez la dictée et parlez près du micro.',
  network: 'Service vocal inaccessible. Vérifiez la connexion ou utilisez le mode local.',
  'language-not-supported': 'Français indisponible pour ce moteur. Changez de mode.',
}
export type DictationPhase = 'idle' | 'waiting' | 'listening' | 'finishing'
type Props = {
  onDraft(text: string): void
  phase: DictationPhase
  onPhase(phase: DictationPhase): void
  cancelRef: { current: () => void }
  busy: boolean
}

export function LocalDictation({ onDraft, phase, onPhase, cancelRef, busy }: Props) {
  const [pack, setPack] = useState('unknown')
  const [local, setLocal] = useState(false)
  const [consent, setConsent] = useState(false)
  const [error, setError] = useState('')
  const [interim, setInterim] = useState('')
  const active = useRef<Recognizer | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const chosen = useRef(false)
  const running = phase !== 'idle'

  const cancel = useCallback(() => {
    window.clearTimeout(timer.current)
    const mic = active.current
    active.current = null
    setInterim('')
    onPhase('idle')
    try { mic?.abort() } catch { /* Already closed. */ }
  }, [onPhase])

  useEffect(() => {
    cancelRef.current = cancel
    const hide = () => { if (document.hidden) cancel() }
    document.addEventListener('visibilitychange', hide)
    window.addEventListener('pagehide', cancel)
    return () => {
      document.removeEventListener('visibilitychange', hide)
      window.removeEventListener('pagehide', cancel)
      cancelRef.current = () => {}
      cancel()
    }
  }, [cancel, cancelRef])

  useEffect(() => {
    if (!Speech || !Speech.available || !('processLocally' in Speech.prototype)) return
    let mounted = true
    async function check() {
      try {
        if (!Speech || !Speech.available) return
        const status = await Speech.available(optionsFR)
        if (!mounted) return
        setPack(status)
        if (status === 'available' && !chosen.current) setLocal(true)
      } catch { /* Standard recognition remains opt-in. */ }
    }
    void check()
    return () => { mounted = false }
  }, [])

  if (!Speech) return <p className="notice notice-info">
    {window.isSecureContext ? 'Reconnaissance vocale indisponible ici. Essayez Chrome ou saisissez le texte.' : 'Ouvrez cette page en HTTPS pour utiliser le micro.'}
  </p>

  async function install() {
    if (!Speech || !Speech.install || !Speech.available) return
    chosen.current = true
    setPack('installing')
    setError('')
    let timeout: number | undefined
    try {
      const installed = await Promise.race([
        Speech.install(optionsFR),
        new Promise<boolean>(resolve => { timeout = window.setTimeout(() => resolve(false), 60000) }),
      ])
      if (installed && await Speech.available(optionsFR) === 'available') {
        // Never change the consented processing mode during an active session.
        setPack('available')
        return
      }
    } catch { /* Retry or type. */ }
    finally { window.clearTimeout(timeout) }
    setPack('downloadable')
    setError('Installation non terminée. Vous pouvez réessayer.')
  }

  function dictate() {
    if (!consent || !Speech || active.current || busy || document.hidden) return
    setError('')
    try {
      const mic = new Speech()
      active.current = mic
      if (local) {
        mic.processLocally = true
        if (!mic.processLocally) throw new Error()
      }
      mic.lang = 'fr-FR'
      mic.continuous = true
      mic.interimResults = true
      const received = new Set<number>()
      let ending = false
      mic.onaudiostart = () => {
        if (active.current !== mic || ending) return
        window.clearTimeout(timer.current)
        onPhase('listening')
      }
      mic.onaudioend = () => {
        if (active.current !== mic || ending) return
        ending = true
        onPhase('finishing')
        window.clearTimeout(timer.current)
        timer.current = window.setTimeout(cancel, 5000)
      }
      mic.onresult = ({results}) => {
        if (active.current !== mic) return
        const partial: string[] = []
        const final: string[] = []
        for (let i = 0; i < results.length; i++) {
          const text = results[i][0]?.transcript.trim()
          if (!text || received.has(i)) continue
          if (results[i].isFinal) {
            received.add(i)
            final.push(text)
          } else partial.push(text)
        }
        setInterim(partial.join(' '))
        if (final.length) onDraft(final.join(' '))
      }
      mic.onerror = ({error}) => {
        if (active.current !== mic) return
        setError(errors[error] ?? 'Dictée interrompue. Relancez le micro ou saisissez le texte.')
        cancel()
      }
      mic.onend = () => {
        if (active.current !== mic) return
        active.current = null
        if (!received.size) setError('Aucune phrase reconnue. Réessayez ou saisissez le texte.')
        cancel()
      }
      onPhase('waiting')
      timer.current = window.setTimeout(() => {
        setError('Le micro ne répond pas. Vérifiez les permissions avant de réessayer.')
        cancel()
      }, 30000)
      mic.start()
    } catch {
      cancel()
      setError('Impossible de démarrer la dictée. Vérifiez les autorisations ou changez de mode.')
    }
  }

  function finish() {
    const mic = active.current
    if (!mic) return
    if (phase !== 'listening') return cancel()
    mic.onaudioend()
    try { mic.stop() } catch { cancel() }
  }

  return <div className="consent-box dictation">
    <strong>Dictée française · {local ? 'sur cet appareil' : 'service du navigateur'}</strong>
    {pack === 'available' && <label>Traitement audio <select className="form-input" disabled={running}
      value={local ? 'local' : 'browser'} onChange={e => {
        chosen.current = true
        setLocal(e.target.value === 'local')
        setConsent(false)
        setError('')
      }}>
      <option value="local">Sur cet appareil</option>
      <option value="browser">Service du navigateur</option>
    </select></label>}
    {Speech.install && ['downloadable','downloading','installing'].includes(pack) &&
      <button className="btn btn-secondary" disabled={running || pack === 'installing'} onClick={install}>
        {pack === 'installing' ? 'Installation…' : 'Télécharger le français pour la dictée locale'}
      </button>}
    <label className="consent-line">
      <input type="checkbox" checked={consent} onChange={e => {
        chosen.current = true
        setConsent(e.target.checked)
        if (!e.target.checked) cancel()
      }} />
      {local ? 'Les participants acceptent la dictée sur cet appareil.' :
        'Les participants acceptent que le navigateur puisse envoyer leur voix à son fournisseur pour la transcription.'}
    </label>
    {running
      ? <button className="btn btn-danger" onClick={finish}>{phase === 'listening' ? 'Terminer la dictée' : 'Annuler la dictée'}</button>
      : <button className="btn btn-secondary" disabled={!consent || busy} onClick={dictate}>Activer le micro</button>}
    {interim && <p className="dictation-preview">En cours… {interim}</p>}
    <small>Les phrases reconnues apparaissent dans le brouillon. Terminez la dictée, corrigez le texte et cliquez sur « Ajouter » pour lancer l’analyse.</small>
    {error && <p role="alert">{error} La saisie manuelle reste disponible.</p>}
  </div>
}
