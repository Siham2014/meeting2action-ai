import { useState, useEffect } from 'react'
import { Overview } from '../components/Studio'
import { Link } from 'react-router-dom'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { DashboardMetrics, Meeting, Action } from '../types'

export function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [recentMeetings, setRecentMeetings] = useState<Meeting[]>([])
  const [priorityActions, setPriorityActions] = useState<Action[]>([])
  const [totalMeetings, setTotalMeetings] = useState(0)
  const [inProgressActions, setInProgressActions] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      setLoading(true)
      setError(null)
      const apiClient = USE_MOCK_MODE ? mockApi : api

      const [metricsRes, meetingsRes] = await Promise.all([
        apiClient.dashboard(),
        apiClient.meetings.list(),
      ])
      const actionResponses = await Promise.all(
        meetingsRes.items.map(meeting => apiClient.meetings.getActions(meeting.id)),
      )
      const allActions = actionResponses.flatMap(response => response.items)

      setMetrics(metricsRes)
      setRecentMeetings(meetingsRes.items.slice(0, 5))
      setTotalMeetings(meetingsRes.items.length)
      setInProgressActions(allActions.filter(action => action.status === 'IN_PROGRESS').length)
      const priority = allActions
        .filter((a: Action) => a.status !== 'APPROVED')
        .sort((a: Action, b: Action) => {
          if (a.due_date && b.due_date) return new Date(a.due_date).getTime() - new Date(b.due_date).getTime()
          return 0
        })
        .slice(0, 5)
      setPriorityActions(priority)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur lors du chargement')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="loading-state" role="status" aria-label="Chargement du tableau de bord">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement du tableau de bord…</p>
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
        <button className="btn btn-primary" onClick={loadData}>Réessayer</button>
      </div>
    )
  }

  const stats = [
    { label: 'Réunions', value: totalMeetings, icon: MeetingIcon, color: 'var(--color-primary)', bg: 'var(--color-primary-light)' },
    { label: 'Actions totales', value: metrics?.total_actions ?? 0, icon: ActionsIcon, color: 'var(--color-info)', bg: 'var(--color-info-light)' },
    { label: 'En cours', value: inProgressActions, icon: InProgressIcon, color: 'var(--color-primary)', bg: 'var(--color-primary-light)' },
    { label: 'Bloquées', value: metrics?.blocked ?? 0, icon: BlockedIcon, color: 'var(--color-danger)', bg: 'var(--color-danger-light)' },
    { label: 'En validation', value: metrics?.in_review ?? 0, icon: InReviewIcon, color: 'var(--color-warning)', bg: 'var(--color-warning-light)' },
    { label: 'Validées', value: metrics?.approved ?? 0, icon: ApprovedIcon, color: 'var(--color-success)', bg: 'var(--color-success-light)' },
    { label: 'En retard', value: metrics?.overdue ?? 0, icon: OverdueIcon, color: 'var(--color-danger)', bg: 'var(--color-danger-light)' },
  ]

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Tableau de bord</h1>
          <p className="page-subtitle">Retrouvez vos réunions et les engagements à suivre.</p>
        </div>
        <Link to="/meetings/import" className="btn btn-primary">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
          Importer un texte
        </Link>
      </div>

      <Overview data={metrics}/>
      <div className="stats-grid" role="region" aria-label="Indicateurs clés">
        {stats.map((stat, i) => (
          <div key={i} className="stat-card">
            <div className="stat-icon" style={{ background: stat.bg, color: stat.color }}>
              <stat.icon aria-hidden="true" />
            </div>
            <div className="stat-content">
              <div className="stat-value">{stat.value}</div>
              <div className="stat-label">{stat.label}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="section-grid">
        <section className="card" aria-labelledby="recent-meetings-title">
          <div className="card-header">
            <h2 id="recent-meetings-title" className="card-title">Réunions récentes</h2>
            <Link to="/meetings/live" className="btn btn-sm btn-ghost">Ouvrir une salle</Link>
          </div>
          <div className="card-content">
            {recentMeetings.length === 0 ? (
              <div className="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M12 2L2 7l10 5 10-5-10-5z"/>
                  <path d="M2 17l10 5 10-5"/>
                  <path d="M2 12l10 5 10-5"/>
                </svg>
                <h3>Aucune réunion</h3>
                <p>Importez votre première réunion pour commencer</p>
                <Link to="/meetings/import" className="btn btn-primary" style={{ marginTop: '12px' }}>Importer une réunion</Link>
              </div>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Titre</th>
                      <th>Date</th>
                      <th>Participants</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentMeetings.map(meeting => (
                      <tr key={meeting.id}>
                        <td>
                          <Link to={`/meetings/${meeting.id}`} style={{ fontWeight: 500 }}>
                            {meeting.title}
                          </Link>
                        </td>
                        <td>{meeting.created_at ? formatDate(meeting.created_at) : '—'}</td>
                        <td>{meeting.participants?.join(', ') || '—'}</td>
                        <td>
                          <Link to={`/meetings/${meeting.id}/proposals`} className="btn btn-sm btn-secondary">
                            Analyser
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>

        <section className="card" aria-labelledby="priority-actions-title">
          <div className="card-header">
            <h2 id="priority-actions-title" className="card-title">Actions prioritaires</h2>
            <Link to="/actions" className="btn btn-sm btn-ghost">Voir tout</Link>
          </div>
          <div className="card-content">
            {priorityActions.length === 0 ? (
              <div className="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M9 11l3 3L22 4"/>
                  <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>
                </svg>
                <h3>Aucune action en cours</h3>
                <p>Les actions validées apparaîtront ici</p>
              </div>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Action</th>
                      <th>Responsable</th>
                      <th>Échéance</th>
                      <th>Statut</th>
                    </tr>
                  </thead>
                  <tbody>
                    {priorityActions.map(action => (
                      <tr key={action.id}>
                        <td>
                          <Link to="/actions" style={{ fontWeight: 500 }}>{action.title}</Link>
                        </td>
                        <td><span className="action-assignee">{action.assignee}</span></td>
                        <td>
                          {action.due_date ? (
                            <span className={`action-due-date ${isOverdue(action.due_date) ? 'overdue' : ''}`}>
                              {formatDate(action.due_date)}
                              {isOverdue(action.due_date) && ' (retard)'}
                            </span>
                          ) : '—'}
                        </td>
                        <td><StatusBadge status={action.status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

function isOverdue(dateStr: string): boolean {
  return new Date(dateStr) < new Date()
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

function MeetingIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg>
}

function ActionsIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
}

function InProgressIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
}

function BlockedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
}

function InReviewIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
}

function ApprovedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
}

function OverdueIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
}
