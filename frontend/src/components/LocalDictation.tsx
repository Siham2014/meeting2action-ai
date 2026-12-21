import { useEffect, useRef, useState } from 'react'

interface Recognizer {
  processLocally: boolean
  lang: string
  start(): void
  abort(): void
  onresult: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void
  onerror: (event: { error: string }) => void
  onend: () => void
}

type SpeechOptions = { langs: string[]; processLocally: true }
interface SpeechAPI {
  new(): Recognizer
  prototype: Recognizer
  available(options: SpeechOptions): Promise<string>
  install(options: SpeechOptions): Promise<boolean>
}

const options: SpeechOptions = { langs: ['fr-FR'], processLocally: true }
const host = window as Window & { SpeechRecognition?: SpeechAPI; webkitSpeechRecognition?: SpeechAPI }
const Speech = host.SpeechRecognition ?? host.webkitSpeechRecognition

/** One local phrase, reviewed by the user before any text leaves the browser. */
export function LocalDictation({ onDraft }: { onDraft: (text: string) => void }) {
  const [status, setStatus] = useState('unavailable')
  const [consent, setConsent] = useState(false)
  const [error, setError] = useState('')
  const active = useRef<Recognizer | null>(null)

  useEffect(() => {
    if (!Speech || !Speech.available || !('processLocally' in Speech.prototype)) return
    let mounted = true
    Speech.available(options).then(s => { if (mounted) setStatus(s) }).catch(() => {})
    return () => {
      mounted = false
      const mic = active.current
      active.current = null
      mic?.abort()
    }
  }, [])

  if (!Speech || status === 'unavailable') return null

  async function install() {
    if (!Speech?.install) return
    setStatus('installing')
    try {
      if (await Speech.install(options) && await Speech.available(options) === 'available') {
        setStatus('available')
        return
      }
    } catch { /* User can retry or type. */ }
    setStatus('downloadable')
    setError('Installation non terminée. La saisie reste disponible.')
  }

  function dictate() {
    if (!consent || !Speech || active.current || status !== 'available') return
    setError('')
    try {
      const mic = new Speech()
      mic.processLocally = true
      mic.lang = 'fr-FR'
      if (!mic.processLocally) throw new Error()
      active.current = mic
      mic.onresult = event => {
        const draft = event.results[0]?.[0]?.transcript.trim()
        if (active.current === mic && draft) onDraft(draft)
      }
      mic.onerror = event => {
        if (active.current === mic) setError(event.error === 'not-allowed'
          ? 'Accès au micro refusé.' : 'Dictée interrompue. Réessayez ou saisissez le texte.')
      }
      mic.onend = () => {
        if (active.current !== mic) return
        active.current = null
        setStatus('available')
      }
      setStatus('listening')
      mic.start()
    } catch {
      active.current = null
      setStatus('available')
      setError('Impossible de démarrer la dictée locale.')
    }
  }

  return <div className="consent-box">
    {status === 'available' || status === 'listening' ? <>
      <label className="consent-line">
        <input type="checkbox" checked={consent} onChange={e => {
          setConsent(e.target.checked)
          if (!e.target.checked) active.current?.abort()
        }} />
        Les participants consentent à la dictée locale. Je relis chaque phrase avant de cliquer sur « Ajouter ».
      </label>
      {status === 'listening'
        ? <button className="btn btn-danger" onClick={() => active.current?.abort()}>Micro actif · Annuler</button>
        : <button className="btn btn-secondary" disabled={!consent} onClick={dictate}>Dicter une phrase</button>}
    </> : <button className="btn btn-secondary" disabled={status !== 'downloadable'} onClick={install}>
      {status === 'downloadable' ? 'Télécharger le français pour la dictée locale' : 'Installation en cours…'}
    </button>}
    {error && <p role="alert">{error}</p>}
  </div>
}
