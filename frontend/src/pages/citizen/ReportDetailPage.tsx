import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import StatusTimeline from '../../components/StatusTimeline'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, canConfirmPreview, citizenStatus } from '../../preview/workflow'

export default function ReportDetailPage() {
  const preview = useWorkflowPreview()
  const report = preview?.report
  return <WorkflowLayout title="Report details" description="Track the incident and its status history.">
    {report ? <div className="grid gap-5 lg:grid-cols-2">
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <p className="text-sm text-slate-500">Reference</p><h2 className="text-xl font-bold">{report.reference}</h2>
        <p className="mt-4 font-medium">{categories.find(([code]) => code === report.draft.category)?.[1]}</p>
        <p className="mt-2 break-words text-slate-600">{report.draft.description}</p>
        <p role="status" className="mt-4 text-sm">Status: <strong>{citizenStatus(report)}</strong></p>
        <p className="text-sm">Location: {report.draft.pin?.lat.toFixed(6)}, {report.draft.pin?.lng.toFixed(6)}</p>
        {report.reportStatus === 'PendingAdminReview' ? (
          <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">
            Your report {report.reference} has been received. It is waiting for administrator review because no department could be assigned automatically.
          </p>
        ) : <>
          <p className="mt-1 text-sm">Report: <strong>{report.reportStatus}</strong></p>
          {report.taskStatus && <Link className="text-sm text-teal-800 underline" to={"/preview/officer/detail?ref=" + report.reference}>Open simulated task</Link>}
        </>}
        {report.workNote && <section aria-label="Officer work note" className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4">
          <h3 className="font-semibold">Latest officer work note</h3>
          <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-700">{report.workNote}</p>
        </section>}
        {canConfirmPreview(report) && <div className="mt-5 space-y-3">
          <p className="font-semibold">Has the issue been resolved?</p>
          <button onClick={() => preview.confirm(true)} className="mr-2 rounded bg-teal-800 px-4 py-2 text-white">Confirm resolved</button>
          <button onClick={() => preview.confirm(false)} className="mt-2 rounded border border-slate-400 px-4 py-2">Still unresolved</button>
        </div>}
        <Link to="/preview/reports" className="mt-5 inline-block text-sm font-semibold text-teal-800 underline">Back to reports</Link>
      </section>
      <section className="rounded-xl border border-slate-200 bg-white p-6"><h2 className="mb-5 text-lg font-bold">Status timeline</h2><StatusTimeline history={report.history} /></section>
    </div> : <p className="rounded-xl border border-slate-200 bg-white p-6">{preview ? 'No simulated report selected.' : 'The report detail API is not connected yet.'}</p>}
  </WorkflowLayout>
}
