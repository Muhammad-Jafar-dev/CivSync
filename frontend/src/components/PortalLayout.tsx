import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { roleHome } from '../auth/roleHome'
import { useAuth } from '../auth/AuthContext'

type Props = { title: string; description: string; children: ReactNode }

export default function PortalLayout({ title, description, children }: Props) {
  const auth = useAuth()
  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <Link to="/" className="text-2xl font-bold text-teal-800">CivSync</Link>
          <div className="flex min-w-0 flex-wrap items-center gap-4 text-sm">
            {auth.user && <Link className="font-semibold text-teal-800 underline" to={roleHome[auth.user.role]}>My portal</Link>}
            <span className="break-all">{auth.user?.name}</span>
            <button onClick={auth.signOut} className="rounded-lg border border-slate-300 px-3 py-2 font-medium">Sign out</button>
          </div>
        </div>
      </header>
      <section className="mx-auto max-w-6xl px-6 py-8">
        <h1 className="text-3xl font-bold">{title}</h1>
        <p className="mt-2 text-slate-600">{description}</p>
        <div className="mt-6">{children}</div>
      </section>
    </main>
  )
}
