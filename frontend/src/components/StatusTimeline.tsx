import type { TimelineEntry } from '../types/workflow'

export default function StatusTimeline({ history }: { history: TimelineEntry[] }) {
  return <ol className="space-y-3 border-l-2 border-teal-200 pl-5" aria-label="Status history">
    {history.map((item, index) => <li key={item.time + index}>
      <p className="font-medium text-slate-800">{item.label}</p>
      <time dateTime={item.time} className="text-xs text-slate-500">{new Date(item.time).toLocaleString()}</time>
    </li>)}
  </ol>
}
