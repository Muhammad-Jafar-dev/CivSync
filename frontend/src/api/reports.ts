import axios from 'axios'
import { api } from './client.ts'
import type { Category } from './categories.ts'
import type { ReportDraft, ReportStatus, IncidentStatus, TaskStatus, TimelineEntry } from '../types/workflow'
import { validateLiveDraft } from '../validation/report.ts'

// T-03 agreed contract. T-04 is merged and verified.
export type ReportSubmission = {
  category: number
  description: string
  latitude: number
  longitude: number
}
export type ReportSubmissionResponse = {
  id: number
  reference_number: string
  category: string
  status: 'LinkedToIncident' | 'PendingAdminReview'
  submitted_at: string
  incident: { id: number; status: 'Open' }
  departments: string[]
}
export type PreparedReport =
  | { error: string; payload: null }
  | { error: ''; payload: ReportSubmission }

export function prepareReportSubmission(draft: ReportDraft, options: readonly Category[]): PreparedReport {
  const { error, categoryId } = validateLiveDraft(draft, options)
  if (error || categoryId === null || !draft.pin) {
    return { error: error || 'Select a valid location on the map.', payload: null }
  }
  return {
    error: '',
    payload: {
      category: categoryId,
      description: draft.description.trim(),
      latitude: Number(draft.pin.lat.toFixed(6)),
      longitude: Number(draft.pin.lng.toFixed(6)),
    },
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value && typeof value === 'object' && !Array.isArray(value))
}
function isId(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value > 0
}
function nonBlank(value: unknown): value is string {
  return typeof value === 'string' && Boolean(value.trim())
}

export function parseReportSubmission(data: unknown): ReportSubmissionResponse {
  if (!isRecord(data)
    || !isId(data.id) || !nonBlank(data.reference_number) || !nonBlank(data.category)
    || (data.status !== 'LinkedToIncident' && data.status !== 'PendingAdminReview')
    || !nonBlank(data.submitted_at) || !Number.isFinite(Date.parse(data.submitted_at))
    || !isRecord(data.incident) || !isId(data.incident.id) || data.incident.status !== 'Open'
    || !Array.isArray(data.departments) || !data.departments.every(nonBlank)
    || (data.status === 'PendingAdminReview' && data.departments.length !== 0)
    || (data.status === 'LinkedToIncident' && data.departments.length === 0)) {
    throw new Error('Invalid report submission response')
  }
  return {
    id: data.id, reference_number: data.reference_number, category: data.category,
    status: data.status, submitted_at: data.submitted_at,
    incident: { id: data.incident.id, status: data.incident.status },
    departments: [...data.departments],
  }
}

// A lost response or malformed success may mean the report was saved. Never retry it automatically.
export class UnknownReportOutcomeError extends Error {
  constructor() {
    super('We could not confirm that your report was saved. It may already be saved. Wait one minute and check My reports before submitting again. If it is not there, open the report form again and submit it.')
    this.name = 'UnknownReportOutcomeError'
  }
}
export class ReportSubmissionInProgressError extends Error {
  constructor() {
    super('A report submission is already in progress.')
    this.name = 'ReportSubmissionInProgressError'
  }
}

export async function submitReport(payload: ReportSubmission): Promise<ReportSubmissionResponse> {
  try {
    const response = await api.post<unknown>('/reports/', payload, { timeout: 15000 })
    if (response.status !== 201) throw new UnknownReportOutcomeError()
    return parseReportSubmission(response.data)
  } catch (error) {
    // Retain server validation and permission errors. Transport errors, 5xx and invalid 2xx are ambiguous.
    if (axios.isAxiosError(error) && error.response && [400, 401, 403, 404, 405, 429].includes(error.response.status)) throw error
    throw new UnknownReportOutcomeError()
  }
}

// Messages for a definitive rejection. Do not expose raw server exceptions or retry an unknown result.
export function reportSubmissionError(error: unknown): string {
  if (error instanceof UnknownReportOutcomeError) return error.message
  if (axios.isAxiosError(error)) {
    const response = error.response
    switch (response?.status) {
      case 400: {
        const data = response.data
        if (isRecord(data)) {
          const labels: Record<string, string> = { category: 'Category', description: 'Description', latitude: 'Latitude', longitude: 'Longitude' }
          const invalid = Object.keys(labels).filter(key => key in data).map(key => labels[key])
          if (invalid.length) return 'Check the following fields and try again: ' + invalid.join(', ') + '.'
        }
        return 'The server rejected this report. Check the fields and try again.'
      }
      case 401: return 'Your session has expired. Please sign in again.'
      case 403: return 'You do not have permission to submit a report.'
      case 404:
      case 405: return 'Report submission is unavailable. Your draft has been kept.'
      case 429: return 'Too many requests. Please wait before trying again.'
    }
  }
  return 'The report could not be submitted. Your draft has been kept.'
}

