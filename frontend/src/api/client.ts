const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api/v1'

let authToken: string | null = localStorage.getItem('watts_demo_token')

export function setAuthToken(token: string | null): void {
  authToken = token
  if (token) {
    localStorage.setItem('watts_demo_token', token)
  } else {
    localStorage.removeItem('watts_demo_token')
  }
}

export function getAuthToken(): string | null {
  return authToken
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  }
  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    let detail = `Erreur HTTP ${res.status}`
    try {
      const err = await res.json()
      detail = err.detail || detail
    } catch {
      // ignore JSON parse failure
    }
    if (res.status === 401) {
      setAuthToken(null)
    }
    throw new Error(detail)
  }
  return (await res.json()) as T
}

export const api = {
  health: () => request('/health'),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: { email: string; full_name: string; role: string } }>(
      '/auth/login',
      { method: 'POST', body: JSON.stringify({ email, password }) }
    ),
  me: () => request<{ email: string; full_name: string; role: string }>('/auth/me'),
  filters: () =>
    request<{
      categories: string[]
      lines: { line_code: string; line_name: string }[]
      products: { sku: string; product_name: string; category: string }[]
    }>('/analytics/filters'),
  kpis: (params: URLSearchParams) => request(`/analytics/kpis?${params.toString()}`),
  trends: (params: URLSearchParams) => request(`/analytics/trends?${params.toString()}`),
  anomalies: (params: URLSearchParams) => request(`/analytics/anomalies?${params.toString()}`),
  products: (params: URLSearchParams) => request(`/analytics/products?${params.toString()}`),
  mlMetrics: () => request('/ml/metrics'),
  mlPredict: (features: Record<string, unknown>, threshold?: number) =>
    request('/ml/predict', { method: 'POST', body: JSON.stringify({ features, threshold }) }),
  xaiGlobal: () => request('/xai/global'),
  xaiLocal: (body: { inspection_id?: number; features?: Record<string, unknown> }) =>
    request('/xai/local', { method: 'POST', body: JSON.stringify(body) }),
  chatSessions: () =>
    request<{ session_uuid: string; title: string; updated_at: string }[]>('/chat/sessions'),
  chatSessionHistory: (uuid: string) => request(`/chat/sessions/${uuid}`),
  chatAsk: (question: string, session_uuid?: string | null) =>
    request('/chat/ask', { method: 'POST', body: JSON.stringify({ question, session_uuid }) }),
  sqlQuery: (question: string) =>
    request('/sql/query', { method: 'POST', body: JSON.stringify({ question }) }),
  ragSearch: (question: string) =>
    request('/rag/search', { method: 'POST', body: JSON.stringify({ question }) }),
  alerts: () => request('/alerts'),
  refreshAlerts: () => request('/alerts/refresh', { method: 'POST' }),
  ackAlert: (id: number) => request(`/alerts/${id}/ack`, { method: 'POST' }),
  whatIfSimulate: (payload: Record<string, unknown>) =>
    request('/what-if/simulate', { method: 'POST', body: JSON.stringify(payload) }),
  generateReport: (title: string) =>
    request<{ filename: string; size_bytes: number; download_url: string; llm_mode: string }>(
      '/reports/generate',
      { method: 'POST', body: JSON.stringify({ title }) }
    ),
  listReports: () =>
    request<{ filename: string; size_bytes: number; download_url: string }[]>('/reports/list'),
  downloadReportBlob: async (filename: string): Promise<Blob> => {
    const res = await fetch(`${API_BASE}/reports/download/${filename}`, {
      headers: authToken ? { Authorization: `Bearer ${authToken}` } : {},
    })
    if (!res.ok) throw new Error('Téléchargement PDF impossible')
    return await res.blob()
  },
  evalLatest: () => request('/evaluation/latest'),
  evalRun: (run_name: string) =>
    request('/evaluation/run', { method: 'POST', body: JSON.stringify({ run_name }) }),
}
