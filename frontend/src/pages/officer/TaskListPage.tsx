import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories } from '../../preview/workflow'

export default function TaskListPage() {
  const preview = useWorkflowPreview()
  const reports = preview?.reports.filter(item => item.taskStatus) ?? []
  return <WorkflowLayout title="Assigned tasks" description="Department officers see tasks assigned to their own department.">
    {!preview ? <p className="rounded-xl border border-slate-200 bg-white p-6">The departmental task API is not connected yet. No live records are displayed.</p> :
      reports.length ? reports.map(report => <Link key={report.reference} to={"/preview/officer/detail?ref=" + report.reference} className="mb-4 block break-words rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700">
        <div className="flex flex-wrap justify-between gap-2"><strong>Task for {report.reference}</strong><span className="rounded bg-teal-50 px-3 py-1 text-sm text-teal-900">{report.taskStatus}</span></div>
        <p className="mt-2 font-medium">{categories.find(([code]) => code === report.draft.category)?.[1]}</p>
        <p className="mt-1 text-sm text-slate-600">Example department (simulated assignment)</p>
        <p className="mt-4 text-sm font-semibold text-teal-800">View task details</p>
      </Link>) : <div className="rounded-xl border border-slate-200 bg-white p-6">{preview.reports.length > 0 ? 'Awaiting administrator review. No tasks assigned.' : <>No simulated task yet. <Link to="/preview/report" className="font-semibold text-teal-800 underline">Create a preview report</Link>.</>}</div>}
  </WorkflowLayout>
}
