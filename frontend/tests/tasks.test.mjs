import test from 'node:test'
import assert from 'node:assert/strict'
import { AxiosError } from 'axios'
import { api, setSession } from '../src/api/client.ts'
import { TASK_API_READY, parseTaskPage, parseTaskDetail, getTasks, getTask, taskAction, prepareTaskAction,
  submitTaskAction, createTaskActionSubmitter, TaskActionInProgressError, TaskActionUnknownError, TaskInputError,
  taskActionError, taskReadError, taskTimeline } from '../src/api/tasks.ts'

const time = '2026-12-31T15:00:00+05:00'
const listItem = { id: 7, status: 'Assigned', category: 'Streetlights', latitude: 33.6139, longitude: 72.967,
  incident_status: 'Open', report_count: 1, created_at: time }
const page = { count: 21, next: 'http://localhost:8000/api/tasks/?page=2', previous: null, results: [listItem] }
const detail = { id: 7, status: 'Assigned', department: 'CDA', category: 'Streetlights', latitude: 33.6139, longitude: 72.967,
  field_staff_name: null, work_note: null, created_at: time, incident: { id: 9, status: 'Open' },
  reports: [{ reference_number: 'CS-MOCK-01', description: 'Lamp not working near road', submitted_at: time }],
  other_departments: [{ department: 'Another department', status: 'Assigned' }],
  history: [{ entity: 'Incident', department: null, from_status: null, to_status: 'Open', note: null, changed_at: time },
    { entity: 'Task', department: 'CDA', from_status: null, to_status: 'Assigned', note: null, changed_at: time }] }
const accepted = { ...detail, status: 'Accepted', incident: { id: 9, status: 'InProgress' } }
const started = { ...accepted, status: 'InProgress', field_staff_name: 'Team A' }
const resolved = { ...started, status: 'Resolved', work_note: 'Lamp replaced', incident: { id: 9, status: 'Resolved' } }

