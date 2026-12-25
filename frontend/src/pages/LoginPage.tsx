import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { authError } from '../api/auth'
import { useAuth } from '../auth/AuthContext'
import { roleHome } from '../auth/roleHome'
import AuthLayout from '../components/AuthLayout'

const fieldClass = 'mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-200'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const auth = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    setBusy(true)
    try {
      const user = await auth.signIn(email.trim(), password)
      setPassword('')
      navigate(roleHome[user.role], { replace: true })
    } catch (err) {
      setError(authError(err))
    } finally {
      setBusy(false)
    }
  }

  if (auth.status === 'authenticated') return <Navigate to={roleHome[auth.user.role]} replace />

  return (
    <AuthLayout title="Welcome back" description="Sign in to your CivSync account.">
      {location.state?.registered && <p role="status" className="mt-4 rounded-lg bg-teal-50 p-3 text-sm text-teal-900">Account created. You can now sign in.</p>}
      <form aria-busy={busy} onSubmit={handleSubmit} className="mt-6 space-y-4">
        <label className="block text-sm font-medium">Email address
          <input className={fieldClass} type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={254} placeholder="you@example.com" />
        </label>
        <label className="block text-sm font-medium">Password
          <input className={fieldClass} type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required />
        </label>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        <button disabled={busy || auth.status === 'loading'} type="submit" className="w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white hover:bg-teal-900 disabled:opacity-60">{busy ? 'Signing in...' : 'Sign in'}</button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">New to CivSync? <Link to="/register" className="font-semibold text-teal-800 hover:underline">Create an account</Link></p>
    </AuthLayout>
  )
}
