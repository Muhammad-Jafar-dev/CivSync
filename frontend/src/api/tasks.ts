import axios from 'axios'
import { api } from './client.ts'
import { displayStatus, REPORT_PAGE_SIZE, parseHistoryEntry, type ReportHistoryEntry, type ReportIncidentStatus } from './reports.ts'
import type { TaskStatus, TimelineEntry } from '../types/workflow'

// T-03 agreed contract for T-06. Keep protected task routes off until T-06 is merged and verified.
export const TASK_API_READY = false
export type TaskListItem = {
  id: number; status: TaskStatus; category: string; latitude: number; longitude: number;
  incident_status: ReportIncidentStatus; report_count: number; created_at: string
}
export type TaskPage = { count: number; next: string | null; previous: string | null; results: TaskListItem[] }
export type TaskReport = { reference_number: string; description: string; submitted_at: string }
export type OtherDepartment = { department: string; status: TaskStatus }
export type TaskDetail = Omit<TaskListItem, 'incident_status' | 'report_count'> & {
  department: string; field_staff_name: string | null; work_note: string | null;
  incident: { id: number; status: ReportIncidentStatus };
  reports: TaskReport[]; other_departments: OtherDepartment[]; history: ReportHistoryEntry[]
}
export type TaskAction = 'accept' | 'start' | 'resolve'
export type TaskActionInput = { fieldStaffName?: string; progressNote?: string; workNote?: string }
export type TaskActionPayload = { field_staff_name?: string; note?: string; work_note?: string } | undefined

const taskStatuses: readonly TaskStatus[] = ['Assigned', 'Accepted', 'InProgress', 'Resolved', 'Reopened', 'Cancelled']
const incidentStatuses: readonly ReportIncidentStatus[] = ['Open', 'InProgress', 'Resolved', 'Reopened', 'Closed', 'Merged']
const record = (v: unknown): v is Record<string, unknown> => Boolean(v && typeof v === 'object' && !Array.isArray(v))
const id = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0
const count = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
const nonblank = (v: unknown): v is string => typeof v === 'string' && Boolean(v.trim())
const date = (v: unknown): v is string => nonblank(v) && Number.isFinite(Date.parse(v))
const nullable = (v: unknown): v is string | null => v === null || typeof v === 'string'
const link = (v: unknown): v is string | null => v === null || nonblank(v)
const coordinate = (v: unknown, limit: number): v is number => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) <= limit
const oneOf = <T extends string>(v: unknown, options: readonly T[]): v is T => typeof v === 'string' && options.some(x => x === v)

