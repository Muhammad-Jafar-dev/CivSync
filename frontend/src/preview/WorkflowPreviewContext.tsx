import { createContext, useContext, useState } from 'react'
import type { ReactNode } from 'react'
import type { PreviewReport, ReportDraft } from '../types/workflow'
import { advancePreview, confirmPreview, makePreview } from './workflow'

type Preview = {
  report: PreviewReport | null
  create: (draft: ReportDraft) => void
  advance: () => void
  confirm: (resolved: boolean) => void
  reset: () => void
}

const Context = createContext<Preview | null>(null)

export function WorkflowPreviewProvider({ children }: { children: ReactNode }) {
  const [report, setReport] = useState<PreviewReport | null>(null)
  return <Context.Provider value={{
    report, create: (draft) => setReport(makePreview(draft)),
    advance: () => setReport((previous) => previous ? advancePreview(previous) : null),
    confirm: (resolved) => setReport((previous) => previous ? confirmPreview(previous, resolved) : null),
    reset: () => setReport(null),
  }}>{children}</Context.Provider>
}

export function useWorkflowPreview() { return useContext(Context) }
