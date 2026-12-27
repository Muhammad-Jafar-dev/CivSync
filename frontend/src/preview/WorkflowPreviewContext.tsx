import { createContext, useContext, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import type { ReactNode } from 'react'
import type { PreviewReport, ReportDraft } from '../types/workflow'
import { advancePreview, confirmPreview, makePreview } from './workflow'

type Preview = {
  reports: PreviewReport[]
  report: PreviewReport | null
  create: (draft: ReportDraft) => string
  advance: (workNote?: string) => void
  confirm: (resolved: boolean) => void
  reset: () => void
}

const Context = createContext<Preview | null>(null)

export function WorkflowPreviewProvider({ children }: { children: ReactNode }) {
  const [reports, setReports] = useState<PreviewReport[]>([])
  const [params] = useSearchParams()
  const id = params.get('ref')
  const report = id === null ? reports[0] ?? null : reports.find(item => item.reference === id) ?? null

  function update(change: (item: PreviewReport) => PreviewReport) {
    // Ignore a second action from the same render after the record changes.
    setReports(items => items.map(item => item === report ? change(item) : item))
  }

  return <Context.Provider value={{
    reports, report,
    create: draft => {
      const reference = 'PREVIEW-' + String(reports.length + 1).padStart(3, '0')
      const item = { ...makePreview(draft), reference }
      setReports(items => [item, ...items])
      return reference
    },
    advance: workNote => update(item => advancePreview(item, workNote)),
    confirm: resolved => update(item => confirmPreview(item, resolved)),
    reset: () => setReports([]),
  }}>{children}</Context.Provider>
}

export function useWorkflowPreview() { return useContext(Context) }
