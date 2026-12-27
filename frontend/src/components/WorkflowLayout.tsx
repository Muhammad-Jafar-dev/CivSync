import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import PortalLayout from './PortalLayout'
import { useWorkflowPreview } from '../preview/WorkflowPreviewContext'

export default function WorkflowLayout({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  const preview = useWorkflowPreview()
  if (!preview) return <PortalLayout title={title} description={description}>{children}</PortalLayout>
  return (
    <main className="min-h-screen break-words bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <Link to="/" className="text-2xl font-bold text-teal-800">CivSync</Link>
          <nav className="flex flex-wrap items-center gap-4 text-sm font-medium text-teal-800">
            <Link to="/preview/report">Report an issue</Link><Link to="/preview/reports">My reports</Link><Link to="/preview/officer">Officer preview</Link>
            <button onClick={preview.reset} className="rounded border px-2 py-1">Reset preview</button>
          </nav>
        </div>
      </header>
      <section className="mx-auto max-w-6xl px-6 py-8">
        <p role="status" className="mb-6 rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900"><strong>Development UI preview.</strong> All records and transitions here are simulated in memory. No authentication, real routing, user records or database writes occur. Refreshing clears the preview.</p>
        <h1 className="text-3xl font-bold">{title}</h1><p className="mt-2 text-slate-600">{description}</p>
        <div className="mt-6">{children}</div>
      </section>
    </main>
  )
}
