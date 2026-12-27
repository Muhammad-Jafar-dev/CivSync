import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { currentUser, login } from '../api/auth'
import { clearSession, getSessionVersion, hasSession, sessionEndedEvent, setSession } from '../api/client'
import type { CurrentUser } from '../types'

type State =
  | { status: 'loading' | 'anonymous' | 'unavailable'; user: null }
  | { status: 'authenticated'; user: CurrentUser }

type Auth = State & {
  signIn: (email: string, password: string) => Promise<CurrentUser>
  signOut: () => void
  retry: () => void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>({ status: 'loading', user: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const end = () => setState({ status: 'anonymous', user: null })
    window.addEventListener(sessionEndedEvent, end)
    return () => window.removeEventListener(sessionEndedEvent, end)
  }, [])

  useEffect(() => {
    let active = true
    if (!hasSession()) {
      setState({ status: 'anonymous', user: null })
      return
    }
    setState({ status: 'loading', user: null })
    const version = getSessionVersion()
    currentUser()
      .then((user) => { if (active && version === getSessionVersion()) setState({ status: 'authenticated', user }) })
      .catch(() => {
        if (active && version === getSessionVersion()) setState({ status: hasSession() ? 'unavailable' : 'anonymous', user: null })
      })
    return () => { active = false }
  }, [attempt])

  async function signIn(email: string, password: string) {
    const initial = getSessionVersion()
    const tokens = await login({ email, password })
    if (initial !== getSessionVersion()) throw new Error('Session changed')
    setSession(tokens.access, tokens.refresh)
    const version = getSessionVersion()
    try {
      const user = await currentUser()
      if (version !== getSessionVersion()) throw new Error('Session changed')
      setState({ status: 'authenticated', user })
      return user
    } catch (error) {
      if (version !== getSessionVersion()) throw error
      clearSession()
      setState({ status: 'anonymous', user: null })
      throw error
    }
  }

  function signOut() {
    clearSession()
    setState({ status: 'anonymous', user: null })
  }

  return (
    <AuthContext.Provider value={{ ...state, signIn, signOut, retry: () => setAttempt((value) => value + 1) }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth requires AuthProvider')
  return auth
}
