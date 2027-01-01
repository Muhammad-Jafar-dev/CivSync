import type { PreviewReport, PreviewStartInput, ReportDraft, TaskStatus } from '../types/workflow'
import { validateReportFields } from '../validation/report.ts'

export const categories = [
  ['garbage', 'Garbage'], ['drainage', 'Drainage and Sewerage'], ['water', 'Water Supply'],
  ['road', 'Road Damage'], ['streetlight', 'Streetlights'], ['other', 'Other'],
] as const

export function validateDraft(draft: ReportDraft): string {
  if (!categories.some(([code]) => code === draft.category)) return 'Select a category.'
  return validateReportFields(draft)
}

function entry(label: string, note?: string) {
  return { label, time: new Date().toISOString(), ...(note ? { note } : {}) }
}

// UI-only illustration: never use this function to decide real routing.
export function makePreview(draft: ReportDraft): PreviewReport {
  if (draft.category === 'other') {
    return {
      reference: 'PREVIEW-001', draft,
      reportStatus: 'PendingAdminReview', incidentStatus: 'Open', taskId: null, taskStatus: null, fieldStaffName: null, workNote: null,
      history: [entry('Report submitted (preview)'), entry('Pending Admin Review (Other category)')],
    }
  }
  return {
    reference: 'PREVIEW-001', draft,
    reportStatus: 'LinkedToIncident', incidentStatus: 'Open', taskId: 1, taskStatus: 'Assigned', fieldStaffName: null, workNote: null,
    history: [entry('Report submitted (preview)'), entry('Example department assigned (simulated)')],
  }
}

export function nextTaskAction(status: TaskStatus): TaskStatus | null {
  if (status === 'Assigned') return 'Accepted'
  if (status === 'Accepted' || status === 'Reopened') return 'InProgress'
  if (status === 'InProgress') return 'Resolved'
  return null
}

export function citizenStatus(report: PreviewReport): string {
  return report.reportStatus === 'PendingAdminReview' ? 'Pending Admin Review' : report.incidentStatus
}

export function canConfirmPreview(report: PreviewReport): boolean {
  return report.reportStatus === 'LinkedToIncident'
    && report.incidentStatus === 'Resolved'
    && report.taskStatus === 'Resolved'
    && Boolean(report.workNote?.trim())
}

export function advancePreview(report: PreviewReport, workNote = '', start?: PreviewStartInput): PreviewReport {
  if (!report.taskStatus || report.reportStatus !== 'LinkedToIncident') return report
  const next = nextTaskAction(report.taskStatus)
  if (!next) return report
  const note = workNote.trim()
  const staff = start?.fieldStaffName?.trim() ?? ''
  const progress = start?.progressNote?.trim() ?? ''
  if (next === 'Resolved' && (!note || note.length > 1000)) return report
  if (next === 'InProgress' && (staff.length > 100 || progress.length > 1000)) return report
  return {
    ...report, taskStatus: next, incidentStatus: next === 'Resolved' ? 'Resolved' : 'InProgress',
    workNote: next === 'Resolved' ? note : report.workNote,
    fieldStaffName: next === 'InProgress' && staff ? staff : report.fieldStaffName,
    history: [...report.history, entry('Task: ' + next, next === 'Resolved' ? note : next === 'InProgress' ? progress || undefined : undefined)],
  }
}

export function confirmPreview(report: PreviewReport, resolved: boolean): PreviewReport {
  if (!canConfirmPreview(report)) return report
  return { ...report, reportStatus: resolved ? 'Closed' : 'LinkedToIncident',
    incidentStatus: resolved ? 'Closed' : 'Reopened', taskStatus: resolved ? 'Resolved' : 'Reopened',
    history: [...report.history, entry(resolved ? 'Citizen confirmed resolution (preview)' : 'Citizen reported unresolved (preview)')] }
}
