import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api, mockApi, USE_MOCK_MODE } from '../api'
import { Meeting, Proposal } from '../types'
import { useToast } from '../components/ToastContainer'

export function MeetingDetail() {
  const { id } = useParams<{ id: string }>()
  const { showToast } = useToast()
  const [meeting, setMeeting] = useState<Meeting | null>(null)
  const [proposals, setProposals] = useState<Proposal[]>([])
  const [loading, setLoading] = useState(true)
  const [extracting, setExtracting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (id) loadMeeting()
  }, [id])

  const loadMeeting = async () => {
    try {
      setLoading(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const data = await apiClient.meetings.get(id!)
      setMeeting(data)
      setProposals(data.proposals || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de chargement')
    } finally {
      setLoading(false)
    }
  }

  const handleExtract = async () => {
    if (!id) return
    try {
      setExtracting(true)
      const apiClient = USE_MOCK_MODE ? mockApi : api
      const { proposals: newProposals } = await apiClient.meetings.extract(id)
      setProposals(newProposals)
      if (meeting) setMeeting({ ...meeting, proposals: newProposals })
      showToast({ type: 'success', title: 'Analyse terminée', message: `${newProposals.length} proposition(s) détectée(s)` })
    } catch (err) {
      showToast({ type: 'error', title: 'Erreur', message: err instanceof Error ? err.message : 'Extraction échouée' })
    } finally {
      setExtracting(false)
    }
  }

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Chargement de la réunion…</p>
      </div>
    )
  }

  if (error || !meeting) {
    return (
      <div className="error-state" role="alert">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <h3>Réunion introuvable</h3>
        <p>{error || 'Cette réunion n\'existe pas'}</p>
        <Link to="/dashboard" className="btn btn-primary">Retour au tableau de bord</Link>
      </div>
    )
  }

  const proposalStatusCounts = proposals.reduce((acc, p) => {
    acc[p.status] = (acc[p.status] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to="/dashboard" className="btn btn-ghost btn-sm" style={{ marginBottom: '12px' }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
              <line x1="19" y1="12" x2="5" y2="12" />
              <polyline points="12 19 5 12 12 5" />
            </svg>
            Retour
          </Link>
          <h1 className="page-title">{meeting.title}</h1>
          <p className="page-subtitle">
            {meeting.participants?.join(', ') || 'Aucun participant'}
            {meeting.created_at && ` • ${new Date(meeting.created_at).toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' })}`}
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <Link to={`/meetings/${id}/live`} className="btn btn-secondary">Salle en direct</Link>
          <Link to={`/meetings/${id}/review`} className="btn btn-secondary">Revue finale</Link>
          {proposals.length === 0 ? (
            <button className="btn btn-primary" disabled style={{ opacity: 0.5, cursor: 'not-allowed' }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="16" y1="13" x2="8" y2="13" />
                <line x1="16" y1="17" x2="8" y2="17" />
                <polyline points="10 9 9 9 8 9" />
              </svg>
              Voir les propositions
            </button>
          ) : (
            <Link to={`/meetings/${id}/proposals`} className="btn btn-primary">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="16" y1="13" x2="8" y2="13" />
                <line x1="16" y1="17" x2="8" y2="17" />
                <polyline points="10 9 9 9 8 9" />
              </svg>
              Voir les propositions
            </Link>
          )}
          <button className="btn btn-secondary" onClick={handleExtract} disabled={extracting}>
            {extracting ? (
              <>
                <svg className="spinner" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                  <circle cx="12" cy="12" r="10" strokeOpacity="0.25" />
                  <path d="M12 2a10 10 0 0 1 10 10" strokeOpacity="1" strokeLinecap="round" />
                </svg>
                Analyse…
              </>
            ) : (
              <>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }} aria-hidden="true">
                  <path d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                Extraire les décisions
              </>
            )}
          </button>
        </div>
      </div>

      <div className="meeting-route" aria-label="Étapes de la réunion">
        <span>01 · Transcription</span>
        <Link to={`/meetings/${id}/proposals`}>02 · Propositions ({proposals.length})</Link>
        <Link to={`/meetings/${id}/review`}>03 · Revue par personne</Link>
        <Link to="/actions">04 · Suivi</Link>
      </div>
      <div className="stats-grid" style={{ marginBottom: '24px' }}>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-primary-light)', color: 'var(--color-primary)' }}>
            <ProposalIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{proposals.length}</div>
            <div className="stat-label">Propositions détectées</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-success-light)', color: 'var(--color-success)' }}>
            <ApprovedIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{proposalStatusCounts.APPROVED || 0}</div>
            <div className="stat-label">Approuvées</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-warning-light)', color: '#92400e' }}>
            <PendingIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{proposalStatusCounts.PROPOSED || 0}</div>
            <div className="stat-label">En attente</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon" style={{ background: 'var(--color-danger-light)', color: 'var(--color-danger)' }}>
            <RejectedIcon aria-hidden="true" />
          </div>
          <div className="stat-content">
            <div className="stat-value">{proposalStatusCounts.REJECTED || 0}</div>
            <div className="stat-label">Rejetées</div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Transcription</h2>
        </div>
        <div className="card-content">
          <div style={{
            background: 'var(--color-bg)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-md)',
            padding: '16px',
            maxHeight: '300px',
            overflow: 'auto',
            whiteSpace: 'pre-wrap',
            fontSize: '13px',
            lineHeight: '1.6',
            fontFamily: 'inherit'
          }}>
            {meeting.transcript}
          </div>
        </div>
      </div>

      {proposals.length > 0 && (
        <div className="card" style={{ marginTop: '20px' }}>
          <div className="card-header">
            <h2 className="card-title">Propositions détectées</h2>
          </div>
          <div className="card-content">
            {proposals.map(proposal => (
              <div key={proposal.id} className="proposal-card" style={{ marginBottom: '16px' }}>
                <div className="proposal-header">
                  <div className="proposal-text">{proposal.text}</div>
                  <StatusBadge status={proposal.status} />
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
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  const config: Record<string, { label: string; class: string }> = {
    PROPOSED: { label: 'Proposée', class: 'badge-warning' },
    APPROVED: { label: 'Approuvée', class: 'badge-success' },
    REJECTED: { label: 'Rejetée', class: 'badge-danger' },
  }
  const c = config[status] || { label: status, class: 'badge-gray' }
  return <span className={`badge ${c.class}`}>{c.label}</span>
}

function ProposalIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
}

function ApprovedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
}

function PendingIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
}

function RejectedIcon({ className }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
}