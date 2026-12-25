import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authError, register } from '../api/auth'
import AuthLayout from '../components/AuthLayout'
import { validateRegistration } from '../auth/sessionValidation'

const fieldClass = 'mt-1 w-full rounded-lg border border-slate-300 px-3 py-2.5 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-200'

export default function RegisterPage() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    const validation = validateRegistration(name, password, confirm)
    if (validation) { setError(validation); return }
    setBusy(true)
    try {
      // Confirmation is local only. The server assigns the Citizen role.
      await register({ name: name.trim(), email: email.trim(), password })
      navigate('/login', { replace: true, state: { registered: true } })
    } catch (err) {
      setError(authError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout title="Create an account" description="Register as a citizen to report and track community issues.">
      <form aria-busy={busy} onSubmit={handleSubmit} className="mt-6 space-y-4">
        <label className="block text-sm font-medium">Full name
          <input className={fieldClass} autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} required maxLength={100} placeholder="Your name" />
        </label>
        <label className="block text-sm font-medium">Email address
          <input className={fieldClass} type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required maxLength={254} placeholder="you@example.com" />
        </label>
        <label className="block text-sm font-medium">Password
          <input className={fieldClass} type="password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} aria-describedby="password-hint" />
          <span id="password-hint" className="mt-1 block text-xs text-slate-500">At least 8 characters.</span>
        </label>
        <label className="block text-sm font-medium">Confirm password
          <input className={fieldClass} type="password" autoComplete="new-password" value={confirm} onChange={(event) => setConfirm(event.target.value)} required />
        </label>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        <button disabled={busy} type="submit" className="w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white hover:bg-teal-900 disabled:opacity-60">{busy ? 'Creating account...' : 'Create account'}</button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">Already registered? <Link to="/login" className="font-semibold text-teal-800 hover:underline">Sign in</Link></p>
    </AuthLayout>
  )
}
