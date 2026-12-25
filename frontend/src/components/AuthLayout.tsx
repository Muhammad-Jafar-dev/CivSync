import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

type Props = { title: string; description: string; children: ReactNode }

export default function AuthLayout({ title, description, children }: Props) {
  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="text-2xl font-bold tracking-tight text-teal-800">CivSync</Link>
          <Link to="/" className="text-sm font-medium text-slate-600 hover:text-teal-800">Back to home</Link>
        </div>
      </header>
      <div className="mx-auto grid max-w-5xl items-center gap-8 px-6 py-10 md:grid-cols-2 md:py-16">
        <section className="rounded-3xl bg-teal-950 p-8 text-white md:p-12">
          <p className="text-sm font-semibold uppercase tracking-widest text-teal-200">Civic services, connected</p>
          <h2 className="mt-5 text-3xl font-bold leading-tight md:text-4xl">A better community starts with a report.</h2>
          <p className="mt-4 leading-relaxed text-teal-100">Report local civic issues, follow their progress, and help the responsible department resolve them.</p>
          <ul className="mt-8 space-y-3 text-sm text-teal-100">
            <li>01 &nbsp; Report an issue with its location</li>
            <li>02 &nbsp; Follow the status of your report</li>
            <li>03 &nbsp; Confirm when the issue is resolved</li>
          </ul>
        </section>
        <section className="rounded-3xl border border-slate-200 bg-white p-7 shadow-sm md:p-9">
          <h1 className="text-2xl font-bold">{title}</h1>
          <p className="mt-2 text-sm text-slate-600">{description}</p>
          {children}
        </section>
      </div>
    </main>
  )
}
