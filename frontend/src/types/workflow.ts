export type Coordinates = { lat: number; lng: number }
export type ReportDraft = { category: string; description: string; pin: Coordinates | null }
export type IncidentStatus = 'Open' | 'InProgress' | 'Resolved' | 'Reopened' | 'Closed'
export type TaskStatus = 'Assigned' | 'Accepted' | 'InProgress' | 'Resolved' | 'Reopened'
export type ReportStatus = 'Submitted' | 'PendingAdminReview' | 'LinkedToIncident' | 'Closed'
export type TimelineEntry = { label: string; time: string }
export type PreviewReport = {
  reference: string
  draft: ReportDraft
  reportStatus: ReportStatus
  incidentStatus: IncidentStatus | null
  taskStatus: TaskStatus | null
  history: TimelineEntry[]
}
