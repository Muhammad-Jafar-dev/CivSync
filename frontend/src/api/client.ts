import axios from 'axios'
import type { InternalAxiosRequestConfig } from 'axios'

// All requests go through this client. The server, not the UI, authorizes every action.
export const api = axios.create({
  baseURL: import.meta.env?.VITE_API_URL ?? 'http://localhost:8000/api',
})

const TOKEN_KEY = 'civsync_access_token'
const REFRESH_KEY = 'civsync_refresh_token'
// Discard the legacy browser-wide access token on upgrade.
if (typeof window !== 'undefined') window.localStorage.removeItem(TOKEN_KEY)
let sessionVersion = 0
export const sessionEndedEvent = 'civsync-session-ended'
export function getSessionVersion() { return sessionVersion }
let refreshing: Promise<string> | null = null

export function setAccessToken(token: string | null) {
  if (token) sessionStorage.setItem(TOKEN_KEY, token)
  else sessionStorage.removeItem(TOKEN_KEY)
}

export function getAccessToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function setSession(access: string, refresh: string) {
  sessionVersion++
  refreshing = null
  setAccessToken(access)
  // Refresh tokens survive page reloads but are scoped to this browser tab.
  sessionStorage.setItem(REFRESH_KEY, refresh)
}

export function clearSession() {
  sessionVersion++
  refreshing = null
  setAccessToken(null)
  sessionStorage.removeItem(REFRESH_KEY)
  window.dispatchEvent(new Event(sessionEndedEvent))
}

export function hasSession() {
  return Boolean(getAccessToken() || sessionStorage.getItem(REFRESH_KEY))
}

function isPublicAuth(url?: string) {
  return ['/auth/login/', '/auth/register/', '/auth/refresh/', '/auth/password-reset/', '/auth/password-reset/confirm/'].includes(url ?? '')
}

api.interceptors.request.use((config) => {
  const request: RetryConfig = config
  if (request._version !== undefined && request._version !== sessionVersion) throw new Error('Session changed')
  request._version = sessionVersion
  const token = getAccessToken()
  if (token && !isPublicAuth(config.url)) config.headers.Authorization = 'Bearer ' + token
  return config
}, (error) => { throw error }, { synchronous: true })

async function refreshAccess(): Promise<string> {
  if (refreshing) return refreshing
  const token = sessionStorage.getItem(REFRESH_KEY)
  if (!token) { clearSession(); throw new Error('No refresh token') }
  const version = sessionVersion
  const pending = api.post<{ access: string; refresh?: string }>('/auth/refresh/', { refresh: token }, { timeout: 10000 })
    .then(({ data }) => {
      if (version !== sessionVersion) throw new Error('Session changed')
      if (typeof data?.access !== 'string' || !data.access.trim()) throw new Error('Invalid refresh response')
      setAccessToken(data.access)
      if (typeof data.refresh === 'string' && data.refresh) sessionStorage.setItem(REFRESH_KEY, data.refresh)
      return data.access
    })
    .catch((error: unknown) => {
      if (version === sessionVersion && (!axios.isAxiosError(error) || [400, 401, 403].includes(error.response?.status ?? 0))) clearSession()
      throw error
    })
    .finally(() => { if (refreshing === pending) refreshing = null })
  refreshing = pending
  return pending
}

type RetryConfig = InternalAxiosRequestConfig & { _version?: number; _authRetried?: boolean }

api.interceptors.response.use((response) => response, async (error: unknown) => {
  if (!axios.isAxiosError(error)) throw error
  const config = error.config as RetryConfig | undefined
  if (error.response?.status !== 401 || !config || config._version !== sessionVersion || isPublicAuth(config.url)) throw error
  if (config._authRetried) {
    clearSession()
    throw error
  }
  // Retry at most once, sharing one refresh request across concurrent API calls.
  config._authRetried = true
  const current = getAccessToken()
  const sent = config.headers.Authorization
  const access = current && sent && sent !== 'Bearer ' + current ? current : await refreshAccess()
  config.headers.Authorization = 'Bearer ' + access
  return api(config)
})
