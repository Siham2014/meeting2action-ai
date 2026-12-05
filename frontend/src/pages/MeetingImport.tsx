import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { MeetingImportRequest } from '../types'
import { useToast } from '../components/ToastContainer'

const SAMPLE_MEETING: MeetingImportRequest = {
  title: 'Réunion projet Alpha - Lancement (15 min)',
  participants: ['Sara (Chef de projet)', 'Youssef (Développeur)', 'Amine (Designer)'],
  transcript: `Bonjour à tous, merci d'être là pour le lancement du projet Alpha. Nous avons 15 minutes pour caler les bases.

Sara : Je propose qu'on commence par finaliser les maquettes d'ici vendredi prochain. C'est notre priorité absolue pour la démo client.

Youssef : D'accord, je peux m'occuper de la maquette de la page d'accueil. Je la livre jeudi soir.

Amine : Et moi je prends la maquette du dashboard utilisateur. Pareil, jeudi soir.

Sara : Parfait. Pour l'API, Youssef, tu peux regarder l'intégration avec le backend ? Il faut que les endpoints soient prêts pour la semaine prochaine.

Youssef : Oui, je m'en charge. Je pense que j'aurai besoin de deux semaines pour l'authentification et les premiers endpoints.

Amine : Attention, il y a une ambiguïté sur les endpoints d'authentification. Le backend utilise-t-il JWT ou sessions ?

Sara : Noté, on clarifiera ça demain avec l'équipe backend. Je crée une action pour ça.

Sara : Autre point : la revue de code. Amine, tu peux mettre en place les guidelines ?

Amine : OK, je prépare un doc pour vendredi.

Sara : Prochaine réunion dans 15 jours pour le point d'étape. Bonne semaine à tous !`,
}