// Create one submitter per report form; it prevents double submissions while a request is pending.
export function createReportSubmitter(send = submitReport) {
  let submitting = false
  return async (payload: ReportSubmission): Promise<ReportSubmissionResponse> => {
    if (submitting) throw new ReportSubmissionInProgressError()
    submitting = true
    try { return await send(payload) }
    finally { submitting = false }
  }
}


// T-03 agreed contract. T-05 is merged (PR #11, ffbb2f5) and independently verified.
export const REPORT_TRACKING_API_READY = true
export const REPORT_PAGE_SIZE = 20
export type ReportIncidentStatus = IncidentStatus | 'Merged'
export type ReportListItem = {
  id: number
  reference_number: string
  category: string
  status: ReportStatus
  incident_status: ReportIncidentStatus
  submitted_at: string
}
export type ReportPage = {
  count: number
  next: string | null
  previous: string | null
  results: ReportListItem[]
}
export type ReportTaskSummary = { department: string; status: TaskStatus; work_note: string | null }
export type ReportHistoryEntry = {
  entity: 'Report' | 'Incident' | 'Task'
  department: string | null
  from_status: string | null
  to_status: string
  note: string | null
  changed_at: string
}
export type ReportDetail = Omit<ReportListItem, 'incident_status'> & {
  description: string
  latitude: number
  longitude: number
  incident: { id: number; status: ReportIncidentStatus }
  tasks: ReportTaskSummary[]
  is_confirmed: boolean
  can_respond: boolean
  history: ReportHistoryEntry[]
}

const reportStatuses: readonly ReportStatus[] = ['Submitted', 'PendingAdminReview', 'LinkedToIncident', 'Closed']
const incidentStatuses: readonly ReportIncidentStatus[] = ['Open', 'InProgress', 'Resolved', 'Reopened', 'Closed', 'Merged']
const taskStatuses: readonly TaskStatus[] = ['Assigned', 'Accepted', 'InProgress', 'Resolved', 'Reopened', 'Cancelled']
const oneOf = <T extends string>(value: unknown, options: readonly T[]): value is T =>
  typeof value === 'string' && options.some(item => item === value)
const validDate = (value: unknown): value is string => nonBlank(value) && Number.isFinite(Date.parse(value))
const nullableText = (value: unknown): value is string | null => value === null || typeof value === 'string'
const validCoordinate = (value: unknown, limit: number): value is number =>
  typeof value === 'number' && Number.isFinite(value) && Math.abs(value) <= limit
const pageLink = (value: unknown): value is string | null => value === null || nonBlank(value)

function parseReportFields(data: unknown): Omit<ReportListItem, 'incident_status'> {
  if (!isRecord(data) || !isId(data.id) || !nonBlank(data.reference_number)
    || !nonBlank(data.category) || !oneOf(data.status, reportStatuses) || !validDate(data.submitted_at)) {
    throw new Error('Invalid report fields')
  }
  return { id: data.id, reference_number: data.reference_number, category: data.category,
    status: data.status, submitted_at: data.submitted_at }
}

export function parseReportPage(data: unknown): ReportPage {
  if (!isRecord(data) || typeof data.count !== 'number' || !Number.isSafeInteger(data.count)
    || data.count < 0 || !pageLink(data.next) || !pageLink(data.previous)
    || !Array.isArray(data.results) || data.results.length > REPORT_PAGE_SIZE || data.results.length > data.count) {
    throw new Error('Invalid report page')
  }
  const ids = new Set<number>()
  const results = data.results.map(value => {
    const fields = parseReportFields(value)
    if (!isRecord(value) || !oneOf(value.incident_status, incidentStatuses) || ids.has(fields.id)
      || (fields.status === 'PendingAdminReview' && value.incident_status !== 'Open')) {
      throw new Error('Invalid report list item')
    }
    ids.add(fields.id)
    return { ...fields, incident_status: value.incident_status }
  })
  return { count: data.count, next: data.next, previous: data.previous, results }
}

function parseTaskSummary(data: unknown): ReportTaskSummary {
  if (!isRecord(data) || !nonBlank(data.department) || !oneOf(data.status, taskStatuses) || !nullableText(data.work_note)) {
    throw new Error('Invalid report task')
  }
  return { department: data.department, status: data.status, work_note: data.work_note }
}

