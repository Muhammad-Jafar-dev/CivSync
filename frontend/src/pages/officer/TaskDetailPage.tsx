import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import StatusTimeline from '../../components/StatusTimeline'
import MapView from '../../components/MapView'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories } from '../../preview/workflow'
import { displayStatus, type ReportReadState, type ReportIncidentStatus } from '../../api/reports'
import { TASK_API_READY, getTask, taskReadError, taskAction, taskActionError, createTaskActionSubmitter, taskTimeline,
  type TaskAction, type TaskActionInput, type TaskDetail, type TaskReport, type OtherDepartment } from '../../api/tasks'
import type { Coordinates, TaskStatus, TimelineEntry } from '../../types/workflow'

function StartTaskForm({ label, currentStaff, disabled, onStart }: {
  label: string; currentStaff: string | null; disabled: boolean; onStart: (input: TaskActionInput) => void
}) {
  const [staff, setStaff] = useState(currentStaff ?? '')
  const [note, setNote] = useState('')
  return <form className="mt-5 space-y-3" onSubmit={event => {
    event.preventDefault()
    if (!disabled && staff.trim().length <= 100 && note.trim().length <= 1000) onStart({ fieldStaffName: staff.trim(), progressNote: note.trim() })
  }}>
    <label className="block text-sm font-semibold" htmlFor="field-staff">Field staff name (optional)</label>
    <input id="field-staff" value={staff} onChange={event => setStaff(event.target.value)} maxLength={100} disabled={disabled} className="w-full rounded-lg border border-slate-300 p-3" placeholder="Team or staff member" />
    <label className="block text-sm font-semibold" htmlFor="progress-note">Progress note (optional)</label>
    <textarea id="progress-note" value={note} onChange={event => setNote(event.target.value)} maxLength={1000} disabled={disabled} rows={3} className="w-full rounded-lg border border-slate-300 p-3" placeholder="Describe the planned work or progress" />
    <p className="text-xs text-slate-600">The citizen can see the progress note in the status history. Staff name is optional.</p>
    <button disabled={disabled} type="submit" className="w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white disabled:opacity-50">{label}</button>
  </form>
}
function ResolveTaskForm({ disabled, onResolve }: { disabled: boolean; onResolve: (note: string) => void }) {
  const [note, setNote] = useState('')
  return <form className="mt-5 space-y-3" onSubmit={event => {
    event.preventDefault()
    if (!disabled && note.trim() && note.trim().length <= 1000) onResolve(note.trim())
  }}>
    <label className="block text-sm font-semibold" htmlFor="resolution-note">Work note (required)</label>
    <textarea id="resolution-note" name="workNote" value={note} onChange={event => setNote(event.target.value)} disabled={disabled}
      required maxLength={1000} rows={4} className="w-full rounded-lg border border-slate-300 p-3"
      placeholder="Describe what was done to resolve the issue." />
    <p className="text-xs text-slate-600">The citizen will see this note before confirming or reopening the report.</p>
    <button type="submit" disabled={disabled || !note.trim()} className="w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">Mark resolved</button>
  </form>
}
type DetailView = {
  id: number; department: string; category: string; status: TaskStatus; incidentStatus: ReportIncidentStatus;
  staff: string | null; workNote: string | null; pin: Coordinates | null; created: string;
  reports: TaskReport[]; otherDepartments: OtherDepartment[]; history: TimelineEntry[]
}
function TaskContent({ detail, preview = false, disabled = false, onAction, feedback, extraLink }: {
  detail: DetailView; preview?: boolean; disabled?: boolean; onAction: (action: TaskAction, input?: TaskActionInput) => void;
  feedback?: ReactNode; extraLink?: ReactNode
}) {
  const action = detail.incidentStatus === 'Closed' || detail.incidentStatus === 'Merged' ? null : taskAction(detail.status)
  const formKey = detail.id + ':' + detail.status + ':' + detail.history.length
  return <div className="grid gap-5 lg:grid-cols-2">
    <section className="rounded-xl border border-slate-200 bg-white p-6">
      <p className="text-sm text-slate-500 break-words">{detail.department}</p><h2 className="text-xl font-bold">Task {detail.id}{preview ? ' (preview)' : ''}</h2>
      <p className="mt-4 font-medium">{detail.category}</p>
      <time dateTime={detail.created} className="block text-sm text-slate-600">{new Date(detail.created).toLocaleString()}</time>
      {detail.staff && <p className="mt-2 text-sm break-words">Field staff: <strong>{detail.staff}</strong></p>}
      <div role="status" className="mt-4 rounded-lg bg-slate-50 p-4 text-sm"><p>Task status: <strong>{displayStatus(detail.status)}</strong></p><p className="mt-1">Incident: <strong>{displayStatus(detail.incidentStatus)}</strong></p></div>
      {feedback}
      {action === 'accept' && <button disabled={disabled} onClick={() => onAction('accept')} className="mt-5 w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white disabled:opacity-50">Accept task</button>}
      {action === 'start' && <StartTaskForm key={formKey} label={detail.status === 'Reopened' ? 'Resume work' : 'Start work'} currentStaff={detail.staff} disabled={disabled} onStart={input => onAction('start', input)} />}
      {action === 'resolve' && <ResolveTaskForm key={formKey} disabled={disabled} onResolve={note => onAction('resolve', { workNote: note })} />}
      {detail.workNote && <section aria-label="Previous resolution work note" className="mt-4 rounded-lg bg-slate-50 p-4 text-sm">
        <h3 className="font-semibold">Latest work note</h3><p className="mt-1 whitespace-pre-wrap break-words">{detail.workNote}</p>
      </section>}
      {detail.incidentStatus === 'Closed' ? <p role="status">Citizen confirmed. Incident closed.</p> : detail.status === 'Resolved' &&
        <p role="status" className="mt-4 text-sm text-teal-900">{detail.incidentStatus === 'Resolved' ? 'Task resolved. The citizen can confirm or report that the issue remains unresolved.' : 'Task resolved. Other department tasks must finish before citizen confirmation.'}</p>}
      <section className="mt-5 space-y-3" aria-label="Linked reports"><h3 className="font-semibold">Linked reports ({detail.reports.length})</h3>
        {detail.reports.length ? detail.reports.map(report => <article key={report.reference_number} className="rounded-lg border p-3">
          <strong className="break-words">{report.reference_number}</strong>
          <time dateTime={report.submitted_at} className="block text-xs text-slate-600">{new Date(report.submitted_at).toLocaleString()}</time>
          <p className="mt-2 whitespace-pre-wrap break-words text-sm">{report.description}</p>
        </article>) : <p className="text-sm text-slate-600">No linked reports returned.</p>}
      </section>
      {detail.otherDepartments.length > 0 && <section className="mt-5" aria-label="Other departments"><h3 className="font-semibold">Other departments</h3>
        {detail.otherDepartments.map((department, i) => <p key={department.department + i} className="mt-2 break-words text-sm">{department.department}: {displayStatus(department.status)}</p>)}
      </section>}
      <div className="mt-5 flex flex-wrap gap-4 text-sm font-semibold text-teal-800">
        <Link to={preview ? '/preview/officer' : '/officer/tasks'} className="underline">Back to tasks</Link>{extraLink}
      </div>
      <h3 className="mb-3 mt-6 font-bold">Issue location</h3>
      <p className="mb-2 text-sm">{detail.pin ? detail.pin.lat.toFixed(6) + ', ' + detail.pin.lng.toFixed(6) : 'No location selected'}</p>
      <MapView pin={detail.pin} height="260px" />
    </section>
    <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="mb-5 text-lg font-bold">Status timeline</h2>
      {detail.history.length ? <StatusTimeline history={detail.history} /> : <p className="text-sm text-slate-600">No status history yet.</p>}
    </section>
  </div>
}
function PreviewTaskDetail() {
  const preview = useWorkflowPreview()
  const report = preview?.report
  if (!preview || !report?.taskStatus || report.taskId === null) return <p className="rounded-xl border border-slate-200 bg-white p-6">No simulated task selected.</p>
  const created = report.history[0].time
  return <TaskContent preview detail={{ id: report.taskId, department: 'Example department (simulated)',
    category: categories.find(([code]) => code === report.draft.category)?.[1] ?? report.draft.category,
    status: report.taskStatus, incidentStatus: report.incidentStatus, staff: report.fieldStaffName, workNote: report.workNote,
    pin: report.draft.pin, created, reports: [{ reference_number: report.reference, description: report.draft.description, submitted_at: created }],
    otherDepartments: [], history: report.history }} onAction={(action, input) => {
      if (action === 'start') preview.advance('', { fieldStaffName: input?.fieldStaffName, progressNote: input?.progressNote })
      else preview.advance(input?.workNote)
    }} extraLink={<Link to={'/preview/reports/detail?ref=' + encodeURIComponent(report.reference)} className="underline">View citizen status</Link>} />
}
function LiveTaskRequest({ id, refresh }: { id: number; refresh: () => void }) {
  const [state, setState] = useState<ReportReadState<TaskDetail>>({ status: 'loading' })
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [blocked, setBlocked] = useState(false)
  const inFlight = useRef(false)
  const submitter = useRef(createTaskActionSubmitter())
  useEffect(() => {
    const controller = new AbortController()
    getTask(id, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ status: 'ready', data })
    }).catch(error => { if (!controller.signal.aborted) setState({ status: 'error', message: taskReadError(error) }) })
    return () => controller.abort()
  }, [id])
  async function act(action: TaskAction, input?: TaskActionInput) {
    if (state.status !== 'ready' || blocked || inFlight.current) return
    inFlight.current = true; setBusy(true); setMessage('')
    try {
      const data = await submitter.current(id, state.data.status, action, input)
      setState({ status: 'ready', data }); setMessage('Task status updated.')
    } catch (error) {
      const result = taskActionError(error)
      if (result.inaccessible) setState({ status: 'error', message: result.message })
      else { setMessage(result.message); setBlocked(result.refreshRequired) }
    } finally { inFlight.current = false; setBusy(false) }
  }
  if (state.status === 'loading') return <p role="status" className="rounded-xl border bg-white p-6">Loading task...</p>
  if (state.status === 'error') return <div className="rounded-xl border bg-white p-6"><p role="alert" className="text-red-800">{state.message}</p>
    <button onClick={refresh} className="mt-3 rounded border px-3 py-2 font-semibold text-teal-800">Try again</button>
    <Link to="/officer/tasks" className="ml-3 text-teal-800 underline">Back to tasks</Link></div>
  const task = state.data
  return <TaskContent detail={{ id: task.id, department: task.department, category: task.category, status: task.status,
    incidentStatus: task.incident.status, staff: task.field_staff_name, workNote: task.work_note,
    created: task.created_at, pin: { lat: task.latitude, lng: task.longitude }, reports: task.reports,
    otherDepartments: task.other_departments, history: taskTimeline(task.history) }} disabled={busy || blocked} onAction={act}
    feedback={<div className="mt-3 space-y-2">
      {busy && <p role="status" className="text-sm">Updating task...</p>}
      {message && <p role={blocked ? 'alert' : 'status'} className={blocked ? 'text-sm text-red-800' : 'text-sm text-teal-900'}>{message}</p>}
      <button disabled={busy} onClick={refresh} className="rounded border px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50">Refresh task</button>
    </div>} />
}
function LiveTaskDetail() {
  const { id } = useParams()
  const [attempt, setAttempt] = useState(0)
  const numberId = Number(id)
  if (!id || !/^[1-9]\d*$/.test(id) || !Number.isSafeInteger(numberId)) return <div className="rounded-xl border bg-white p-6"><p role="alert">Invalid task identifier.</p><Link to="/officer/tasks" className="text-teal-800 underline">Back to tasks</Link></div>
  return <LiveTaskRequest key={numberId + ':' + attempt} id={numberId} refresh={() => setAttempt(x => x + 1)} />
}
export default function TaskDetailPage() {
  const preview = useWorkflowPreview()
  return <WorkflowLayout title="Task details" description="Follow the valid workflow from assignment to resolution.">
    {preview ? <PreviewTaskDetail /> : TASK_API_READY ? <LiveTaskDetail /> : <p className="rounded-xl border border-slate-200 bg-white p-6">The task detail API is not connected yet.</p>}
  </WorkflowLayout>
}
