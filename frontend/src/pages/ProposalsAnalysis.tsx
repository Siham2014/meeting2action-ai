import { review } from '../lib/review'
import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { Proposal, ProposalUpdateRequest } from '../types'
import { useToast } from '../components/ToastContainer'

export function ProposalsAnalysis() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [meetingTitle, setMeetingTitle] = useState('')
  const [proposals, setProposals] = useState<Proposal[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editData, setEditData] = useState<ProposalUpdateRequest>({})
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (id) loadProposals()
  }, [id])

  const loadProposals = async () => {
    try {
      setLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const meeting = await apiClient.meetings.get(id!)
      setMeetingTitle(meeting.title)
      setProposals(meeting.proposals || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de chargement')
    } finally {
      setLoading(false)
    }
  }

  const handleEdit = (proposal: Proposal) => {
    setEditingId(proposal.id)
    setEditData({
      text: proposal.text,
      assignee: proposal.assignee || '',
      due_date: proposal.due_date || '',
      source_quote: proposal.source_quote,
    })
  }

  const handleSaveEdit = async (proposalId: string) => {
    try {
      setSaving(proposalId)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const updated = await apiClient.proposals.update(proposalId, editData)
      setProposals(prev => prev.map(p => p.id === proposalId ? updated : p))
      setEditingId(null)
      setEditData({})
      showToast({ type: 'success', title: 'Proposition mise à jour' })
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Échec de la mise à jour' })
    } finally {
      setSaving(null)
    }
  }

  const handleApprove = async (proposal: Proposal) => {
    const fields = await review('Créer la tâche', proposal.text, [
      {key:'assignee',label:'Responsable',value:proposal.assignee},
      {key:'dueDate',label:'Échéance',type:'date',value:proposal.due_date,optional:true},
    ])
    if (!fields) return
    const {assignee,dueDate}=fields
    try {
      const apiClient = USE_MOCK_MODE ? mockApi : api
      await apiClient.proposals.approve(proposal.id, {
        reviewer: 'Organisateur',
        assignee,
        due_date: dueDate || null,
      })
      showToast({ type: 'success', title: 'Proposition approuvée', message: 'Action créée et attribuée' })
      loadProposals()
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Approbation échouée' })
    }
  }

  const handleReject = async (proposal: Proposal) => {
    const reason = (await review('Rejeter la proposition', proposal.text, [{key:'reason',label:'Motif du rejet'}]))?.reason
    if (!reason) return

    try {
      const apiClient = USE_MOCK_MODE ? mockApi : api
      await apiClient.proposals.reject(proposal.id, { reviewer: 'Organisateur', reason })
      showToast({ type: 'success', title: 'Proposition rejetée' })
      loadProposals()
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Rejet échoué' })
    }
  }

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement des propositions…</p>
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
        <button className="btn btn-primary" onClick={loadProposals}>Réessayer</button>
      </div>
    )
  }

  const proposedCount = proposals.filter(p => p.status === 'PROPOSED').length
  const approvedCount = proposals.filter(p => p.status === 'APPROVED').length
  const rejectedCount = proposals.filter(p => p.status === 'REJECTED').length

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to={`/meetings/${id}`} className="btn btn-ghost btn-sm" style={{ marginBottom: '12px' }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <line x1="19" y1="12" x2="5" y2="12" />
              <polyline points="12 19 5 12 12 5" />
            </svg>
            Retour à la réunion
          </Link>
          <h1 className="page-title">Revue des propositions</h1>
          <p className="page-subtitle">{meetingTitle} • {proposals.length} proposition(s) détectée(s)</p>
        </div>
      </div>

      <div className="stats-grid" style={{ marginBottom: '24px' }}>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-warning-light)', color: '#92400e' }}>
            <ProposalIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{proposedCount}</div>
            <div className="stat-label">À valider</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-success-light)', color: 'var(--color-success)' }}>
            <ApprovedIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{approvedCount}</div>
            <div className="stat-label">Approuvées</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-danger-light)', color: 'var(--color-danger)' }}>
            <RejectedIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{rejectedCount}</div>
            <div className="stat-label">Rejetées</div>
          </div>
        </div>
      </div>

      {proposals.length === 0 ? (
        <div className="card">
          <div className="card-content">
            <div className="empty-state">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
                <line x1="16" y1="13" x2="8" y2="13"/>
                <line x1="16" y1="17" x2="8" y2="17"/>
                <polyline points="10 9 9 9 8 9"/>
              </svg>
              <h3>Aucune proposition</h3>
              <p>Lancez l'extraction depuis la page de la réunion pour détecter les décisions</p>
              <button className="btn btn-primary" style={{ marginTop: '12px' }} onClick={() => navigate(`/meetings/${id}`)}>
                Retour à la réunion
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="card-content">
            {proposals.map(proposal => (
              <ProposalCard
                key={proposal.id}
                proposal={proposal}
                isEditing={editingId === proposal.id}
                editData={editData}
                setEditData={setEditData}
                onEdit={handleEdit}
                onSave={() => handleSaveEdit(proposal.id)}
                onCancel={() => { setEditingId(null); setEditData({}) }}
                onApprove={() => handleApprove(proposal)}
                onReject={() => handleReject(proposal)}
                saving={saving === proposal.id}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function ProposalCard({
  proposal,
  isEditing,
  editData,
  setEditData,
  onEdit,
  onSave,
  onCancel,
  onApprove,
  onReject,
  saving,
}: {
  proposal: Proposal
  isEditing: boolean
  editData: ProposalUpdateRequest
  setEditData: React.Dispatch<React.SetStateAction<ProposalUpdateRequest>>
  onEdit: (proposal: Proposal) => void
  onSave: () => void
  onCancel: () => void
  onApprove: () => void
  onReject: () => void
  saving: boolean
}) {
  const statusConfig: Record<string, { label: string; class: string }> = {
    PROPOSED: { label: 'Proposée', class: 'badge-warning' },
    APPROVED: { label: 'Approuvée', class: 'badge-success' },
    REJECTED: { label: 'Rejetée', class: 'badge-danger' },
  }
  const status = statusConfig[proposal.status] || { label: proposal.status, class: 'badge-gray' }

  if (isEditing) {
    return (
      <div className="proposal-card" style={{ borderColor: 'var(--color-primary)', boxShadow: '0 0 0 1px var(--color-primary)' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="form-group">
            <label htmlFor={`text-${proposal.id}`} className="form-label">Décision / Action *</label>
            <textarea
              id={`text-${proposal.id}`}
              className="form-textarea"
              value={editData.text || ''}
              onChange={e => setEditData(prev => ({ ...prev, text: e.target.value }))}
              rows={3}
            />
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px' }}>
            <div className="form-group">
              <label htmlFor={`assignee-${proposal.id}`} className="form-label">Responsable</label>
              <input
                type="text"
                id={`assignee-${proposal.id}`}
                className="form-input"
                value={editData.assignee || ''}
                onChange={e => setEditData(prev => ({ ...prev, assignee: e.target.value }))}
                placeholder="Nom du responsable"
              />
            </div>
            <div className="form-group">
              <label htmlFor={`due-${proposal.id}`} className="form-label">Échéance</label>
              <input
                type="date"
                id={`due-${proposal.id}`}
                className="form-input"
                value={editData.due_date || ''}
                onChange={e => setEditData(prev => ({ ...prev, due_date: e.target.value }))}
              />
            </div>
          </div>
          <div className="form-group">
            <label htmlFor={`quote-${proposal.id}`} className="form-label">Extrait source</label>
            <textarea
              id={`quote-${proposal.id}`}
              className="form-textarea"
              value={editData.source_quote || ''}
              onChange={e => setEditData(prev => ({ ...prev, source_quote: e.target.value }))}
              rows={2}
            />
          </div>
          <div className="proposal-actions">
            <button className="btn btn-primary" onClick={onSave} disabled={saving || !editData.text?.trim()}>
              {saving ? 'Enregistrement…' : 'Enregistrer'}
            </button>
            <button className="btn btn-secondary" onClick={onCancel}>Annuler</button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="proposal-card">
      <div className="proposal-header">
        <div className="proposal-text">{proposal.text}</div>
        <span className={`badge ${status.class}`}>{status.label}</span>
      </div>

      <div className="proposal-source">« {proposal.source_quote} »</div>

      <div className="proposal-meta">
        {proposal.assignee && (
          <span className="proposal-meta-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
            {proposal.assignee}
          </span>
        )}
        {proposal.due_date && (
          <span className="proposal-meta-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
              <line x1="16" y1="2" x2="16" y2="6" />
              <line x1="8" y1="2" x2="8" y2="6" />
              <line x1="3" y1="10" x2="21" y2="10" />
            </svg>
            {new Date(proposal.due_date).toLocaleDateString('fr-FR')}
          </span>
        )}
        {proposal.needs_clarification && (
          <span className="badge badge-warning" style={{ fontSize: '11px' }}>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '4px', verticalAlign: 'middle' }}>
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            À clarifier
          </span>
        )}
      </div>

      {proposal.status === 'PROPOSED' && (
        <div className="proposal-actions">
          <button className="btn btn-primary" onClick={() => onEdit(proposal)}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
            Modifier
          </button>
          <button className="btn btn-success" onClick={onApprove}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
            Approuver
          </button>
          <button className="btn btn-danger" onClick={onReject}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
            Rejeter
          </button>
        </div>
      )}

      {proposal.status === 'APPROVED' && (
        <div className="proposal-actions">
          <span className="badge badge-success" style={{ fontSize: '13px' }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px', verticalAlign: 'middle' }}>
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
            Action créée et attribuée
          </span>
        </div>
      )}

      {proposal.status === 'REJECTED' && (
        <div className="proposal-actions">
          <span className="badge badge-danger" style={{ fontSize: '13px' }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px', verticalAlign: 'middle' }}>
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
            Proposition rejetée
          </span>
        </div>
      )}
    </div>
  )
}

function ProposalIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
}

function ApprovedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
}

function RejectedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
}