import type { PreviewReport, ReportDraft, TaskStatus } from '../types/workflow'

export const categories = [
  ['garbage', 'Garbage'], ['drainage', 'Drainage and Sewerage'], ['water', 'Water Supply'],
  ['road', 'Road Damage'], ['streetlight', 'Streetlights'], ['other', 'Other'],
] as const

export function validateDraft(draft: ReportDraft): string {
  if (!categories.some(([code]) => code === draft.category)) return 'Select a category.'
  const length = draft.description.trim().length
  if (length < 10 || length > 1000) return 'Description must contain 10 to 1000 characters.'
  const pin = draft.pin
  if (!pin || !Number.isFinite(pin.lat) || !Number.isFinite(pin.lng) || Math.abs(pin.lat) > 90 || Math.abs(pin.lng) > 180) return 'Select a valid location on the map.'
  return ''
}

function entry(label: string, note?: string) {
  return { label, time: new Date().toISOString(), ...(note ? { note } : {}) }
}

// UI-only illustration: never use this function to decide real routing.
export function makePreview(draft: ReportDraft): PreviewReport {
  if (draft.category === 'other') {
    return {
      reference: 'PREVIEW-001', draft,
      reportStatus: 'PendingAdminReview', incidentStatus: 'Open', taskStatus: null, workNote: null,
      history: [entry('Report submitted (preview)'), entry('Pending Admin Review (Other category)')],
    }
  }
  return {
    reference: 'PREVIEW-001', draft,
    reportStatus: 'LinkedToIncident', incidentStatus: 'Open', taskStatus: 'Assigned', workNote: null,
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

export function advancePreview(report: PreviewReport, workNote = ''): PreviewReport {
  if (!report.taskStatus || report.reportStatus !== 'LinkedToIncident') return report
  const next = nextTaskAction(report.taskStatus)
  if (!next) return report
  const note = workNote.trim()
  if (next === 'Resolved' && !note) return report
  return {
    ...report, taskStatus: next, incidentStatus: next === 'Resolved' ? 'Resolved' : 'InProgress',
    workNote: next === 'Resolved' ? note : report.workNote,
    history: [...report.history, entry('Task: ' + next, next === 'Resolved' ? note : undefined)],
  }
}

export function confirmPreview(report: PreviewReport, resolved: boolean): PreviewReport {
  if (!canConfirmPreview(report)) return report
  return { ...report, reportStatus: resolved ? 'Closed' : 'LinkedToIncident',
    incidentStatus: resolved ? 'Closed' : 'Reopened', taskStatus: resolved ? 'Resolved' : 'Reopened',
    history: [...report.history, entry(resolved ? 'Citizen confirmed resolution (preview)' : 'Citizen reported unresolved (preview)')] }
}
