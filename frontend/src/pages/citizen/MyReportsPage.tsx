import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories } from '../../preview/workflow'
import {
  REPORT_PAGE_SIZE, REPORT_TRACKING_API_READY, getMyReports, reportDisplayStatus, reportReadError,
  type ReportReadState,
} from '../../api/reports'

type ReportCard = { reference: string; category: string; date: string; status: string; href: string }
type ListData = { cards: ReportCard[]; count: number; next: boolean; previous: boolean }

function ReportListContent({ state, page, onPage, retry, preview = false }: {
  state: ReportReadState<ListData>; page: number; onPage: (page: number) => void; retry: () => void; preview?: boolean
}) {
  if (state.status === 'loading') return <p role="status" className="rounded-xl border border-slate-200 bg-white p-6">Loading reports...</p>
  if (state.status === 'error') return <div className="rounded-xl border border-slate-200 bg-white p-6">
    <p role="alert" className="text-red-800">{state.message}</p>
    <button onClick={retry} className="mt-3 rounded border px-3 py-2 font-semibold text-teal-800">Try again</button>
    {page > 1 && <button onClick={() => onPage(page - 1)} className="ml-3 rounded border px-3 py-2">Previous page</button>}
  </div>
  const { cards, count, next, previous } = state.data
  return <>
    <p className="mb-4 text-sm text-slate-600" role="status">{count} {count === 1 ? 'report' : 'reports'} · Page {page}</p>
    {cards.length ? cards.map(report => <Link key={report.href} to={report.href} className="mb-4 block break-words rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700">
      <div className="flex flex-wrap justify-between gap-2"><strong>{report.reference}</strong><span className="rounded bg-teal-50 px-3 py-1 text-sm text-teal-900">{report.status}</span></div>
      <p className="mt-2 font-medium">{report.category}</p>
      <time dateTime={report.date} className="mt-1 block text-sm text-slate-600">{new Date(report.date).toLocaleString()}</time>
      <p className="mt-4 text-sm font-semibold text-teal-800">View report details</p>
    </Link>) : <div className="rounded-xl border border-slate-200 bg-white p-6">
      {count === 0 ? <>No {preview ? 'simulated ' : ''}reports yet. <Link className="font-semibold text-teal-800 underline" to={preview ? '/preview/report' : '/citizen/report'}>Report an issue</Link>.</> : 'No reports on this page.'}
    </div>}
    {(previous || next || page > 1) && <nav aria-label="Report pages" className="mt-4 flex flex-wrap gap-3">
      <button disabled={!previous && page === 1} onClick={() => onPage(page - 1)} className="rounded border bg-white px-4 py-2 disabled:opacity-50" aria-label="Previous page">Previous</button>
      <button disabled={!next} onClick={() => onPage(page + 1)} className="rounded border bg-white px-4 py-2 disabled:opacity-50" aria-label="Next page">Next</button>
    </nav>}
  </>
}

function PreviewReportList() {
  const preview = useWorkflowPreview()
  const [requestedPage, setPage] = useState(1)
  const reports = preview?.reports ?? []
  const page = Math.min(requestedPage, Math.max(1, Math.ceil(reports.length / REPORT_PAGE_SIZE)))
  const cards = reports.slice((page - 1) * REPORT_PAGE_SIZE, page * REPORT_PAGE_SIZE).map(report => ({
    reference: report.reference,
    category: categories.find(([code]) => code === report.draft.category)?.[1] ?? report.draft.category,
    date: report.history[0].time,
    status: reportDisplayStatus(report.reportStatus, report.incidentStatus),
    href: '/preview/reports/detail?ref=' + encodeURIComponent(report.reference),
  }))
  return <ReportListContent state={{ status: 'ready', data: { cards, count: reports.length, previous: page > 1, next: page * REPORT_PAGE_SIZE < reports.length } }}
    page={page} onPage={setPage} retry={() => {}} preview />
}

function LiveReportListRequest({ page, onPage, retry }: { page: number; onPage: (page: number) => void; retry: () => void }) {
  const [state, setState] = useState<ReportReadState<ListData>>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getMyReports(page, controller.signal).then(result => {
      if (controller.signal.aborted) return
      setState({ status: 'ready', data: {
        count: result.count, next: result.next !== null, previous: result.previous !== null,
        cards: result.results.map(report => ({
          reference: report.reference_number, category: report.category, date: report.submitted_at,
          status: reportDisplayStatus(report.status, report.incident_status), href: '/citizen/reports/' + report.id,
        })),
      } })
    }).catch(error => {
      if (!controller.signal.aborted) setState({ status: 'error', message: reportReadError(error) })
    })
    return () => controller.abort()
  }, [page])
  return <ReportListContent state={state} page={page} onPage={onPage} retry={retry} />
}
function LiveReportList() {
  const [page, setPage] = useState(1)
  const [attempt, setAttempt] = useState(0)
  return <LiveReportListRequest key={page + ':' + attempt} page={page} onPage={setPage} retry={() => setAttempt(value => value + 1)} />
}

export default function MyReportsPage() {
  const preview = useWorkflowPreview()
  return <WorkflowLayout title="My reports" description="View your submitted reports and their current status.">
    {preview ? <PreviewReportList /> : REPORT_TRACKING_API_READY ? <LiveReportList /> :
      <p className="rounded-xl border border-slate-200 bg-white p-6">The report list API is not connected yet. No live records are displayed.</p>}
  </WorkflowLayout>
}
