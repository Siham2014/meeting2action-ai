export type ProposalStatus = 'PROPOSED' | 'APPROVED' | 'REJECTED'

export type ActionStatus = 'TODO' | 'IN_PROGRESS' | 'BLOCKED' | 'IN_REVIEW' | 'APPROVED'

export type ActionStatusUpdate = Extract<ActionStatus, 'TODO' | 'IN_PROGRESS' | 'BLOCKED'>

export interface Proposal {
  id: string
  meeting_id: string
  text: string
  source_quote: string
  assignee?: string
  due_date?: string
  needs_clarification: boolean
  status: ProposalStatus
}

export interface Action {
  id: string
  meeting_id: string
  proposal_id: string
  title: string
  assignee: string
  due_date?: string
  status: ActionStatus
  proof_link?: string
  updated_at: string
}

export interface HistoryEvent {
  id: string
  action_id: string
  actor: string
  event_type: string
  timestamp: string
  comment?: string
}

export interface Meeting {
  id: string
  title: string
  transcript: string
  participants: string[]
  proposals?: Proposal[]
  actions?: Action[]
  created_at?: string
}

export interface DashboardMetrics {
  total_meetings: number
  total_actions: number
  in_progress: number
  blocked: number
  in_review: number
  approved: number
  overdue: number
}

export interface MeetingImportRequest {
  title: string
  transcript: string
  participants: string[]
}

export interface ProposalUpdateRequest {
  text?: string
  assignee?: string
  due_date?: string | null
  source_quote?: string
}

export interface ProposalApproveRequest {
  reviewer: string
  assignee: string
  due_date: string | null
}

export interface ProposalRejectRequest {
  reviewer: string
  reason: string
}

export interface ActionStatusUpdateRequest {
  actor: string
  status: ActionStatusUpdate
  comment?: string | null
}

export interface ActionSubmitRequest {
  actor: string
  proof_link?: string | null
  comment?: string | null
}

export interface ActionReviewRequest {
  reviewer: string
  decision: 'approve' | 'request_changes'
  comment?: string | null
}

export interface ApiError {
  detail: string
}