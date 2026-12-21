import { useState, useEffect } from 'react'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { Action, HistoryEvent } from '../types'

export function History() {
  const [actions, setActions] = useState<Action[]>([])
  const [selectedActionId, setSelectedActionId] = useState<string | null>(null)
  const [history, setHistory] = useState<HistoryEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(false)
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
      if (allActions.length > 0 && !selectedActionId) {
        const chosen=new URLSearchParams(location.search).get('action')
        setSelectedActionId(allActions.find(a=>a.id===chosen)?.id??allActions[0].id)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de chargement')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (selectedActionId) {
      loadHistory(selectedActionId)
    }
  }, [selectedActionId])

  const loadHistory = async (actionId: string) => {
    try {
      setHistoryLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const res = await apiClient.actions.getHistory(actionId)
      setHistory(res.items)
    } catch (err) {
      console.error('Failed to load history:', err)
      setHistory([])
    } finally {
      setHistoryLoading(false)
    }
  }

  const selectedAction = actions.find(a => a.id === selectedActionId)

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement de l'historique…</p>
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
          <h1 className="page-title">Journal des actions</h1>
          <p className="page-subtitle">Consultez l'historique complet des changements sur les actions</p>
        </div>
      </div>

      <div className="section-grid history-grid">
        <section className="card" style={{ height: 'fit-content', maxHeight: 'calc(100vh - 200px)', overflow: 'auto' }}>
          <div className="card-header">
            <h2 className="card-title">Actions</h2>
          </div>
          <div className="card-content" style={{ padding: 0 }}>
            {actions.length === 0 ? (
              <div className="empty-state" style={{ padding: '24px 16px' }}>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M9 11l3 3L22 4"/>
                  <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>
                </svg>
                <h3 style={{ fontSize: '16px' }}>Aucune action</h3>
              </div>
            ) : (
              <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                {actions.map(action => (
                  <li key={action.id}>
                    <button
                      className={`btn btn-secondary ${selectedActionId === action.id ? 'active' : ''}`}
                      aria-pressed={selectedActionId===action.id} onClick={() => setSelectedActionId(action.id)}
                      style={{
                        width: '100%',
                        textAlign: 'left',
                        justifyContent: 'space-between',
                        borderRadius: 0,
                        border: 'none',
                        borderBottom: '1px solid var(--color-border)',
                        padding: '12px 16px',
                        background: selectedActionId === action.id ? 'var(--color-primary-light)' : 'transparent',
                        color: selectedActionId === action.id ? 'var(--color-primary)' : 'var(--color-text)',
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 500, fontSize: '14px', whiteSpace: 'normal' }}>
                          {action.title}
                        </div>
                        <div style={{ fontSize: '12px', color: 'var(--color-text-muted)', marginTop: '2px' }}>
                          {action.assignee} • {getStatusLabel(action.status)}
                        </div>
                      </div>
                      <StatusBadge status={action.status} />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <section className="card" aria-labelledby="history-title">
          <div className="card-header">
            <h2 id="history-title" className="card-title">
              {selectedAction ? `Historique : ${selectedAction.title}` : 'Sélectionnez une action'}
            </h2>
          </div>
          <div className="card-content">
            {selectedAction ? (
              <>
                <div style={{ marginBottom: '20px', padding: '16px', background: 'var(--color-bg)', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)' }}>
                  <div style={{ fontWeight: 600, marginBottom: '8px' }}>{selectedAction.title}</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', fontSize: '13px', color: 'var(--color-text-muted)' }}>
                    <span><strong>Responsable :</strong> {selectedAction.assignee}</span>
                    <span><strong>Statut :</strong> <StatusBadge status={selectedAction.status} /></span>
                    {selectedAction.due_date && (
                      <span><strong>Échéance :</strong> {new Date(selectedAction.due_date).toLocaleDateString('fr-FR')}</span>
                    )}
                    {selectedAction.proof_link && (
                      <span><strong>Preuve :</strong> <a href={selectedAction.proof_link} target="_blank" rel="noopener noreferrer">Voir le lien</a></span>
                    )}
                  </div>
                </div>

                {historyLoading ? (
                  <div className="loading-state" style={{ padding: '24px' }}>
                    <div className="spinner" aria-hidden="true"></div>
                    <p>Chargement de l'historique…</p>
                  </div>
                ) : history.length === 0 ? (
                  <div className="empty-state">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                      <circle cx="12" cy="12" r="10" />
                      <polyline points="12 6 12 12 16 14" />
                    </svg>
                    <h3>Aucun historique</h3>
                    <p>Aucun événement enregistré pour cette action</p>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 0 }}>
                    {history.map((event, index) => (
                      <HistoryEventItem key={event.id} event={event} isLast={index === history.length - 1} />
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <circle cx="12" cy="12" r="10" />
                  <polyline points="12 6 12 12 16 14" />
                </svg>
                <h3>Sélectionnez une action</h3>
                <p>Choisissez une action dans la liste pour voir son historique complet</p>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}

function HistoryEventItem({ event, isLast }: { event: HistoryEvent; isLast: boolean }) {
  const eventConfig: Record<string, { label: string; color: string; bg: string; icon: JSX.Element }> = {
    CREATED: { label: 'Créée', color: 'var(--color-primary)', bg: 'var(--color-primary-light)', icon: <CreatedIcon /> },
    'action.created': { label: 'Créée', color: 'var(--color-primary)', bg: 'var(--color-primary-light)', icon: <CreatedIcon /> },
    STATUS_CHANGED: { label: 'Statut modifié', color: 'var(--color-info)', bg: 'var(--color-info-light)', icon: <StatusChangedIcon /> },
    'action.status_changed': { label: 'Statut modifié', color: 'var(--color-info)', bg: 'var(--color-info-light)', icon: <StatusChangedIcon /> },
    SUBMITTED: { label: 'Soumise', color: 'var(--color-warning)', bg: 'var(--color-warning-light)', icon: <SubmittedIcon /> },
    'action.submitted': { label: 'Soumise', color: 'var(--color-warning)', bg: 'var(--color-warning-light)', icon: <SubmittedIcon /> },
    APPROVED: { label: 'Validée', color: 'var(--color-success)', bg: 'var(--color-success-light)', icon: <ApprovedIcon /> },
    'action.approved': { label: 'Validée', color: 'var(--color-success)', bg: 'var(--color-success-light)', icon: <ApprovedIcon /> },
    CHANGES_REQUESTED: { label: 'Correction demandée', color: 'var(--color-danger)', bg: 'var(--color-danger-light)', icon: <ChangesRequestedIcon /> },
    'action.changes_requested': { label: 'Correction demandée', color: 'var(--color-danger)', bg: 'var(--color-danger-light)', icon: <ChangesRequestedIcon /> },
    'action.blocked': { label: 'Bloquée', color: 'var(--color-danger)', bg: 'var(--color-danger-light)', icon: <DefaultIcon /> },
  }

  const config = eventConfig[event.event_type] || { label: event.event_type, color: 'var(--color-text-muted)', bg: 'var(--color-border)', icon: <DefaultIcon /> }

  return (
    <div className="history-item" style={{ position: 'relative', paddingLeft: '44px' }}>
      {!isLast && (
        <div style={{ position: 'absolute', left: '15px', top: '32px', bottom: '0', width: '2px', background: 'var(--color-border)' }} />
      )}
      <div className="history-icon" style={{ background: config.bg, color: config.color, left: 0 }}>
        {config.icon}
      </div>
      <div className="history-content">
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <span className="history-event" style={{ color: config.color }}>{config.label}</span>
          <span className="history-actor">{event.actor}</span>
          <span className="history-timestamp">{formatTimestamp(event.timestamp)}</span>
        </div>
        {event.comment && <div className="history-comment">{event.comment}</div>}
      </div>
    </div>
  )
}

function CreatedIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
}

function StatusChangedIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 22c5.523 0 10-4.477 10-10S17.523 2 12 2 2 6.477 2 12s4.477 10 10 10z"/><path d="M12 6v6l4 2"/></svg>
}

function SubmittedIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
}

function ApprovedIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
}

function ChangesRequestedIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
}

function DefaultIcon() {
  return <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/></svg>
}

function StatusBadge({ status }: { status: string }) {
  const config: Record<string, { label: string; class: string }> = {
    TODO: { label: 'À faire', class: 'badge-gray' },
    IN_PROGRESS: { label: 'En cours', class: 'badge-primary' },
    BLOCKED: { label: 'Bloqué', class: 'badge-danger' },
    IN_REVIEW: { label: 'En validation', class: 'badge-warning' },
    APPROVED: { label: 'Validé', class: 'badge-success' },
  }
  const c = config[status] || { label: status, class: 'badge-gray' }
  return <span className={`badge ${c.class}`}>{c.label}</span>
}

function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    TODO: 'À faire',
    IN_PROGRESS: 'En cours',
    BLOCKED: 'Bloqué',
    IN_REVIEW: 'En validation',
    APPROVED: 'Validé',
  }
  return labels[status] || status
}

function formatTimestamp(timestamp: string): string {
  return new Date(timestamp).toLocaleString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}