export function MeetingImport() {
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [formData, setFormData] = useState<MeetingImportRequest>({
    title: '',
    participants: [''],
    transcript: '',
  })
  const [loading, setLoading] = useState(false)
  const [errors, setErrors] = useState<{ title?: string; participants?: string; transcript?: string }>({})

  const validateForm = (): boolean => {
    const newErrors: { title?: string; participants?: string; transcript?: string } = {}
    if (!formData.title.trim()) newErrors.title = 'Le titre est requis'
    if (!formData.participants.some(p => p.trim())) newErrors.participants = 'Au moins un participant est requis'
    if (!formData.transcript.trim()) newErrors.transcript = 'La transcription est requise'
    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!validateForm()) return

    try {
      setLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api

      const participants = formData.participants.filter(p => p.trim())
      const meeting = await apiClient.meetings.create({
        title: formData.title.trim(),
        transcript: formData.transcript.trim(),
        participants,
      })

      showToast({
        type: 'success',
        title: 'Réunion importée',
        message: `"${meeting.title}" a été créée avec succès`,
      })

      navigate(`/meetings/${meeting.id}`)
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Erreur',
        message: err instanceof Error ? err.message : 'Importer la réunion a échoué',
      })
    } finally {
      setLoading(false)
    }
  }

  const loadSample = () => {
    setFormData({
      title: SAMPLE_MEETING.title,
      participants: [...SAMPLE_MEETING.participants],
      transcript: SAMPLE_MEETING.transcript,
    })
    showToast({ type: 'info', title: 'Exemple chargé', message: 'Réunion de démonstration de 15 minutes prête à importer' })
  }

  const addParticipant = () => {
    setFormData(prev => ({ ...prev, participants: [...prev.participants, ''] }))
  }

  const removeParticipant = (index: number) => {
    setFormData(prev => ({
      ...prev,
      participants: prev.participants.filter((_, i) => i !== index),
    }))
  }

  const updateParticipant = (index: number, value: string) => {
    setFormData(prev => ({
      ...prev,
      participants: prev.participants.map((p, i) => (i === index ? value : p)),
    }))
  }

  return (
    <div style={{ maxWidth: '800px' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Importer une réunion</h1>
          <p className="page-subtitle">Créez une nouvelle réunion à partir d'une transcription textuelle</p>
        </div>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit} className="card-content" noValidate>
          <div className="form-group">
            <label htmlFor="title" className="form-label">Titre de la réunion *</label>
            <input
              type="text"
              id="title"
              className="form-input"
              value={formData.title}
              onChange={e => setFormData(prev => ({ ...prev, title: e.target.value }))}
              placeholder="ex: Réunion projet Alpha - Lancement"
              aria-invalid={!!errors.title}
              aria-describedby={errors.title ? 'title-error' : undefined}
            />
            {errors.title && <div id="title-error" className="form-error" role="alert">{errors.title}</div>}
          </div>

          <div className="form-group">
            <label className="form-label">Participants *</label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {formData.participants.map((participant, index) => (
                <div key={index} style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <input
                    type="text"
                    className="form-input"
                    value={participant}
                    onChange={e => updateParticipant(index, e.target.value)}
                    placeholder={`Participant ${index + 1} (nom, rôle)`}
                    aria-invalid={!!errors.participants}
                    aria-describedby={errors.participants ? 'participants-error' : undefined}
                  />
                  <button
                    type="button"
                    className="btn btn-ghost btn-icon"
                    onClick={() => removeParticipant(index)}
                    disabled={formData.participants.length === 1}
                    aria-label={`Supprimer le participant ${index + 1}`}
                  >
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                </div>
              ))}
              <button
                type="button"
                className="btn btn-sm btn-secondary"
                onClick={addParticipant}
                style={{ alignSelf: 'flex-start' }}
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                  <line x1="12" y1="5" x2="12" y2="19" />
                  <line x1="5" y1="12" x2="19" y2="12" />
                </svg>
                Ajouter un participant
              </button>
              {errors.participants && <div id="participants-error" className="form-error" role="alert">{errors.participants}</div>}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="transcript" className="form-label">Transcription textuelle *</label>
            <textarea
              id="transcript"
              className="form-textarea"
              value={formData.transcript}
              onChange={e => setFormData(prev => ({ ...prev, transcript: e.target.value }))}
              placeholder="Collez ici la transcription complète de la réunion…"
              aria-invalid={!!errors.transcript}
              aria-describedby={errors.transcript ? 'transcript-error' : 'transcript-hint'}
            />
            {errors.transcript && <div id="transcript-error" className="form-error" role="alert">{errors.transcript}</div>}
            <div id="transcript-hint" className="form-hint">Collez le texte brut de la réunion. L'IA extraira les décisions et actions automatiquement.</div>
          </div>

          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginTop: '8px' }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? (
                <>
                  <svg className="spinner" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <circle cx="12" cy="12" r="10" strokeOpacity="0.25" />
                    <path d="M12 2a10 10 0 0 1 10 10" strokeOpacity="1" strokeLinecap="round" />
                  </svg>
                  Importation…
                </>
              ) : (
                <>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                  Importer et analyser
                </>
              )}
            </button>
            <button type="button" className="btn btn-secondary" onClick={loadSample} disabled={loading}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true" style={{ marginRight: '6px' }}>
                <rect x="2" y="3" width="20" height="14" rx="2" />
                <path d="M8 21h8" />
                <path d="M12 17v4" />
              </svg>
              Charger exemple (15 min)
            </button>
          </div>
        </form>
      </div>

      <div className="card" style={{ marginTop: '20px' }}>
        <div className="card-header">
          <h2 className="card-title">Comment ça marche</h2>
        </div>
        <div className="card-content">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '20px' }}>
            <div>
              <h4 style={{ fontWeight: 600, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)' }}>
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
                1. Importer
              </h4>
              <p style={{ color: 'var(--color-text-muted)', fontSize: '14px' }}>Collez la transcription, ajoutez le titre et les participants, puis lancez l'importation.</p>
            </div>
            <div>
              <h4 style={{ fontWeight: 600, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)' }}>
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="16" y1="13" x2="8" y2="13" />
                  <line x1="16" y1="17" x2="8" y2="17" />
                  <polyline points="10 9 9 9 8 9" />
                </svg>
                2. Analyser
              </h4>
              <p style={{ color: 'var(--color-text-muted)', fontSize: '14px' }}>L'IA extrait les décisions, identifie les responsables et échéances, signale les ambiguïtés.</p>
            </div>
            <div>
              <h4 style={{ fontWeight: 600, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)' }}>
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <polyline points="22 4 12 14.01 9 11.01" />
                </svg>
                3. Valider
              </h4>
              <p style={{ color: 'var(--color-text-muted)', fontSize: '14px' }}>L'organisateur approuve, modifie ou rejette chaque proposition avant création des tâches.</p>
            </div>
            <div>
              <h4 style={{ fontWeight: 600, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)' }}>
                  <path d="M9 11l3 3L22 4" />
                  <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
                </svg>
                4. Suivre
              </h4>
              <p style={{ color: 'var(--color-text-muted)', fontSize: '14px' }}>Les tâches sont attribuées, suivies, validées avec traçabilité complète.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}