export function parseHistoryEntry(data: unknown): ReportHistoryEntry {
  if (!isRecord(data) || !oneOf(data.entity, ['Report', 'Incident', 'Task'] as const)
    || (data.entity === 'Task' ? !nonBlank(data.department) : data.department !== null)
    || !nullableText(data.from_status) || !nonBlank(data.to_status)
    || !nullableText(data.note) || !validDate(data.changed_at)) {
    throw new Error('Invalid status history entry')
  }
  const statuses: readonly string[] = data.entity === 'Report' ? reportStatuses : data.entity === 'Incident' ? incidentStatuses : taskStatuses
  if (!oneOf(data.to_status, statuses) || (data.from_status !== null && !oneOf(data.from_status, statuses))) {
    throw new Error('Invalid status history transition')
  }
  return { entity: data.entity, department: data.department as string | null,
    from_status: data.from_status, to_status: data.to_status, note: data.note, changed_at: data.changed_at }
}

export function parseReportDetail(data: unknown): ReportDetail {
  const fields = parseReportFields(data)
  if (!isRecord(data) || !nonBlank(data.description)
    || !validCoordinate(data.latitude, 90) || !validCoordinate(data.longitude, 180)
    || !isRecord(data.incident) || !isId(data.incident.id) || !oneOf(data.incident.status, incidentStatuses)
    || !Array.isArray(data.tasks) || !Array.isArray(data.history)
    || typeof data.is_confirmed !== 'boolean' || typeof data.can_respond !== 'boolean'
    || (fields.status === 'PendingAdminReview' && (data.incident.status !== 'Open' || data.tasks.length !== 0 || data.can_respond))
    || (data.can_respond && (fields.status !== 'LinkedToIncident' || data.incident.status !== 'Resolved' || data.is_confirmed))) {
    throw new Error('Invalid report detail')
  }
  const history = data.history.map(parseHistoryEntry)
  // Preserve the server order, including entries with identical timestamps.
  if (history.some((entry, index) => index > 0 && Date.parse(entry.changed_at) < Date.parse(history[index - 1].changed_at))) {
    throw new Error('Invalid report history order')
  }
  return { ...fields, description: data.description, latitude: data.latitude, longitude: data.longitude,
    incident: { id: data.incident.id, status: data.incident.status }, tasks: data.tasks.map(parseTaskSummary),
    is_confirmed: data.is_confirmed, can_respond: data.can_respond, history }
}

export async function getMyReports(page = 1, signal?: AbortSignal): Promise<ReportPage> {
  if (!isId(page)) throw new Error('Invalid page number')
  // Never follow arbitrary links from an API response. Request the next numeric page from our own API.
  const response = await api.get<unknown>('/reports/', { params: { page }, signal, timeout: 10000 })
  return parseReportPage(response.data)
}

export async function getReport(id: number, signal?: AbortSignal): Promise<ReportDetail> {
  if (!isId(id)) throw new Error('Invalid report id')
  const response = await api.get<unknown>('/reports/' + id + '/', { signal, timeout: 10000 })
  const detail = parseReportDetail(response.data)
  if (detail.id !== id) throw new Error('Unexpected report id')
  return detail
}

export function displayStatus(status: string): string {
  const labels: Record<string, string> = { PendingAdminReview: 'Pending Admin Review', LinkedToIncident: 'Linked to incident', InProgress: 'In Progress' }
  return labels[status] ?? status
}
export function reportDisplayStatus(status: ReportStatus, incident: ReportIncidentStatus): string {
  return displayStatus(status === 'PendingAdminReview' || status === 'Closed' || status === 'Submitted' ? status : incident)
}
export function reportTimeline(detail: ReportDetail): TimelineEntry[] {
  // Pending review has no assigned department; show the report's submission/review timeline.
  return detail.history.filter(entry => detail.status !== 'PendingAdminReview' || entry.entity === 'Report').map(entry => ({
    label: (entry.entity === 'Task' ? entry.department + ' task' : entry.entity) + ': ' +
      (entry.from_status === null ? '' : displayStatus(entry.from_status) + ' → ') + displayStatus(entry.to_status),
    time: entry.changed_at,
    ...(entry.note ? { note: entry.note } : {}),
  }))
}
export function reportReadError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    switch (error.response?.status) {
      case 401: return 'Your session has expired. Please sign in again.'
      case 403:
      case 404: return 'This report or page is unavailable, or you do not have permission to view it.'
      case 429: return 'Too many requests. Please wait and try again.'
    }
    if (!error.response) return 'Unable to reach the server. Check your connection and try again.'
  }
  return 'Unable to load reports. Please try again.'
}
export type ReportReadState<T> = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

// T-07 merged in PR #13 (9a6749f). The backend remains the authority for eligibility.
export type ResolutionResult =
  | { incident_status: 'Closed'; report_status: 'Closed' }
  | { incident_status: 'Resolved' | 'Reopened'; report_status: 'LinkedToIncident' }

