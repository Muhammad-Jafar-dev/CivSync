import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import StatusTimeline from '../../components/StatusTimeline'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, canConfirmPreview } from '../../preview/workflow'
import {
  REPORT_TRACKING_API_READY, displayStatus, getReport, reportDisplayStatus, reportReadError, reportTimeline, createResolutionSubmitter, resolutionError,
  type ReportReadState, type ReportTaskSummary,
} from '../../api/reports'
import type { TimelineEntry } from '../../types/workflow'

type DetailView = {
  reference: string; category: string; description: string; date: string; status: string; reportStatus: string;
  location: string; pending: boolean; tasks: ReportTaskSummary[]; history: TimelineEntry[];
}

function ReportDetailContent({ detail, backHref, actions, taskLink }: {
  detail: DetailView; backHref: string; actions?: ReactNode; taskLink?: ReactNode
}) {
  return <div className="grid gap-5 lg:grid-cols-2">
    <section className="rounded-xl border border-slate-200 bg-white p-6">
      <p className="text-sm text-slate-500">Reference</p><h2 className="break-words text-xl font-bold">{detail.reference}</h2>
      <p className="mt-4 font-medium">{detail.category}</p>
      <time dateTime={detail.date} className="mt-1 block text-sm text-slate-600">{new Date(detail.date).toLocaleString()}</time>
      <p className="mt-2 whitespace-pre-wrap break-words text-slate-600">{detail.description}</p>
      <p role="status" className="mt-4 text-sm">Status: <strong>{detail.status}</strong></p>
      <p className="text-sm">Location: {detail.location}</p>
      {detail.pending ? <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">
        Your report {detail.reference} has been received. It is waiting for administrator review because no department could be assigned automatically.
      </p> : <>
        <p className="mt-1 text-sm">Report: <strong>{detail.reportStatus}</strong></p>
        {detail.tasks.length > 0 && <section aria-label="Department tasks" className="mt-5 space-y-3">
          <h3 className="font-semibold">Assigned departments</h3>
          {detail.tasks.map((task, index) => <div key={task.department + ':' + index} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-wrap justify-between gap-2"><p className="font-medium break-words">{task.department}</p><span className="text-sm text-teal-900">{displayStatus(task.status)}</span></div>
            {task.work_note && <section aria-label="Officer work note" className="mt-3 text-sm">
              <h4 className="font-semibold">Latest officer work note</h4>
              <p className="mt-2 whitespace-pre-wrap break-words text-slate-700">{task.work_note}</p>
            </section>}
          </div>)}
        </section>}
        {taskLink}
      </>}
      {!detail.pending && actions}
      <Link to={backHref} className="mt-5 inline-block text-sm font-semibold text-teal-800 underline">Back to reports</Link>
    </section>
    <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="mb-5 text-lg font-bold">Status timeline</h2>
      {detail.history.length ? <StatusTimeline history={detail.history} /> : <p className="text-sm text-slate-600">No status history yet.</p>}
    </section>
  </div>
}
function PreviewReportDetail() {
  const preview = useWorkflowPreview()
  const report = preview?.report
  if (!preview || !report) return <div className="rounded-xl border border-slate-200 bg-white p-6">No simulated report selected. <Link className="underline text-teal-800" to="/preview/reports">Back to reports</Link></div>
  return <ReportDetailContent backHref="/preview/reports" detail={{
    reference: report.reference, category: categories.find(([code]) => code === report.draft.category)?.[1] ?? report.draft.category,
    description: report.draft.description, date: report.history[0].time, status: reportDisplayStatus(report.reportStatus, report.incidentStatus),
    reportStatus: displayStatus(report.reportStatus), pending: report.reportStatus === 'PendingAdminReview',
    location: report.draft.pin ? report.draft.pin.lat.toFixed(6) + ', ' + report.draft.pin.lng.toFixed(6) : 'No location selected',
    tasks: report.taskStatus ? [{ department: 'Example department (simulated)', status: report.taskStatus, work_note: report.workNote }] : [],
    history: report.history,
  }} taskLink={report.taskStatus && <Link className="mt-2 inline-block text-sm text-teal-800 underline" to={'/preview/officer/detail?ref=' + encodeURIComponent(report.reference)}>Open simulated task</Link>}
    actions={canConfirmPreview(report) && <div className="mt-5 space-y-3">
      <p className="font-semibold">Has the issue been resolved?</p>
      <button onClick={() => preview.confirm(true)} className="mr-2 rounded bg-teal-800 px-4 py-2 text-white">Confirm resolved</button>
      <button onClick={() => preview.confirm(false)} className="mt-2 rounded border border-slate-400 px-4 py-2">Still unresolved</button>
    </div>} />
}
function LiveReportDetailRequest({ id, retry }: { id: number; retry: () => void }) {
  const [state, setState] = useState<ReportReadState<Awaited<ReturnType<typeof getReport>>>>({ status: 'loading' })
  const [busy, setBusy] = useState(false)
  const [blocked, setBlocked] = useState(false)
  const [message, setMessage] = useState('')
  const inFlight = useRef(false)
  const controllerRef = useRef<AbortController | null>(null)
  const submitter = useRef(createResolutionSubmitter())
  useEffect(() => {
    const controller = new AbortController()
    controllerRef.current = controller
    getReport(id, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ status: 'ready', data })
    }).catch(error => {
      if (!controller.signal.aborted) setState({ status: 'error', message: reportReadError(error) })
    })
    return () => controller.abort()
  }, [id])
  async function respond(resolved: boolean) {
    if (state.status !== 'ready' || !state.data.can_respond || blocked || inFlight.current) return
    const signal = controllerRef.current?.signal
    inFlight.current = true; setBusy(true); setMessage('')
    let saved = false
    try {
      await submitter.current(state.data.incident.id, resolved)
      saved = true
      if (signal?.aborted) return
      // The POST returns only two statuses. Read the report again for real notes, tasks and eligibility.
      const data = await getReport(id, signal)
      if (signal?.aborted) return
      setState({ status: 'ready', data })
      setMessage('Your answer has been saved.')
    } catch (error) {
      if (signal?.aborted) return
      const result = resolutionError(error)
      if (result.inaccessible) setState({ status: 'error', message: result.message })
      else {
        setBlocked(true)
        setMessage(saved ? 'Your answer was saved, but we could not refresh the report. Refresh before taking another action.' : result.message)
      }
    } finally {
      inFlight.current = false
      if (!signal?.aborted) setBusy(false)
    }
  }
  if (state.status === 'loading') return <p role="status" className="rounded-xl border bg-white p-6">Loading report...</p>
  if (state.status === 'error') return <div className="rounded-xl border border-slate-200 bg-white p-6">
    <p role="alert" className="text-red-800">{state.message}</p>
    <button onClick={retry} className="mt-3 rounded border px-3 py-2 font-semibold text-teal-800">Try again</button>
    <Link to="/citizen/reports" className="ml-3 text-teal-800 underline">Back to reports</Link>
  </div>
  const report = state.data
  return <ReportDetailContent backHref="/citizen/reports" detail={{
    reference: report.reference_number, category: report.category, description: report.description, date: report.submitted_at,
    status: reportDisplayStatus(report.status, report.incident.status), reportStatus: displayStatus(report.status),
    pending: report.status === 'PendingAdminReview', location: report.latitude.toFixed(6) + ', ' + report.longitude.toFixed(6),
    tasks: report.tasks, history: reportTimeline(report),
  }} actions={<div className="mt-5 space-y-3">
    {report.can_respond && <>
      <p className="font-semibold">Has the issue been resolved?</p>
      <p className="text-sm text-slate-600">Review the officer's work note before answering.</p>
      <button disabled={busy || blocked} onClick={() => void respond(true)} className="mr-2 rounded bg-teal-800 px-4 py-2 text-white disabled:opacity-50">Confirm resolved</button>
      <button disabled={busy || blocked} onClick={() => void respond(false)} className="mt-2 rounded border border-slate-400 px-4 py-2 disabled:opacity-50">Still unresolved</button>
    </>}
    {report.incident.status === 'Closed' && <p className="text-sm text-teal-900">This report is closed.</p>}
    {report.incident.status === 'Reopened' && <p className="text-sm text-slate-700">The issue has been reopened. The assigned department will resume work.</p>}
    {report.incident.status === 'Resolved' && report.is_confirmed && <p className="text-sm text-teal-900">Your confirmation is saved. Waiting for the other linked citizens.</p>}
    {busy && <p role="status" className="text-sm">Saving your answer...</p>}
    {message && <p role={blocked ? 'alert' : 'status'} className={blocked ? 'text-sm text-red-800' : 'text-sm text-teal-900'}>{message}</p>}
    <button disabled={busy} onClick={retry} className="rounded border px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50">Refresh report</button>
  </div>} />
}
function LiveReportDetail() {
  const { id } = useParams()
  const [attempt, setAttempt] = useState(0)
  const numberId = Number(id)
  if (!id || !/^[1-9]\d*$/.test(id) || !Number.isSafeInteger(numberId)) return <div className="rounded-xl border bg-white p-6">
    <p role="alert">Invalid report reference.</p><Link to="/citizen/reports" className="text-teal-800 underline">Back to reports</Link>
  </div>
  return <LiveReportDetailRequest key={numberId + ':' + attempt} id={numberId} retry={() => setAttempt(value => value + 1)} />
}

export default function ReportDetailPage() {
  const preview = useWorkflowPreview()
  return <WorkflowLayout title="Report details" description="Track the incident and its status history.">
    {preview ? <PreviewReportDetail /> : REPORT_TRACKING_API_READY ? <LiveReportDetail /> :
      <p className="rounded-xl border border-slate-200 bg-white p-6">The report detail API is not connected yet.</p>}
  </WorkflowLayout>
}