test('task page accepts fixed pagination and strips unrelated fields', () => {
  assert.deepEqual(parseTaskPage({ ...page, results: [{ ...listItem, citizen: 'never shown' }] }), page)
  assert.deepEqual(parseTaskPage({ count: 0, next: null, previous: null, results: [] }), { count: 0, next: null, previous: null, results: [] })
  for (const bad of [{ ...page, count: -1 }, { ...page, next: 2 }, { ...page, results: [listItem, listItem] },
    { ...page, results: [{ ...listItem, status: 'Done' }] }, { ...page, results: [{ ...listItem, longitude: '72.967' }] },
    { ...page, results: [{ ...listItem, report_count: -1 }] }]) assert.throws(() => parseTaskPage(bad))
})
test('detail contains approved report fields, departments, null notes, and deterministic history', () => {
  assert.deepEqual(parseTaskDetail({ ...detail, reports: [{ ...detail.reports[0], citizen_name: 'private', citizen_email: 'private' }] }), detail)
  assert.deepEqual(taskTimeline(detail.history).map(x => x.label), ['Incident: Open', 'CDA task: Assigned'])
  for (const bad of [{ ...detail, field_staff_name: undefined }, { ...detail, latitude: 91 }, { ...detail, reports: [{ reference_number: 'x' }] },
    { ...detail, other_departments: [{ department: 'X', status: 'Invalid' }] },
    { ...detail, history: [{ ...detail.history[1], department: null }] }]) assert.throws(() => parseTaskDetail(bad))
})
test('officer actions follow status, start and resume share endpoint, notes validated', () => {
  assert.equal(taskAction('Assigned'), 'accept'); assert.equal(taskAction('Accepted'), 'start'); assert.equal(taskAction('Reopened'), 'start')
  assert.equal(taskAction('InProgress'), 'resolve'); assert.equal(taskAction('Resolved'), null); assert.equal(taskAction('Cancelled'), null)
  assert.equal(prepareTaskAction('Assigned', 'accept'), undefined)
  assert.deepEqual(prepareTaskAction('Accepted', 'start', { fieldStaffName: ' Team A ', progressNote: ' Inspect lamp ' }), { field_staff_name: 'Team A', note: 'Inspect lamp' })
  assert.deepEqual(prepareTaskAction('Reopened', 'start', { fieldStaffName: ' ', progressNote: '' }), {})
  assert.deepEqual(prepareTaskAction('InProgress', 'resolve', { workNote: ' Lamp replaced ' }), { work_note: 'Lamp replaced' })
  for (const [status, action, input] of [
    ['Assigned', 'start', {}], ['Resolved', 'resolve', { workNote: 'yes' }], ['Cancelled', 'accept', {}],
    ['Accepted', 'start', { fieldStaffName: 'x'.repeat(101) }], ['Reopened', 'start', { progressNote: 'x'.repeat(1001) }],
    ['InProgress', 'resolve', { workNote: '   ' }], ['InProgress', 'resolve', { workNote: 'x'.repeat(1001) }],
  ]) assert.throws(() => prepareTaskAction(status, action, input), TaskInputError)
})
function fakeSession() {
  const storage = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { value: { getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key) }, configurable: true })
  globalThis.window = new EventTarget()
  globalThis.window.localStorage = { removeItem() {} }
  setSession('demo-access', 'demo-refresh')
}
test('mock GET requests use shared JWT client, fixed URLs, page and cancellation', async () => {
  fakeSession()
  const adapter = api.defaults.adapter
  const controller = new AbortController()
  let calls = 0
  try {
    api.defaults.adapter = async config => {
      calls++; assert.equal(config.method, 'get'); assert.equal(config.headers.Authorization, 'Bearer demo-access'); assert.equal(config.signal, controller.signal)
      if (calls === 1) { assert.equal(config.url, '/tasks/'); assert.deepEqual(config.params, { page: 2 }); return { data: page, config, status: 200 } }
      assert.equal(config.url, '/tasks/7/'); return { data: detail, config, status: 200 }
    }
    assert.deepEqual(await getTasks(2, controller.signal), page)
    assert.deepEqual(await getTask(7, controller.signal), detail)
    await assert.rejects(getTask(0)); await assert.rejects(getTasks(0)); assert.equal(calls, 2)
    api.defaults.adapter = async config => ({ data: { ...detail, id: 8 }, config, status: 200 })
    await assert.rejects(getTask(7), /Unexpected task ID/)
  } finally { api.defaults.adapter = adapter }
})
test('mock POST requests validate exact endpoints and payloads, apply server status only', async () => {
  fakeSession(); const adapter = api.defaults.adapter; let calls = 0
  try {
    const expectations = [
      ['/tasks/7/accept/', undefined, accepted], ['/tasks/7/start/', { field_staff_name: 'Team A', note: 'Survey' }, started],
      ['/tasks/7/resolve/', { work_note: 'Lamp replaced' }, resolved], ['/tasks/7/start/', {}, started],
    ]
    api.defaults.adapter = async config => {
      const [url, body, response] = expectations[calls++]
      assert.equal(config.url, url); assert.equal(config.method, 'post'); assert.equal(config.timeout, 15000)
      assert.equal(config.headers.Authorization, 'Bearer demo-access')
      assert.deepEqual(config.data === undefined ? undefined : JSON.parse(config.data), body)
      return { data: response, config, status: 200 }
    }
    assert.deepEqual(await submitTaskAction(7, 'Assigned', 'accept'), accepted)
    assert.deepEqual(await submitTaskAction(7, 'Accepted', 'start', { fieldStaffName: 'Team A', progressNote: 'Survey' }), started)
    assert.deepEqual(await submitTaskAction(7, 'InProgress', 'resolve', { workNote: 'Lamp replaced' }), resolved)
    assert.deepEqual(await submitTaskAction(7, 'Reopened', 'start'), started)
    await assert.rejects(submitTaskAction(7, 'Resolved', 'resolve', { workNote: 'again' }), TaskInputError)
    assert.equal(calls, 4)
  } finally { api.defaults.adapter = adapter }
})
test('ambiguous transport, unexpected ID/status and permission rejection do not retry task actions', async () => {
  fakeSession(); const adapter = api.defaults.adapter; let calls = 0
  try {
    api.defaults.adapter = async () => { calls++; throw new AxiosError('Network Error', 'ERR_NETWORK') }
    await assert.rejects(submitTaskAction(7, 'Assigned', 'accept'), TaskActionUnknownError)
    assert.equal(calls, 1)
    assert.equal(taskActionError(new TaskActionUnknownError()).refreshRequired, true)
    api.defaults.adapter = async config => ({ data: { ...accepted, id: 8 }, config, status: 200 })
    await assert.rejects(submitTaskAction(7, 'Assigned', 'accept'), TaskActionUnknownError)
    api.defaults.adapter = async config => ({ data: detail, config, status: 200 })
    await assert.rejects(submitTaskAction(7, 'Assigned', 'accept'), TaskActionUnknownError)
    for (const status of [400, 403, 404]) {
      api.defaults.adapter = async config => { throw new AxiosError('Rejected', 'ERR_BAD_REQUEST', config, undefined, { status, data: {}, config, statusText: 'Rejected', headers: {} }) }
      await assert.rejects(submitTaskAction(7, 'Assigned', 'accept'), error => {
        const result = taskActionError(error)
        return result.refreshRequired && result.inaccessible === (status !== 400)
      })
    }
    await assert.rejects(getTasks(), error => taskReadError(error).includes('permission'))
  } finally { api.defaults.adapter = adapter }
})
test('one in-flight action per task detail, no live activation before T-06 verification', async () => {
  let release, calls = 0
  const send = createTaskActionSubmitter(() => { calls++; return new Promise(resolve => { release = resolve }) })
  const first = send(7, 'Assigned', 'accept')
  await assert.rejects(send(7, 'Assigned', 'accept'), TaskActionInProgressError)
  assert.equal(calls, 1); release(accepted); assert.deepEqual(await first, accepted)
  assert.equal(TASK_API_READY, false)
})
