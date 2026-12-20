// Production always uses the same-origin HTTPS rewrite, even with stale Vite env.
export const API_BASE_URL = import.meta.env.PROD
  ? '/api'
  : import.meta.env.VITE_API_BASE_URL || '/api'

export function apiHeaders(init?: HeadersInit) {
  const headers = new Headers(init)
  if (import.meta.env.PROD) {
    const key = 'meeting2action.workspace.v1'
    let workspace = localStorage.getItem(key)
    if (!workspace) {
      workspace = crypto.randomUUID()
      localStorage.setItem(key, workspace)
    }
    headers.set('X-Workspace', workspace)
  }
  return headers
}