function baseTask(data: unknown): Omit<TaskListItem, 'incident_status' | 'report_count'> {
  if (!record(data) || !id(data.id) || !oneOf(data.status, taskStatuses) || !nonblank(data.category)
    || !coordinate(data.latitude, 90) || !coordinate(data.longitude, 180) || !date(data.created_at)) throw new Error('Invalid task fields')
  return { id: data.id, status: data.status, category: data.category,
    latitude: data.latitude, longitude: data.longitude, created_at: data.created_at }
}
export function parseTaskPage(data: unknown): TaskPage {
  if (!record(data) || !count(data.count) || !link(data.next) || !link(data.previous)
    || !Array.isArray(data.results) || data.results.length > REPORT_PAGE_SIZE || data.results.length > data.count) throw new Error('Invalid task page')
  const seen = new Set<number>()
  const results = data.results.map(value => {
    const base = baseTask(value)
    if (!record(value) || !oneOf(value.incident_status, incidentStatuses) || !count(value.report_count) || seen.has(base.id)) throw new Error('Invalid task list item')
    seen.add(base.id)
    return { ...base, incident_status: value.incident_status, report_count: value.report_count }
  })
  return { count: data.count, next: data.next, previous: data.previous, results }
}
function parseTaskReport(v: unknown): TaskReport {
  if (!record(v) || !nonblank(v.reference_number) || !nonblank(v.description) || !date(v.submitted_at)) throw new Error('Invalid linked report')
  return { reference_number: v.reference_number, description: v.description, submitted_at: v.submitted_at }
}
function parseDepartment(v: unknown): OtherDepartment {
  if (!record(v) || !nonblank(v.department) || !oneOf(v.status, taskStatuses)) throw new Error('Invalid other department')
  return { department: v.department, status: v.status }
}
export function parseTaskDetail(data: unknown): TaskDetail {
  const base = baseTask(data)
  if (!record(data) || !nonblank(data.department) || !nullable(data.field_staff_name) || !nullable(data.work_note)
    || !record(data.incident) || !id(data.incident.id) || !oneOf(data.incident.status, incidentStatuses)
    || !Array.isArray(data.reports) || !Array.isArray(data.other_departments) || !Array.isArray(data.history)) throw new Error('Invalid task detail')
  const history = data.history.map(parseHistoryEntry)
  if (history.some((entry, i) => i > 0 && Date.parse(entry.changed_at) < Date.parse(history[i - 1].changed_at))) throw new Error('Invalid task history order')
  return { ...base, department: data.department, field_staff_name: data.field_staff_name, work_note: data.work_note,
    incident: { id: data.incident.id, status: data.incident.status }, reports: data.reports.map(parseTaskReport),
    other_departments: data.other_departments.map(parseDepartment), history }
}
export async function getTasks(page = 1, signal?: AbortSignal): Promise<TaskPage> {
  if (!id(page)) throw new Error('Invalid page number')
  const response = await api.get<unknown>('/tasks/', { params: { page }, signal, timeout: 10000 })
  return parseTaskPage(response.data)
}
export async function getTask(taskId: number, signal?: AbortSignal): Promise<TaskDetail> {
  if (!id(taskId)) throw new Error('Invalid task ID')
  const response = await api.get<unknown>('/tasks/' + taskId + '/', { signal, timeout: 10000 })
  const task = parseTaskDetail(response.data)
  if (task.id !== taskId) throw new Error('Unexpected task ID')
  return task
}
export function taskAction(status: TaskStatus): TaskAction | null {
  if (status === 'Assigned') return 'accept'
  if (status === 'Accepted' || status === 'Reopened') return 'start'
  if (status === 'InProgress') return 'resolve'
  return null
}
const targetStatus: Record<TaskAction, TaskStatus> = { accept: 'Accepted', start: 'InProgress', resolve: 'Resolved' }
export class TaskInputError extends Error { constructor(message: string) { super(message); this.name = 'TaskInputError' } }
export class TaskActionUnknownError extends Error {
  constructor() { super('The action result is unknown. Refresh the task before taking another action.'); this.name = 'TaskActionUnknownError' }
}
export class TaskActionInProgressError extends Error {
  constructor() { super('A task action is already in progress.'); this.name = 'TaskActionInProgressError' }
}
export function prepareTaskAction(status: TaskStatus, action: TaskAction, input: TaskActionInput = {}): TaskActionPayload {
  if (taskAction(status) !== action) throw new TaskInputError('This action is not allowed for the current task status.')
  if (action === 'accept') return undefined
  if (action === 'start') {
    const staff = input.fieldStaffName?.trim() ?? '', note = input.progressNote?.trim() ?? ''
    if (staff.length > 100) throw new TaskInputError('Field staff name must be at most 100 characters.')
    if (note.length > 1000) throw new TaskInputError('Progress note must be at most 1000 characters.')
    return { ...(staff ? { field_staff_name: staff } : {}), ...(note ? { note } : {}) }
  }
  const workNote = input.workNote?.trim() ?? ''
  if (!workNote || workNote.length > 1000) throw new TaskInputError('Enter a work note of 1 to 1000 characters.')
  return { work_note: workNote }
}
export async function submitTaskAction(taskId: number, status: TaskStatus, action: TaskAction, input?: TaskActionInput): Promise<TaskDetail> {
  if (!id(taskId)) throw new TaskInputError('Invalid task ID.')
  const payload = prepareTaskAction(status, action, input)
  try {
    const response = await api.post<unknown>('/tasks/' + taskId + '/' + action + '/', payload, { timeout: 15000 })
    if (response.status !== 200) throw new TaskActionUnknownError()
    const task = parseTaskDetail(response.data)
    if (task.id !== taskId || task.status !== targetStatus[action]) throw new TaskActionUnknownError()
    return task
  } catch (error) {
    if (axios.isAxiosError(error) && error.response && [400, 401, 403, 404, 405, 429].includes(error.response.status)) throw error
    throw new TaskActionUnknownError()
  }
}
export function createTaskActionSubmitter(send = submitTaskAction) {
  let busy = false
  return async (taskId: number, status: TaskStatus, action: TaskAction, input?: TaskActionInput): Promise<TaskDetail> => {
    if (busy) throw new TaskActionInProgressError()
    busy = true
    try { return await send(taskId, status, action, input) }
    finally { busy = false }
  }
}
export function taskReadError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 401) return 'Your session has expired. Please sign in again.'
    if ([403, 404].includes(error.response?.status ?? 0)) return 'This task or page is unavailable, or you do not have permission to view it.'
    if (error.response?.status === 429) return 'Too many requests. Please wait and try again.'
    if (!error.response) return 'Unable to reach the server. Check your connection and try again.'
  }
  return 'Unable to load tasks. Please try again.'
}
export function taskActionError(error: unknown): { message: string; refreshRequired: boolean; inaccessible: boolean } {
  if (error instanceof TaskInputError) return { message: error.message, refreshRequired: false, inaccessible: false }
  if (axios.isAxiosError(error) && [401, 403, 404].includes(error.response?.status ?? 0)) {
    return { message: taskReadError(error), refreshRequired: true, inaccessible: true }
  }
  if (axios.isAxiosError(error) && error.response?.status === 400) return { message: 'The action was rejected. Refresh the task to check its current status.', refreshRequired: true, inaccessible: false }
  if (axios.isAxiosError(error) && error.response?.status === 429) return { message: 'Too many requests. Wait and refresh the task before trying again.', refreshRequired: true, inaccessible: false }
  return { message: 'Unable to confirm the action result. Refresh the task before taking another action.', refreshRequired: true, inaccessible: false }
}
export function taskTimeline(history: ReportHistoryEntry[]): TimelineEntry[] {
  return history.map(entry => ({
    label: (entry.entity === 'Task' ? entry.department + ' task' : entry.entity) + ': ' +
      (entry.from_status === null ? '' : displayStatus(entry.from_status) + ' → ') + displayStatus(entry.to_status),
    time: entry.changed_at, ...(entry.note ? { note: entry.note } : {}),
  }))
}
