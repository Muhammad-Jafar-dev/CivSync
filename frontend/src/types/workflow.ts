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

// UI operations only. Supply server DTOs, identifiers and pagination once agreed.
// A live adapter must use the shared client and return authoritative server state.
export interface WorkflowGateway<Id, Category, Submission, Reports, Report, Tasks, Task> {
  categories(): Promise<readonly Category[]>
  submit(draft: Submission): Promise<Report>
  myReports(page: number): Promise<Reports>
  report(id: Id): Promise<Report>
  respond(incidentId: Id, resolved: boolean): Promise<void>
  departmentTasks(page: number): Promise<Tasks>
  task(id: Id): Promise<Task>
  act(taskId: Id, action: 'accept' | 'start' | 'resolve'): Promise<Task>
}
