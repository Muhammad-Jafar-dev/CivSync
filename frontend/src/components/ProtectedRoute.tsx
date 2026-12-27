import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { roleHome } from '../auth/roleHome'
import type { Role } from '../types'

export default function ProtectedRoute({ role }: { role: Role }) {
  const auth = useAuth()
  if (auth.status === 'loading') return <main className="p-8" role="status">Checking your session...</main>
  if (auth.status === 'unavailable') return (
    <main className="mx-auto max-w-lg p-8">
      <h1 className="text-xl font-bold">Unable to verify your session</h1>
      <p className="mt-3 text-slate-600">The authentication server is unavailable.</p>
      <button className="mt-4 rounded bg-teal-800 px-4 py-2 text-white" onClick={auth.retry}>Retry</button>
      <button className="ml-3 text-teal-800 underline" onClick={auth.signOut}>Sign out</button>
    </main>
  )
  if (auth.status !== 'authenticated') return <Navigate to="/login" replace />
  if (auth.user.role !== role) return <Navigate to={roleHome[auth.user.role]} replace />
  return <Outlet />
}
