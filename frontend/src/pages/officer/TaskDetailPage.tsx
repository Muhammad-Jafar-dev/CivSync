import { useState } from 'react'
import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import StatusTimeline from '../../components/StatusTimeline'
import MapView from '../../components/MapView'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, nextTaskAction } from '../../preview/workflow'

function ResolveTaskForm({ onResolve }: { onResolve: (note: string) => void }) {
  const [note, setNote] = useState('')
  return <form className="mt-5 space-y-3" onSubmit={event => {
    event.preventDefault()
    if (note.trim()) onResolve(note.trim())
  }}>
    <label className="block text-sm font-semibold" htmlFor="resolution-note">Work note (required)</label>
    <textarea id="resolution-note" name="workNote" value={note} onChange={event => setNote(event.target.value)}
      required rows={4} className="w-full rounded-lg border border-slate-300 p-3"
      placeholder="Describe what was done to resolve the issue." />
    <p className="text-xs text-slate-600">The citizen will see this note before confirming or reopening the report.</p>
    <button type="submit" disabled={!note.trim()} className="w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">Mark resolved</button>
  </form>
}

export default function TaskDetailPage() {
  const preview = useWorkflowPreview()
  const report = preview?.report
  const next = report?.taskStatus ? nextTaskAction(report.taskStatus) : null
  const action = next === 'Accepted' ? 'Accept task' : next === 'InProgress' ? (report?.taskStatus === 'Reopened' ? 'Resume work' : 'Start work') : next === 'Resolved' ? 'Mark resolved' : null
  return <WorkflowLayout title="Task details" description="Follow the valid workflow from assignment to resolution.">
    {preview && report?.taskStatus ? <div className="grid gap-5 lg:grid-cols-2">
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <p className="text-sm text-slate-500">Example department</p><h2 className="text-xl font-bold">Task for {report.reference}</h2>
        <p className="mt-4 font-medium">{categories.find(([code]) => code === report.draft.category)?.[1]}</p>
        <p className="mt-2 break-words text-slate-600">{report.draft.description}</p>
        <div role="status" className="mt-4 rounded-lg bg-slate-50 p-4 text-sm"><p>Task status: <strong>{report.taskStatus}</strong></p><p className="mt-1">Incident: <strong>{report.incidentStatus}</strong></p></div>
        {action && report.reportStatus !== 'Closed' && (next === 'Resolved'
          ? <ResolveTaskForm key={report.reference + ':' + report.history.length} onResolve={preview.advance} />
          : <button onClick={() => preview.advance()} className="mt-5 w-full rounded-lg bg-teal-800 px-4 py-3 font-semibold text-white">{action}</button>)}
        {report.workNote && <section aria-label="Previous resolution work note" className="mt-4 rounded-lg bg-slate-50 p-4 text-sm">
          <h3 className="font-semibold">Latest work note</h3><p className="mt-1 whitespace-pre-wrap break-words">{report.workNote}</p>
        </section>}
        {report.reportStatus === 'Closed' ? <p role="status">Citizen confirmed. Incident closed.</p> : report.taskStatus === 'Resolved' && <p role="status" className="mt-4 text-sm text-teal-900">Task resolved. The citizen can confirm or report that the issue remains unresolved.</p>}
        <div className="mt-5 flex flex-wrap gap-4 text-sm font-semibold text-teal-800">
          <Link to="/preview/officer" className="underline">Back to tasks</Link><Link to={"/preview/reports/detail?ref=" + report.reference} className="underline">View citizen status</Link>
        </div>
        <h3 className="mb-3 mt-6 font-bold">Issue location</h3>
        <p className="mb-2 text-sm">{report.draft.pin?.lat.toFixed(6)}, {report.draft.pin?.lng.toFixed(6)}</p>
        <MapView pin={report.draft.pin} height="260px" />
      </section>
      <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="mb-5 text-lg font-bold">Status timeline</h2><StatusTimeline history={report.history} /></section>
    </div> : <p className="rounded-xl border border-slate-200 bg-white p-6">{preview ? 'No simulated task selected.' : 'The task detail API is not connected yet.'}</p>}
  </WorkflowLayout>
}
