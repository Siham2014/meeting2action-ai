import { review } from '../lib/review'
import { useState, useEffect } from 'react'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { Action } from '../types'
import { useToast } from '../components/ToastContainer'

export function Validation() {
  const { showToast } = useToast()
  const [actions, setActions] = useState<Action[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadActions()
  }, [])

  const loadActions = async () => {
    try {
      setLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const meetings = await apiClient.meetings.list()
      let allActions: Action[] = []
      for (const meeting of meetings.items) {
        const res = await apiClient.meetings.getActions(meeting.id)
        allActions = [...allActions, ...res.items]
      }
      setActions(allActions)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de chargement')
    } finally {
      setLoading(false)
    }
  }

  const inReviewActions = actions.filter(a => a.status === 'IN_REVIEW')
  const approvedActions = actions.filter(a => a.status === 'APPROVED')

  const handleReview = async (action: Action, decision: 'approve' | 'request_changes') => {
    const approve=decision==='approve'
    const fields=await review(approve?'Valider la livraison':'Demander une correction',action.title,[
      {key:'comment',label:approve?'Commentaire':'Correction attendue',optional:approve},
    ])
    if(!fields)return
    const {comment}=fields
    try {
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const updated = await apiClient.actions.review(action.id, {
        reviewer: 'Responsable projet',
        decision,
        comment: comment || null,
      })
      setActions(prev => prev.map(a => a.id === action.id ? updated : a))
      showToast({
        type: 'success',
        title: decision === 'approve' ? 'Réalisation validée' : 'Correction demandée',
        message: decision === 'approve'
          ? 'L\'action est maintenant validée définitivement'
          : 'La tâche est de nouveau en cours',
      })
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Validation échouée' })
    }
  }

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement des actions à valider…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="error-state" role="alert">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <h3>Erreur de chargement</h3>
        <p>{error}</p>
        <button className="btn btn-primary" onClick={loadActions}>Réessayer</button>
      </div>
    )
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Validation des livraisons</h1>
          <p className="page-subtitle">
            {inReviewActions.length} action(s) en attente de validation • {approvedActions.length} validée(s)
          </p>
        </div>
      </div>

      <div className="alert-banner" role="note">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <div className="alert-content">
          <div className="alert-title">Comment vérifier une livraison ?</div>
          <div className="alert-message">
            <strong>En validation</strong> : Le collaborateur a soumis son travail avec preuve, en attente de votre validation.<br />
            <strong>Validé</strong> : Vous avez confirmé la réalisation, l'action est close et tracée.
          </div>
        </div>
      </div>

      <div className="section-grid">
        <section className="card" aria-labelledby="in-review-title">
          <div className="card-header">
            <h2 id="in-review-title" className="card-title">
              <span className="badge badge-warning" style={{ marginRight: '8px', fontSize: '12px' }}>
                {inReviewActions.length}
              </span>
              En attente de validation
            </h2>
          </div>
          <div className="card-content">
            {inReviewActions.length === 0 ? (
              <div className="empty-state" style={{ padding: '32px 16px' }}>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>
                </svg>
                <h3>Aucune action en validation</h3>
                <p>Les actions soumises par les collaborateurs apparaîtront ici</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {inReviewActions.map(action => (
                  <ValidationActionCard
                    key={action.id}
                    action={action}
                    onReview={handleReview}
                  />
                ))}
              </div>
            )}
          </div>
        </section>

        <section className="card" aria-labelledby="approved-title">
          <div className="card-header">
            <h2 id="approved-title" className="card-title">
              <span className="badge badge-success" style={{ marginRight: '8px', fontSize: '12px' }}>
                {approvedActions.length}
              </span>
              Validées récemment
            </h2>
          </div>
          <div className="card-content">
            {approvedActions.length === 0 ? (
              <div className="empty-state" style={{ padding: '32px 16px' }}>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>
                </svg>
                <h3>Aucune action validée</h3>
                <p>Les actions validées apparaîtront ici</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {approvedActions.slice(0, 10).map(action => (
                  <ApprovedActionCard key={action.id} action={action} />
                ))}
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}

function ValidationActionCard({
  action,
  onReview,
}: {
  action: Action
  onReview: (action: Action, decision: 'approve' | 'request_changes') => void
}) {
  return (
    <div className="proposal-card" style={{ borderLeft: '4px solid var(--color-warning)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '16px', marginBottom: '12px' }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600, marginBottom: '4px' }}>{action.title}</div>
          <div style={{ fontSize: '13px', color: 'var(--color-text-muted)' }}>
            Responsable : <span className="action-assignee">{action.assignee}</span>
            {action.due_date && (
              <> • Échéance : {new Date(action.due_date).toLocaleDateString('fr-FR')}</>
            )}
          </div>
        </div>
        <span className="badge badge-warning">En validation</span>
      </div>

      {action.proof_link && (
        <div style={{ marginBottom: '12px', padding: '12px', background: 'var(--color-bg)', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)' }}>
          <div style={{ fontSize: '13px', fontWeight: 500, marginBottom: '4px' }}>Preuve fournie :</div>
          <a href={action.proof_link} target="_blank" rel="noopener noreferrer" className="btn btn-sm btn-secondary">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
              <polyline points="15 3 21 3 21 9" />
              <line x1="10" y1="14" x2="21" y2="3" />
            </svg>
            Ouvrir la preuve
          </a>
        </div>
      )}

      {action.updated_at && (
        <div style={{ fontSize: '12px', color: 'var(--color-text-muted)', marginBottom: '12px' }}>
          Soumis le {new Date(action.updated_at).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
        </div>
      )}

      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <button
          className="btn btn-success"
          onClick={() => onReview(action, 'approve')}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
            <polyline points="22 4 12 14.01 9 11.01" />
          </svg>
          Valider
        </button>
        <button
          className="btn btn-danger"
          onClick={() => onReview(action, 'request_changes')}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
            <circle cx="12" cy="12" r="10" />
            <line x1="15" y1="9" x2="9" y2="15" />
            <line x1="9" y1="9" x2="15" y2="15" />
          </svg>
          Demander correction
        </button>
      </div>
    </div>
  )
}

function ApprovedActionCard({ action }: { action: Action }) {
  return (
    <div className="proposal-card" style={{ borderLeft: '4px solid var(--color-success)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '16px' }}>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600, marginBottom: '4px' }}>{action.title}</div>
          <div style={{ fontSize: '13px', color: 'var(--color-text-muted)' }}>
            Responsable : <span className="action-assignee">{action.assignee}</span>
            {action.due_date && (
              <> • Échéance : {new Date(action.due_date).toLocaleDateString('fr-FR')}</>
            )}
          </div>
        </div>
        <span className="badge badge-success">Validé</span>
      </div>

      {action.proof_link && (
        <div style={{ marginBottom: '8px', padding: '8px 12px', background: 'var(--color-success-light)', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-success)' }}>
          <div style={{ fontSize: '12px', fontWeight: 500, color: 'var(--color-success)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
            Preuve validée
          </div>
        </div>
      )}

      {action.updated_at && (
        <div style={{ fontSize: '12px', color: 'var(--color-text-muted)' }}>
          Validé le {new Date(action.updated_at).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
        </div>
      )}
    </div>
  )
}