import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories } from '../../preview/workflow'
import { displayStatus, REPORT_PAGE_SIZE, type ReportReadState } from '../../api/reports'
import { getTasks, taskReadError, TASK_API_READY } from '../../api/tasks'

type TaskCard = { id: number; status: string; category: string; date: string; reportCount: number; href: string; location?: string }
type ListData = { cards: TaskCard[]; count: number; previous: boolean; next: boolean }

function TaskListContent({ state, page, onPage, retry, preview = false }: {
  state: ReportReadState<ListData>; page: number; onPage: (page: number) => void; retry: () => void; preview?: boolean
}) {
  if (state.status === 'loading') return <p role="status" className="rounded-xl border bg-white p-6">Loading tasks...</p>
  if (state.status === 'error') return <div className="rounded-xl border bg-white p-6">
    <p role="alert" className="text-red-800">{state.message}</p>
    <button onClick={retry} className="mt-3 rounded border px-3 py-2 font-semibold text-teal-800">Try again</button>
    {page > 1 && <button onClick={() => onPage(page - 1)} className="ml-3 rounded border px-3 py-2">Previous page</button>}
  </div>
  const { cards, count, previous, next } = state.data
  return <>
    <p role="status" className="mb-4 text-sm text-slate-600">{count} {count === 1 ? 'task' : 'tasks'} · Page {page}</p>
    {cards.length ? cards.map(task => <Link key={task.href} to={task.href} className="mb-4 block break-words rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700">
      <div className="flex flex-wrap justify-between gap-2"><strong>Task {task.id}{preview ? ' (preview)' : ''}</strong><span className="rounded bg-teal-50 px-3 py-1 text-sm text-teal-900">{task.status}</span></div>
      <p className="mt-2 font-medium">{task.category}</p>
      <p className="mt-1 text-sm text-slate-600">{task.reportCount} linked {task.reportCount === 1 ? 'report' : 'reports'}</p>
      {task.location && <p className="text-sm text-slate-600">Location: {task.location}</p>}
      <time dateTime={task.date} className="block text-sm text-slate-600">{new Date(task.date).toLocaleString()}</time>
      <p className="mt-4 text-sm font-semibold text-teal-800">View task details</p>
    </Link>) : <div className="rounded-xl border border-slate-200 bg-white p-6">
      {count === 0 ? <>No {preview ? 'simulated ' : ''}tasks assigned. {preview && <Link to="/preview/report" className="font-semibold text-teal-800 underline">Create a preview report</Link>}</> : 'No tasks on this page.'}
    </div>}
    {(previous || next || page > 1) && <nav aria-label="Task pages" className="mt-4 flex flex-wrap gap-3">
      <button disabled={page === 1} onClick={() => onPage(page - 1)} className="rounded border bg-white px-4 py-2 disabled:opacity-50" aria-label="Previous page">Previous</button>
      <button disabled={!next} onClick={() => onPage(page + 1)} className="rounded border bg-white px-4 py-2 disabled:opacity-50" aria-label="Next page">Next</button>
    </nav>}
  </>
}
function PreviewTaskList() {
  const preview = useWorkflowPreview()
  const [requestedPage, setPage] = useState(1)
  const reports = preview?.reports.filter(r => r.taskStatus !== null && r.taskId !== null) ?? []
  const page = Math.min(requestedPage, Math.max(1, Math.ceil(reports.length / REPORT_PAGE_SIZE)))
  const cards = reports.slice((page - 1) * REPORT_PAGE_SIZE, page * REPORT_PAGE_SIZE).map(r => ({
    id: r.taskId!, status: displayStatus(r.taskStatus!), category: categories.find(([code]) => code === r.draft.category)?.[1] ?? r.draft.category,
    date: r.history[0].time, reportCount: 1, href: '/preview/officer/detail?ref=' + encodeURIComponent(r.reference),
    location: r.draft.pin ? r.draft.pin.lat.toFixed(6) + ', ' + r.draft.pin.lng.toFixed(6) : undefined,
  }))
  return <TaskListContent state={{ status: 'ready', data: { cards, count: reports.length, previous: page > 1, next: page * REPORT_PAGE_SIZE < reports.length } }}
    page={page} onPage={setPage} retry={() => {}} preview />
}
function LiveTaskListRequest({ page, onPage, retry }: { page: number; onPage: (page: number) => void; retry: () => void }) {
  const [state, setState] = useState<ReportReadState<ListData>>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getTasks(page, controller.signal).then(result => {
      if (controller.signal.aborted) return
      setState({ status: 'ready', data: { count: result.count, previous: result.previous !== null, next: result.next !== null,
        cards: result.results.map(task => ({ id: task.id, status: displayStatus(task.status), category: task.category, date: task.created_at,
          reportCount: task.report_count, href: '/officer/tasks/' + task.id, location: task.latitude.toFixed(6) + ', ' + task.longitude.toFixed(6) })) } })
    }).catch(error => { if (!controller.signal.aborted) setState({ status: 'error', message: taskReadError(error) }) })
    return () => controller.abort()
  }, [page])
  return <TaskListContent state={state} page={page} onPage={onPage} retry={retry} />
}
function LiveTaskList() {
  const [page, setPage] = useState(1)
  const [attempt, setAttempt] = useState(0)
  return <LiveTaskListRequest key={page + ':' + attempt} page={page} onPage={setPage} retry={() => setAttempt(value => value + 1)} />
}
export default function TaskListPage() {
  const preview = useWorkflowPreview()
  return <WorkflowLayout title="Assigned tasks" description="Department officers see tasks assigned to their own department.">
    {preview ? <PreviewTaskList /> : TASK_API_READY ? <LiveTaskList /> :
      <p className="rounded-xl border border-slate-200 bg-white p-6">The departmental task API is not connected yet. No live records are displayed.</p>}
  </WorkflowLayout>
}
