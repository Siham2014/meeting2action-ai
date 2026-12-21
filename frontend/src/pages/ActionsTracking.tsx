import { Link, useNavigate } from 'react-router-dom'
import { review } from '../lib/review'
import { useState, useEffect } from 'react'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { Action, ActionStatus, ActionStatusUpdate } from '../types'
import { useToast } from '../components/ToastContainer'

export function ActionsTracking() {
  const { showToast } = useToast()
  const [meetingNames,setMeetingNames]=useState<Record<string,string>>({})
  const [actions, setActions] = useState<Action[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filters, setFilters] = useState({
    status: '' as string,
    assignee: '' as string,
    search: '' as string,
  })
  const [updatingId, setUpdatingId] = useState<string | null>(null)

  useEffect(() => {
    loadActions()
  }, [])

  const loadActions = async () => {
    try {
      setLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const meetings = await apiClient.meetings.list()
      setMeetingNames(Object.fromEntries(meetings.items.map(m=>[m.id,m.title])))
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

  const handleStatusChange = async (action: Action, newStatus: ActionStatusUpdate) => {
    const reason = newStatus==='BLOCKED' ? await review('Signaler le blocage',action.title,[
      {key:'comment',label:'Obstacle rencontré',optional:true},
    ]) : undefined
    if(reason===null)return
    const comment=reason?.comment
    try {
      setUpdatingId(action.id)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const updated = await apiClient.actions.updateStatus(action.id, {
        actor: action.assignee,
        status: newStatus,
        comment: comment || null,
      })
      setActions(prev => prev.map(a => a.id === action.id ? updated : a))
      showToast({ type: 'success', title: 'Statut mis à jour', message: `Action passée en ${getStatusLabel(newStatus)}` })
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Mise à jour échouée' })
    } finally {
      setUpdatingId(null)
    }
  }

  const handleSubmit = async (action: Action) => {
    const fields=await review('Soumettre la réalisation',action.title,[
      {key:'proofLink',label:'Lien de preuve',type:'url',optional:true},
      {key:'comment',label:'Commentaire',optional:true},
    ])
    if(!fields)return
    const {proofLink,comment}=fields
    try {
      setUpdatingId(action.id)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const updated = await apiClient.actions.submit(action.id, {
        actor: action.assignee,
        proof_link: proofLink || null,
        comment: comment || null,
      })
      setActions(prev => prev.map(a => a.id === action.id ? updated : a))
      showToast({ type: 'success', title: 'Réalisation soumise', message: 'En attente de validation par le responsable' })
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Soumission échouée' })
    } finally {
      setUpdatingId(null)
    }
  }

  const filteredActions = actions.filter(action => {
    if (filters.status && action.status !== filters.status) return false
    if (filters.assignee && action.assignee !== filters.assignee) return false
    if (filters.search) {
      const search = filters.search.toLowerCase()
      if (!action.title.toLowerCase().includes(search) &&
          !action.assignee.toLowerCase().includes(search)) return false
    }
    return true
  })

  const assignees = [...new Set(actions.map(a => a.assignee))].filter(Boolean)

  const statusOptions: { value: string; label: string }[] = [
    { value: '', label: 'Tous les statuts' },
    { value: 'TODO', label: 'À faire' },
    { value: 'IN_PROGRESS', label: 'En cours' },
    { value: 'BLOCKED', label: 'Bloqué' },
    { value: 'IN_REVIEW', label: 'En validation' },
    { value: 'APPROVED', label: 'Validé' },
  ]

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement des actions…</p>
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
          <h1 className="page-title">Suivi des actions</h1>
          <p className="page-subtitle">{filteredActions.length} action(s) sur {actions.length} au total</p>
        </div>
      </div>

      <div className="track-filters" role="group" aria-label="Parcourir les actions par état">
        {statusOptions.map(opt=><button key={opt.value} type="button" aria-pressed={filters.status===opt.value}
          onClick={()=>setFilters(prev=>({...prev,status:opt.value}))}>
          <span>{opt.label}</span><strong>{actions.filter(a=>!opt.value||a.status===opt.value).length}</strong>
        </button>)}
      </div>
      <div className="card" style={{ marginBottom: '20px' }}>
        <div className="card-content">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', alignItems: 'end' }}>
            <div className="form-group">
              <label htmlFor="filter-search" className="form-label">Recherche</label>
              <input
                type="text"
                id="filter-search"
                className="form-input"
                placeholder="Titre, responsable…"
                value={filters.search}
                onChange={e => setFilters(prev => ({ ...prev, search: e.target.value }))}
              />
            </div>
            <div className="form-group">
              <label htmlFor="filter-status" className="form-label">Statut</label>
              <select
                id="filter-status"
                className="form-select"
                value={filters.status}
                onChange={e => setFilters(prev => ({ ...prev, status: e.target.value }))}
              >
                {statusOptions.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="filter-assignee" className="form-label">Responsable</label>
              <select
                id="filter-assignee"
                className="form-select"
                value={filters.assignee}
                onChange={e => setFilters(prev => ({ ...prev, assignee: e.target.value }))}
              >
                <option value="">Tous les responsables</option>
                {assignees.map(a => <option key={a} value={a}>{a}</option>)}
              </select>
            </div>
          </div>
        </div>
      </div>

      {filteredActions.length === 0 ? (
        <div className="card">
          <div className="card-content">
            <div className="empty-state">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                <path d="M9 11l3 3L22 4"/>
                <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>
              </svg>
              <h3>{actions.length === 0 ? 'Aucune action' : 'Aucun résultat'}</h3>
              <p>{actions.length === 0
                ? 'Importez une réunion et validez des propositions pour créer des actions'
                : 'Aucune action ne correspond aux filtres sélectionnés'}</p>
              {actions.length === 0 && (
                <a href="/meetings/import" className="btn btn-primary" style={{ marginTop: '12px' }}>Importer une réunion</a>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="card-content" style={{ padding: 0 }}>
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th style={{ width: '35%' }}>Action</th>
                    <th style={{ width: '15%' }}>Responsable</th>
                    <th style={{ width: '15%' }}>Échéance</th>
                    <th style={{ width: '15%' }}>Statut</th>
                    <th style={{ width: '20%' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredActions.map(action => (
                    <tr key={action.id}>
                      <td>
                        <div style={{ fontWeight: 500 }}>{action.title}</div>
                        <div style={{ fontSize: '12px', color: 'var(--color-text-muted)' }}>
                          <Link to={`/meetings/${action.meeting_id}`}>{meetingNames[action.meeting_id] || "Voir la réunion"}</Link>
                        </div>
                      </td>
                      <td><span className="action-assignee">{action.assignee}</span></td>
                      <td>
                        {action.due_date ? (
                          <span className={`action-due-date ${isOverdue(action.due_date) && action.status !== 'APPROVED' ? 'overdue' : ''}`}>
                            {formatDate(action.due_date)}
                            {isOverdue(action.due_date) && action.status !== 'APPROVED' && ' (retard)'}
                          </span>
                        ) : '—'}
                      </td>
                      <td><StatusBadge status={action.status} /></td>
                      <td>
                        <ActionMenu
                          action={action}
                          updating={updatingId === action.id}
                          onStatusChange={handleStatusChange}
                          onSubmit={handleSubmit}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ActionMenu({
  action,
  updating,
  onStatusChange,
  onSubmit,
}: {
  action: Action
  updating: boolean
  onStatusChange: (action: Action, status: ActionStatusUpdate) => void
  onSubmit: (action: Action) => void
}) {
  const navigate=useNavigate()
  const [open, setOpen] = useState(false)

  const canTransition = (from: ActionStatus, to: ActionStatus): boolean => {
    const transitions: Record<ActionStatus, ActionStatus[]> = {
      TODO: ['IN_PROGRESS', 'BLOCKED'],
      IN_PROGRESS: ['BLOCKED', 'IN_REVIEW', 'TODO'],
      BLOCKED: ['TODO', 'IN_PROGRESS'],
      IN_REVIEW: ['APPROVED', 'IN_PROGRESS'],
      APPROVED: [],
    }
    return transitions[from]?.includes(to) ?? false
  }

  const editableStatuses: ActionStatusUpdate[] = ['TODO', 'IN_PROGRESS', 'BLOCKED']
  const availableStatuses = editableStatuses.filter(status => canTransition(action.status, status))

  return (
    <div className="dropdown" onKeyDown={e=>{if(e.key==='Escape')setOpen(false)}} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget))setOpen(false)}}>
      <button
        className="btn btn-ghost btn-icon btn-sm"
        onClick={() => setOpen(!open)}
        aria-expanded={open}

        aria-label="Actions pour cette tâche"
        disabled={updating}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="1" />
          <circle cx="19" cy="12" r="1" />
          <circle cx="5" cy="12" r="1" />
        </svg>
      </button>
      {open && (
        <div className="dropdown-menu" role="group" aria-label="Modifier la tâche">
          {availableStatuses.map(status => (
            <button
              key={status}
              className="dropdown-item"

              onClick={() => { onStatusChange(action, status); setOpen(false) }}
              disabled={updating}
            >
              <StatusIcon status={status} style={{ marginRight: '8px' }} />
              Passer en {getStatusLabel(status)}
            </button>
          ))}
          {action.status === 'IN_PROGRESS' && (
            <>
              <div className="dropdown-divider" />
              <button
                className="dropdown-item"

                onClick={() => { onSubmit(action); setOpen(false) }}
                disabled={updating}
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '8px' }}>
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
                Soumettre la réalisation
              </button>
            </>
          )}
          {action.status === 'IN_REVIEW' && (
            <>
              <div className="dropdown-divider" />
              <span className="dropdown-item" style={{ color: 'var(--color-success)', fontWeight: 500 }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '8px' }}>
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <polyline points="22 4 12 14.01 9 11.01" />
                </svg>
                En attente de validation
              </span>
            </>
          )}
          <div className="dropdown-divider" />
          <button
            className="dropdown-item"

            onClick={() => { navigate('/history?action='+encodeURIComponent(action.id)); setOpen(false) }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '8px' }}>
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            Voir l'historique
          </button>
        </div>
      )}
    </div>
  )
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

function StatusIcon({ status, style }: { status: string; style?: React.CSSProperties }) {
  const icons: Record<string, JSX.Element> = {
    TODO: <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>,
    IN_PROGRESS: <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>,
    BLOCKED: <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>,
    IN_REVIEW: <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>,
    APPROVED: <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>,
  }
  return <span style={style}>{icons[status] || icons.TODO}</span>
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

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

function isOverdue(dateStr: string): boolean {
  return new Date(dateStr) < new Date()
}
