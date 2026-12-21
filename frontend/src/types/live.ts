export type SessionStatus = 'active' | 'paused' | 'stopped'
export type AgentMode = 'chat' | 'voice'
export type Frequency = 'low' | 'normal' | 'high'

export interface LiveSessionInfo {
  id: string
  meeting_id: string
  status: SessionStatus
  mic_consent: boolean
  audio_persisted: boolean
  agent_enabled: boolean
  agent_mode: AgentMode
  agent_frequency: Frequency
  analysis_status: string
  analysis_error: string | null
  last_analysis_at: string | null
  started_at: string
  ended_at: string | null
}

export interface Segment {
  id: string
  seq: number
  client_id: string
  speaker: string | null
  speaker_confirmed: boolean
  text: string
  start_ms: number
  source: 'stt' | 'manual' | 'answer'
  edited: boolean
  created_at: string
}

export interface LiveProposal {
  id: string
  text: string
  source_quote: string
  assignee: string | null
  due_date: string | null
  needs_clarification: boolean
  status: 'PROPOSED' | 'APPROVED' | 'REJECTED'
  unconfirmed: boolean
  kind: string
  confidence: number | null
  uncertainty: string | null
  evidence_text: string | null
  engine: string | null
  confirmed_by: string | null
}

export interface Insight {
  id: string
  kind: 'decision' | 'blocker' | 'superseded' | 'completed'
  text: string
}

export interface AgentQuestion {
  id: string
  proposal_id: string | null
  kind: 'assignee' | 'deadline' | 'confirm'
  text: string
  status: 'pending' | 'answered' | 'dismissed'
  answer: string | null
  answered_by: string | null
  resolved: boolean
  agent_reply: string | null
  asked_at: string
}

export interface LiveState {
  meeting_id: string
  title: string
  participants: string[]
  session: LiveSessionInfo | null
  segments: Segment[]
  proposals: LiveProposal[]
  insights: Insight[]
  questions: AgentQuestion[]
  stt: { available: boolean; detail: string; provider: string }
  recovered?: boolean
}

export interface AudioResult {
  status: string
  segments: Segment[]
}

export interface AnalyzeResult {
  analysis: { status: string; reason?: string; engine?: string; new_proposals?: number; error?: string | null }
  question: AgentQuestion | null
}

export interface TeamMember {
  id: string
  meeting_id: string
  full_name: string
  email: string | null
  email_valid: boolean | null
  role: string
  attendance: 'present' | 'absent' | 'unknown'
}

export interface ReviewTask {
  id: string
  title: string
  due_date: string | null
  status: string
}

export interface ReviewGroup {
  assignee: string
  participant: TeamMember | null
  email_ready: boolean
  tasks: ReviewTask[]
}

export interface ReviewData {
  meeting_id: string
  title: string
  groups: ReviewGroup[]
  task_count: number
  pending_proposals: number
  participants_without_tasks: TeamMember[]
}

export interface NotificationConfig {
  mode: 'simulation_only' | 'real_email'
  webhook_configured: boolean
  token_configured: boolean
  allowed_recipients_count: number
  max_attempts: number
  event_types: string[]
}

export interface NotificationPreview {
  participant_id: string
  name: string
  email: string | null
  event_type: string
  subject: string
  body_text: string
  tasks: { action_id: string; title: string; due_date: string | null; status: string; overdue: boolean }[]
  problems: string[]
  already_sent: boolean
  will_send: boolean
  mode: string
}

export interface NotificationLogEntry {
  id: string
  recipient_name: string
  recipient_email: string
  event_type: string
  status: 'pending' | 'sent' | 'simulated' | 'failed' | 'skipped'
  mode: string
  attempts: number
  task_count: number
  subject: string
  provider_response: string | null
  error: string | null
  created_at: string
  sent_at: string | null
  duplicate?: boolean
  in_progress?: boolean
}
