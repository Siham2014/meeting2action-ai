import type { Meeting, Proposal, Action, HistoryEvent, DashboardMetrics, MeetingImportRequest, ProposalUpdateRequest, ProposalApproveRequest, ProposalRejectRequest, ActionStatusUpdateRequest, ActionSubmitRequest, ActionReviewRequest, ApiError } from '../types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

const mockDelay = (ms: number = 300) => new Promise(resolve => setTimeout(resolve, ms))

export const SAMPLE_MEETING: MeetingImportRequest = {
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

const mockMeetings: Meeting[] = [
  {
    id: 'demo-meeting-001',
    title: 'Réunion projet Alpha - Lancement',
    transcript: `Bonjour à tous, merci d'être là pour le lancement du projet Alpha.
Sara : Je propose qu'on commence par finaliser les maquettes d'ici vendredi prochain.
Youssef : D'accord, je peux m'occuper de la maquette de la page d'accueil.
Amine : Et moi je prends la maquette du dashboard utilisateur.
Sara : Parfait. Pour l'API, Youssef, tu peux regarder l'intégration avec le backend ?
Youssef : Oui, je m'en charge. Je pense que j'aurai besoin de deux semaines.
Amine : Attention, il y a une ambiguïté sur les endpoints d'authentification.
Sara : Noté, on clarifiera ça demain. Prochaine réunion dans 15 jours.`,
    participants: ['Sara', 'Youssef', 'Amine'],
    created_at: '2026-12-01T10:00:00Z',
  },
  {
    id: 'demo-meeting-002',
    title: 'Point hebdomadaire équipe frontend',
    transcript: `Point rapide sur l'avancement.
Sara : Les maquettes sont validées par le client.
Youssef : L'intégration API avance, mais bloqué sur l'auth.
Amine : Dashboard prêt pour la revue de code.
Sara : On déploie la preview vendredi.`,
    participants: ['Sara', 'Youssef', 'Amine'],
    created_at: '2026-12-08T09:00:00Z',
  },
]

const mockProposals: Proposal[] = [
  {
    id: 'prop-001',
    meeting_id: 'demo-meeting-001',
    text: 'Finaliser les maquettes du projet Alpha',
    source_quote: 'Je propose qu\'on commence par finaliser les maquettes d\'ici vendredi prochain.',
    assignee: 'Sara',
    due_date: '2026-12-06',
    needs_clarification: false,
    status: 'PROPOSED',
  },
  {
    id: 'prop-002',
    meeting_id: 'demo-meeting-001',
    text: 'Créer la maquette de la page d\'accueil',
    source_quote: 'Je peux m\'occuper de la maquette de la page d\'accueil.',
    assignee: 'Youssef',
    due_date: '2026-12-06',
    needs_clarification: false,
    status: 'PROPOSED',
  },
  {
    id: 'prop-003',
    meeting_id: 'demo-meeting-001',
    text: 'Créer la maquette du dashboard utilisateur',
    source_quote: 'Et moi je prends la maquette du dashboard utilisateur.',
    assignee: 'Amine',
    due_date: '2026-12-06',
    needs_clarification: false,
    status: 'PROPOSED',
  },
  {
    id: 'prop-004',
    meeting_id: 'demo-meeting-001',
    text: 'Intégrer l\'API backend (authentification)',
    source_quote: 'Youssef, tu peux regarder l\'intégration avec le backend ?',
    assignee: 'Youssef',
    due_date: '2026-12-15',
    needs_clarification: true,
    status: 'PROPOSED',
  },
]

type MockProposalTemplate = Omit<Proposal, 'id' | 'meeting_id' | 'status'>

function normalizeTranscript(transcript: string): string {
  return transcript.trim().replace(/\s+/g, ' ')
}

const mockProposalTemplates: Record<string, MockProposalTemplate[]> = {
  [normalizeTranscript(SAMPLE_MEETING.transcript)]: mockProposals
    .filter(proposal => proposal.meeting_id === 'demo-meeting-001')
    .map(({ id: _id, meeting_id: _meetingId, status: _status, ...proposal }) => proposal),
  [normalizeTranscript(mockMeetings[1].transcript)]: [
    {
      text: 'Déployer la preview vendredi',
      source_quote: 'Sara : On déploie la preview vendredi.',
      needs_clarification: true,
    },
  ],
}

const mockActions: Action[] = [
  {
    id: 'action-001',
    meeting_id: 'demo-meeting-001',
    proposal_id: 'prop-001',
    title: 'Finaliser les maquettes du projet Alpha',
    assignee: 'Sara',
    due_date: '2026-12-06',
    status: 'APPROVED',
    proof_link: 'https://figma.com/mockups/alpha',
    updated_at: '2026-12-05T10:00:00Z',
  },
  {
    id: 'action-002',
    meeting_id: 'demo-meeting-001',
    proposal_id: 'prop-002',
    title: 'Créer la maquette de la page d\'accueil',
    assignee: 'Youssef',
    due_date: '2026-12-06',
    status: 'IN_PROGRESS',
    updated_at: '2026-12-04T14:00:00Z',
  },
  {
    id: 'action-003',
    meeting_id: 'demo-meeting-001',
    proposal_id: 'prop-003',
    title: 'Créer la maquette du dashboard utilisateur',
    assignee: 'Amine',
    due_date: '2026-12-06',
    status: 'IN_REVIEW',
    proof_link: 'https://github.com/team/dashboard-pr-42',
    updated_at: '2026-12-05T09:00:00Z',
  },
  {
    id: 'action-004',
    meeting_id: 'demo-meeting-001',
    proposal_id: 'prop-004',
    title: 'Intégrer l\'API backend (authentification)',
    assignee: 'Youssef',
    due_date: '2026-12-15',
    status: 'BLOCKED',
    updated_at: '2026-12-03T11:00:00Z',
  },
]

const mockHistory: HistoryEvent[] = [
  { id: 'hist-001', action_id: 'action-001', actor: 'Sara', event_type: 'CREATED', timestamp: '2026-12-01T10:30:00Z', comment: 'Action créée suite à validation de la proposition' },
  { id: 'hist-002', action_id: 'action-001', actor: 'Sara', event_type: 'SUBMITTED', timestamp: '2026-12-05T09:00:00Z', comment: 'Maquettes finalisées sur Figma' },
  { id: 'hist-003', action_id: 'action-001', actor: 'Sara', event_type: 'APPROVED', timestamp: '2026-12-05T10:00:00Z', comment: 'Validé par le chef de projet' },
  { id: 'hist-004', action_id: 'action-002', actor: 'Youssef', event_type: 'CREATED', timestamp: '2026-12-01T10:30:00Z', comment: 'Action créée suite à validation de la proposition' },
  { id: 'hist-005', action_id: 'action-002', actor: 'Youssef', event_type: 'STATUS_CHANGED', timestamp: '2026-12-04T14:00:00Z', comment: 'Passé en cours de développement' },
  { id: 'hist-006', action_id: 'action-003', actor: 'Amine', event_type: 'CREATED', timestamp: '2026-12-01T10:30:00Z', comment: 'Action créée suite à validation de la proposition' },
  { id: 'hist-007', action_id: 'action-003', actor: 'Amine', event_type: 'SUBMITTED', timestamp: '2026-12-05T09:00:00Z', comment: 'PR ouverte pour revue de code' },
  { id: 'hist-008', action_id: 'action-004', actor: 'Youssef', event_type: 'CREATED', timestamp: '2026-12-01T10:30:00Z', comment: 'Action créée suite à validation de la proposition' },
  { id: 'hist-009', action_id: 'action-004', actor: 'Youssef', event_type: 'STATUS_CHANGED', timestamp: '2026-12-03T11:00:00Z', comment: 'Bloqué : endpoints auth non documentés' },
]

const mockDashboard: DashboardMetrics = {
  total_actions: 4,
  blocked: 1,
  in_review: 1,
  approved: 1,
  overdue: 0,
}

async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  if (USE_MOCK) {
    await mockDelay()
    throw new Error('MOCK_MODE')
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  })

  if (!response.ok) {
    const error: ApiError = await response.json().catch(() => ({ detail: 'Erreur inconnue' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

export const api = {
  health: () => fetchApi<{ status: string }>('/health'),

  meetings: {
    list: () => fetchApi<{ items: Meeting[] }>('/meetings'),
    get: (id: string) => fetchApi<Meeting>(`/meetings/${id}`),
    create: (data: MeetingImportRequest) => fetchApi<Meeting>('/meetings', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
    extract: (id: string) => fetchApi<{ proposals: Proposal[] }>(`/meetings/${id}/extract`, {
      method: 'POST',
    }),
    getActions: (id: string) => fetchApi<{ items: Action[] }>(`/meetings/${id}/actions`),
  },

  proposals: {
    update: (id: string, data: ProposalUpdateRequest) => fetchApi<Proposal>(`/proposals/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
    approve: (id: string, data: ProposalApproveRequest) => fetchApi<Action>(`/proposals/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
    reject: (id: string, data: ProposalRejectRequest) => fetchApi<Proposal>(`/proposals/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  },

  actions: {
    updateStatus: (id: string, data: ActionStatusUpdateRequest) => fetchApi<Action>(`/actions/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
    submit: (id: string, data: ActionSubmitRequest) => fetchApi<Action>(`/actions/${id}/submit`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
    review: (id: string, data: ActionReviewRequest) => fetchApi<Action>(`/actions/${id}/review`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
    getHistory: (id: string) => fetchApi<{ items: HistoryEvent[] }>(`/actions/${id}/history`),
  },

  dashboard: () => fetchApi<DashboardMetrics>('/dashboard'),
}

export const mockApi = {
  health: async () => ({ status: 'ok' }),

  meetings: {
    list: async () => ({ items: mockMeetings }),
    get: async (id: string) => {
      const meeting = mockMeetings.find(m => m.id === id)
      if (!meeting) throw new Error('Réunion non trouvée')
      return { ...meeting, proposals: mockProposals.filter(p => p.meeting_id === id), actions: mockActions.filter(a => a.meeting_id === id) }
    },
    create: async (data: MeetingImportRequest) => {
      const newMeeting: Meeting = {
        id: `meeting-${Date.now()}`,
        title: data.title,
        transcript: data.transcript,
        participants: data.participants,
        created_at: new Date().toISOString(),
      }
      mockMeetings.push(newMeeting)
      return newMeeting
    },
    extract: async (id: string) => {
      const meeting = mockMeetings.find(item => item.id === id)
      if (!meeting) throw new Error('Réunion non trouvée')

      const existingProposals = mockProposals.filter(proposal => proposal.meeting_id === id)
      if (existingProposals.length > 0) return { proposals: existingProposals }

      const templates = mockProposalTemplates[normalizeTranscript(meeting.transcript)]
      if (!templates) return { proposals: [] }

      const proposals = templates.map((template, index): Proposal => ({
        ...template,
        id: `${id}-proposal-${index + 1}`,
        meeting_id: id,
        status: 'PROPOSED',
      }))
      mockProposals.push(...proposals)
      return { proposals }
    },
    getActions: async (id: string) => ({ items: mockActions.filter(a => a.meeting_id === id) }),
  },

  proposals: {
    update: async (id: string, data: ProposalUpdateRequest) => {
      const idx = mockProposals.findIndex(p => p.id === id)
      if (idx === -1) throw new Error('Proposition non trouvée')
      const updatedData = { ...data, due_date: data.due_date || undefined }
      mockProposals[idx] = { ...mockProposals[idx], ...updatedData }
      return mockProposals[idx]
    },
    approve: async (id: string, data: ProposalApproveRequest) => {
      const proposal = mockProposals.find(p => p.id === id)
      if (!proposal) throw new Error('Proposition non trouvée')
      proposal.status = 'APPROVED'
      const newAction: Action = {
        id: `action-${Date.now()}`,
        meeting_id: proposal.meeting_id,
        proposal_id: proposal.id,
        title: proposal.text,
        assignee: data.assignee,
        due_date: data.due_date || undefined,
        status: 'TODO',
        updated_at: new Date().toISOString(),
      }
      mockActions.push(newAction)
      mockHistory.push({
        id: `hist-${Date.now()}`,
        action_id: newAction.id,
        actor: data.reviewer,
        event_type: 'CREATED',
        timestamp: new Date().toISOString(),
        comment: 'Action créée suite à validation de la proposition',
      })
      return newAction
    },
    reject: async (id: string, _data: ProposalRejectRequest) => {
      const proposal = mockProposals.find(p => p.id === id)
      if (!proposal) throw new Error('Proposition non trouvée')
      proposal.status = 'REJECTED'
      return proposal
    },
  },

  actions: {
    updateStatus: async (id: string, data: ActionStatusUpdateRequest) => {
      const action = mockActions.find(a => a.id === id)
      if (!action) throw new Error('Action non trouvée')
      action.status = data.status
      action.updated_at = new Date().toISOString()
      mockHistory.push({
        id: `hist-${Date.now()}`,
        action_id: action.id,
        actor: data.actor,
        event_type: 'STATUS_CHANGED',
        timestamp: new Date().toISOString(),
        comment: data.comment || undefined,
      })
      return action
    },
    submit: async (id: string, data: ActionSubmitRequest) => {
      const action = mockActions.find(a => a.id === id)
      if (!action) throw new Error('Action non trouvée')
      action.status = 'IN_REVIEW'
      action.proof_link = data.proof_link || undefined
      action.updated_at = new Date().toISOString()
      mockHistory.push({
        id: `hist-${Date.now()}`,
        action_id: action.id,
        actor: data.actor,
        event_type: 'SUBMITTED',
        timestamp: new Date().toISOString(),
        comment: data.comment || undefined,
      })
      return action
    },
    review: async (id: string, data: ActionReviewRequest) => {
      const action = mockActions.find(a => a.id === id)
      if (!action) throw new Error('Action non trouvée')
      if (data.decision === 'approve') {
        action.status = 'APPROVED'
        mockHistory.push({
          id: `hist-${Date.now()}`,
          action_id: action.id,
          actor: data.reviewer,
          event_type: 'APPROVED',
          timestamp: new Date().toISOString(),
          comment: data.comment || undefined,
        })
      } else {
        action.status = 'IN_PROGRESS'
        mockHistory.push({
          id: `hist-${Date.now()}`,
          action_id: action.id,
          actor: data.reviewer,
          event_type: 'CHANGES_REQUESTED',
          timestamp: new Date().toISOString(),
          comment: data.comment || undefined,
        })
      }
      action.updated_at = new Date().toISOString()
      return action
    },
    getHistory: async (id: string) => ({ items: mockHistory.filter(h => h.action_id === id) }),
  },

  dashboard: async () => mockDashboard,
}

export const USE_MOCK_MODE = USE_MOCK