export function parseResolutionResult(data: unknown, resolved: boolean): ResolutionResult {
  if (typeof resolved === 'boolean' && isRecord(data)) {
    if (resolved && data.incident_status === 'Closed' && data.report_status === 'Closed')
      return { incident_status: 'Closed', report_status: 'Closed' }
    if (data.report_status === 'LinkedToIncident'
      && ((resolved && data.incident_status === 'Resolved') || (!resolved && data.incident_status === 'Reopened')))
      return { incident_status: resolved ? 'Resolved' : 'Reopened', report_status: 'LinkedToIncident' }
  }
  throw new Error('Invalid resolution response')
}

export class ResolutionUnknownError extends Error {
  constructor() {
    super('We could not confirm your answer. It may already be saved.')
    this.name = 'ResolutionUnknownError'
  }
}
export class ResolutionInProgressError extends Error {
  constructor() { super('An answer is already in progress.'); this.name = 'ResolutionInProgressError' }
}
export async function respondToResolution(incidentId: number, resolved: boolean): Promise<ResolutionResult> {
  if (!isId(incidentId) || typeof resolved !== 'boolean') throw new Error('Invalid incident or answer')
  try {
    const response = await api.post<unknown>('/incidents/' + incidentId + '/respond/', { resolved }, { timeout: 15000 })
    if (response.status !== 200) throw new ResolutionUnknownError()
    return parseResolutionResult(response.data, resolved)
  } catch (error) {
    if (axios.isAxiosError(error) && error.response && [400, 401, 403, 404, 405, 429].includes(error.response.status)) throw error
    throw new ResolutionUnknownError()
  }
}
export function createResolutionSubmitter(send = respondToResolution) {
  let busy = false
  return async (incidentId: number, resolved: boolean): Promise<ResolutionResult> => {
    if (busy) throw new ResolutionInProgressError()
    busy = true
    try { return await send(incidentId, resolved) }
    finally { busy = false }
  }
}
export function resolutionError(error: unknown): { message: string; inaccessible: boolean; reload: boolean; uncertain: boolean } {
  if (axios.isAxiosError(error)) {
    if ([401, 403, 404].includes(error.response?.status ?? 0))
      return { message: reportReadError(error), inaccessible: true, reload: false, uncertain: false }
    if (error.response?.status === 400) {
      const data: unknown = error.response.data
      const detail = isRecord(data) && typeof data.detail === 'string' ? data.detail.trim() : ''
      return { message: detail || 'The answer was rejected.', inaccessible: false, reload: true, uncertain: false }
    }
    if ([405, 429].includes(error.response?.status ?? 0))
      return { message: error.response?.status === 429 ? 'Too many requests. Wait and refresh the report before answering again.' :
        'The answer was rejected. Refresh the report before answering again.', inaccessible: false, reload: false, uncertain: false }
  }
  return { message: error instanceof ResolutionUnknownError ? error.message : 'We could not confirm your answer. It may already be saved.',
    inaccessible: false, reload: true, uncertain: true }
}

type ResolutionUpdate = {
  data: ReportDetail | null
  message: string
  inaccessible: boolean
  blocked: boolean
  failed: boolean
}

// One answer POST, followed by at most one report GET. Recovery never resends the answer.
export async function submitResolutionAndReload(
  reportId: number, incidentId: number, resolved: boolean, signal: AbortSignal | undefined,
  send = respondToResolution, read = getReport,
): Promise<ResolutionUpdate | null> {
  if (signal?.aborted) return null
  let rejection: ReturnType<typeof resolutionError> | null = null
  try {
    await send(incidentId, resolved)
  } catch (error) {
    rejection = resolutionError(error)
  }
  if (signal?.aborted) return null
  if (rejection && !rejection.reload) return {
    data: null, message: rejection.message, inaccessible: rejection.inaccessible, blocked: true, failed: true,
  }
  try {
    const data = await read(reportId, signal)
    if (signal?.aborted) return null
    // A lost POST reply may still commit after this GET. Do not enable another answer
    // on an eligible report until the citizen deliberately refreshes it again.
    const blocked = Boolean(rejection?.uncertain && data.can_respond)
    return {
      data, inaccessible: false, blocked, failed: Boolean(rejection),
      message: rejection ? rejection.message + (blocked ? ' Refresh the report again before answering.' : ' The latest report status is shown.') :
        'Your answer has been saved.',
    }
  } catch (error) {
    if (signal?.aborted) return null
    const inaccessible = resolutionError(error).inaccessible
    const message = rejection ? rejection.message + ' We could not refresh the report.' :
      'Your answer was saved, but we could not refresh the report.'
    return { data: null, inaccessible, blocked: true, failed: true,
      message: message + (inaccessible ? ' ' + reportReadError(error) : ' Refresh before taking another action.') }
  }
}
