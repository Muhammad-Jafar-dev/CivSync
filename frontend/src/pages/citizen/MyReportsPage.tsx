import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories } from '../../preview/workflow'

export default function MyReportsPage() {
  const preview = useWorkflowPreview()
  const reports = preview?.reports ?? []
  return <WorkflowLayout title="My reports" description="View your submitted reports and their current status.">
    {!preview ? <p className="rounded-xl border border-slate-200 bg-white p-6">The report list API is not connected yet. No live records are displayed.</p> :
      reports.length ? reports.map(report => <Link key={report.reference} to={"/preview/reports/detail?ref=" + report.reference} className="mb-4 block break-words rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700">
        <div className="flex flex-wrap justify-between gap-2"><strong>{report.reference}</strong><span className="rounded bg-teal-50 px-3 py-1 text-sm text-teal-900">{report.incidentStatus ?? report.reportStatus}</span></div>
        <p className="mt-2 font-medium">{categories.find(([code]) => code === report.draft.category)?.[1]}</p>
        <p className="mt-1 text-sm text-slate-600">{report.draft.description}</p>
        <p className="mt-4 text-sm font-semibold text-teal-800">View report details</p>
      </Link>) : <div className="rounded-xl border border-slate-200 bg-white p-6">No simulated reports yet. <Link className="font-semibold text-teal-800 underline" to="/preview/report">Create a preview report</Link>.</div>}
  </WorkflowLayout>
}
