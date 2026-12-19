import type {
  AnalyzeResult, AgentMode, AgentQuestion, AudioResult, Frequency, LiveSessionInfo, LiveState,
  NotificationConfig, NotificationLogEntry, NotificationPreview, ReviewData, Segment, TeamMember,
} from '../types/live'

// Le jeton n8n n'existe QUE côté backend : le navigateur n'appelle jamais n8n.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
const DEMO_ROLE = import.meta.env.VITE_DEMO_ROLE || 'organizer'

async function req<T>(path: string, init: RequestInit = {}, json = true): Promise<T> {
  const headers = new Headers(init.headers)
  if (json && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  headers.set('X-Demo-Role', DEMO_ROLE)
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
  } catch {
    throw new Error('Connexion au serveur perdue')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Erreur inconnue' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }
  return response.json()
}

const post = <T,>(path: string, body?: unknown) =>
  req<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) })
const patch = <T,>(path: string, body: unknown) =>
  req<T>(path, { method: 'PATCH', body: JSON.stringify(body) })

const live = (id: string, suffix = '') => `/meetings/${id}/live${suffix}`

export const liveApi = {
  state: (id: string) => req<LiveState>(live(id)),
  start: (id: string, body: { mic_consent: boolean; agent_mode: AgentMode; agent_frequency: Frequency; agent_enabled: boolean }) =>
    post<LiveState>(live(id, '/start'), body),
  pause: (id: string) => post<LiveState>(live(id, '/pause')),
  resume: (id: string) => post<LiveState>(live(id, '/resume')),
  stop: (id: string) => post<LiveState>(live(id, '/stop')),
  settings: (id: string, body: Partial<Pick<LiveSessionInfo, 'agent_enabled' | 'agent_mode' | 'agent_frequency'>>) =>
    patch<LiveSessionInfo>(live(id, '/settings'), body),
  addSegment: (id: string, body: { client_id: string; text: string; speaker: string | null }) =>
    post<{ status: string; segment: Segment | null }>(live(id, '/segments'), body),
  patchSegment: (id: string, segmentId: string, body: { text?: string; speaker?: string | null }) =>
    patch<Segment>(live(id, `/segments/${segmentId}`), body),
  postAudio: (id: string, wav: Blob, clientId: string, startMs: number, agentSpeaking: boolean) =>
    req<AudioResult>(
      live(id, `/audio?client_id=${encodeURIComponent(clientId)}&start_ms=${startMs}&agent_speaking=${agentSpeaking}`),
      { method: 'POST', body: wav, headers: { 'Content-Type': 'application/octet-stream' } },
      false,
    ),
  analyze: (id: string, force = false, segmentIds?: string[]) =>
    post<AnalyzeResult>(live(id, '/analyze'), { force, segment_ids: segmentIds ?? null }),
  answer: (id: string, questionId: string, text: string, answeredBy: string) =>
    post<AgentQuestion>(live(id, `/questions/${questionId}/answer`), { text, answered_by: answeredBy }),
  dismiss: (id: string, questionId: string) => post<AgentQuestion>(live(id, `/questions/${questionId}/dismiss`)),

  participants: {
    list: (id: string) => req<{ items: TeamMember[] }>(`/meetings/${id}/participants`),
    add: (id: string, body: { full_name: string; email: string | null; role: string; attendance: string }) =>
      post<TeamMember>(`/meetings/${id}/participants`, body),
    patch: (id: string, pid: string, body: Partial<Pick<TeamMember, 'full_name' | 'email' | 'role' | 'attendance'>>) =>
      patch<TeamMember>(`/meetings/${id}/participants/${pid}`, body),
    remove: (id: string, pid: string) => req<{ deleted: string }>(`/meetings/${id}/participants/${pid}`, { method: 'DELETE' }),
  },
  review: (id: string) => req<ReviewData>(`/meetings/${id}/review`),
  notifications: {
    config: () => req<NotificationConfig>('/notifications/config'),
    preview: (id: string, eventType: string) =>
      req<{ config: NotificationConfig; items: NotificationPreview[] }>(
        `/meetings/${id}/notifications/preview?event_type=${encodeURIComponent(eventType)}`),
    send: (id: string, body: { event_type: string; participant_ids?: string[]; confirm: boolean }) =>
      post<{ mode: string; results: NotificationLogEntry[] }>(`/meetings/${id}/notifications/send`, body),
    history: (id: string) => req<{ items: NotificationLogEntry[] }>(`/meetings/${id}/notifications`),
  },
}
