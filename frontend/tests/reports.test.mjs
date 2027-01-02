import test from 'node:test'
import assert from 'node:assert/strict'
import { AxiosError } from 'axios'
import { api, setSession } from '../src/api/client.ts'
import {
  prepareReportSubmission, parseReportSubmission, submitReport,
  UnknownReportOutcomeError, createReportSubmitter, ReportSubmissionInProgressError, reportSubmissionError,
  parseReportPage, parseReportDetail, getMyReports, getReport, reportDisplayStatus, reportTimeline, reportReadError, REPORT_TRACKING_API_READY,
  parseResolutionResult, respondToResolution, createResolutionSubmitter, resolutionError, ResolutionUnknownError, ResolutionInProgressError, submitResolutionAndReload,
} from '../src/api/reports.ts'

const options = [
  { id: 5, name: 'Streetlights', description: 'Lights' },
  { id: 8, name: 'Other', description: 'Other issues' },
]
const draft = { category: '5', description: '  Streetlight is not working near the road  ', pin: { lat: 33.6139001, lng: 72.9670001 } }
const payload = { category: 5, description: 'Streetlight is not working near the road', latitude: 33.6139, longitude: 72.967 }
const linked = {
  id: 12, reference_number: 'CS-261229-A1B2C3', category: 'Streetlights', status: 'LinkedToIncident',
  submitted_at: '2026-12-29T10:15:00+05:00', incident: { id: 9, status: 'Open' }, departments: ['CDA'],
}
const pending = { ...linked, category: 'Other', status: 'PendingAdminReview', departments: [] }

test('contract-ready payload has numeric category ID and rounded pin, no preview fields', () => {
  assert.deepEqual(prepareReportSubmission(draft, options), { error: '', payload })
  for (const bad of [
    { ...draft, category: 'streetlights' }, { ...draft, category: '55' },
    { ...draft, description: 'short' }, { ...draft, pin: null },
    { ...draft, pin: { lat: 100, lng: 72.967 } }, { ...draft, pin: { lat: NaN, lng: 72.967 } },
  ]) assert.equal(prepareReportSubmission(bad, options).payload, null)
  assert.equal(prepareReportSubmission(draft, []).payload, null)
})

test('submission parses linked and pending-review responses without inventing a department', () => {
  assert.deepEqual(parseReportSubmission(linked), linked)
  assert.deepEqual(parseReportSubmission(pending), pending)
  for (const bad of [
    null, { ...linked, id: '12' }, { ...linked, reference_number: '' },
    { ...linked, submitted_at: 'bad date' }, { ...linked, incident: null },
    { ...linked, departments: [] }, { ...pending, departments: ['CDA'] },
    { ...pending, incident: { id: 9, status: 'Resolved' } },
  ]) assert.throws(() => parseReportSubmission(bad), /Invalid report submission response/)
})

test('mock transport verifies exact POST and both response paths; no live backend writes', async () => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { value: {
    getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: key => storage.delete(key),
  }, configurable: true })
  globalThis.window = new EventTarget()
  globalThis.window.localStorage = { removeItem() {} }
  setSession('demo-access', 'demo-refresh')
  const adapter = api.defaults.adapter
  let calls = 0
  try {
    api.defaults.adapter = async config => {
      calls++
      assert.equal(config.url, '/reports/')
      assert.equal(config.method, 'post')
      assert.equal(config.headers.Authorization, 'Bearer demo-access')
      assert.equal(config.timeout, 15000)
      const sent = JSON.parse(config.data)
      assert.deepEqual(sent, calls === 1 ? payload : { ...payload, category: 8 })
      return { data: calls === 1 ? linked : pending, config, status: 201 }
    }
    assert.deepEqual(await submitReport(payload), linked)
    assert.deepEqual(await submitReport({ ...payload, category: 8 }), pending)
    assert.equal(calls, 2)

    api.defaults.adapter = async () => { calls++; throw new AxiosError('Network Error', 'ERR_NETWORK') }
    await assert.rejects(submitReport(payload), UnknownReportOutcomeError)
    assert.equal(calls, 3, 'ambiguous failure is not retried')

    api.defaults.adapter = async config => ({ data: {}, config, status: 201 })
    await assert.rejects(submitReport(payload), UnknownReportOutcomeError)

    api.defaults.adapter = async config => {
      const response = { data: { description: ['Invalid description'] }, config, status: 400, statusText: 'Bad request', headers: {} }
      throw new AxiosError('Bad request', 'ERR_BAD_REQUEST', config, undefined, response)
    }
    await assert.rejects(submitReport(payload), error => error.response?.status === 400)
  } finally { api.defaults.adapter = adapter }
})

test('one in-flight request per form, including rapid duplicate clicks', async () => {
  let release
  let calls = 0
  const send = createReportSubmitter(() => {
    calls++
    return new Promise(resolve => { release = resolve })
  })
  const first = send(payload)
  await assert.rejects(send(payload), ReportSubmissionInProgressError)
  assert.equal(calls, 1)
  release(linked)
  assert.deepEqual(await first, linked)
  const second = send(payload)
  release(linked)
  assert.deepEqual(await second, linked)
  assert.equal(calls, 2)
})

const listItem = { id: 12, reference_number: linked.reference_number, category: 'Streetlights', status: 'LinkedToIncident',
  incident_status: 'Resolved', submitted_at: linked.submitted_at }
const pendingItem = { ...listItem, id: 13, reference_number: 'CS-261229-D4E5F6', category: 'Other', status: 'PendingAdminReview', incident_status: 'Open' }
const page = { count: 42, next: 'http://localhost:8000/api/reports/?page=2', previous: null, results: [listItem, pendingItem] }
const history = [
  { entity: 'Report', department: null, from_status: null, to_status: 'Submitted', note: null, changed_at: linked.submitted_at },
  { entity: 'Report', department: null, from_status: 'Submitted', to_status: 'LinkedToIncident', note: null, changed_at: linked.submitted_at },
  { entity: 'Task', department: 'CDA', from_status: 'InProgress', to_status: 'Resolved', note: 'Lamp replaced', changed_at: '2026-12-29T15:00:00+05:00' },
]
const detail = { id: 12, reference_number: listItem.reference_number, category: listItem.category,
  description: payload.description, latitude: payload.latitude, longitude: payload.longitude, status: 'LinkedToIncident',
  submitted_at: linked.submitted_at, incident: { id: 9, status: 'Resolved' },
  tasks: [{ department: 'CDA', status: 'Resolved', work_note: 'Lamp replaced' }],
  is_confirmed: false, can_respond: true, history }
const pendingDetail = { ...detail, id: 13, category: 'Other', reference_number: pendingItem.reference_number,
  status: 'PendingAdminReview', incident: { id: 10, status: 'Open' }, tasks: [], can_respond: false,
  history: [history[0], { ...history[1], to_status: 'PendingAdminReview' }, { entity: 'Incident', department: null, from_status: null, to_status: 'Open', note: null, changed_at: linked.submitted_at }] }

test('report list parser preserves pagination, strips unused fields and keeps pending review primary', () => {
  assert.deepEqual(parseReportPage({ ...page, results: [{ ...listItem, description: 'not a list field' }, pendingItem] }), page)
  assert.deepEqual(parseReportPage({ count: 0, next: null, previous: null, results: [] }), { count: 0, next: null, previous: null, results: [] })
  assert.equal(reportDisplayStatus(pendingItem.status, pendingItem.incident_status), 'Pending Admin Review')
  assert.equal(reportDisplayStatus(listItem.status, listItem.incident_status), 'Resolved')
  assert.equal(reportDisplayStatus('LinkedToIncident', 'InProgress'), 'In Progress')
})
test('report page rejects invalid pagination, unknown status and duplicate records', () => {
  for (const value of [
    { ...page, count: -1 }, { ...page, count: 1 }, { ...page, next: 2 },
    { ...page, results: [listItem, listItem] }, { ...page, results: [{ ...listItem, status: 'Done' }] },
    { ...page, results: [{ ...pendingItem, incident_status: 'Resolved' }] },
    { ...page, results: [{ ...listItem, id: 0 }] }, { ...page, results: [{ ...listItem, submitted_at: 'invalid' }] },
  ]) assert.throws(() => parseReportPage(value))
})
test('report detail exposes only approved fields, preserves history tie order and work notes', () => {
  const parsed = parseReportDetail({ ...detail, citizen: 'not returned by the agreed contract',
    tasks: [{ ...detail.tasks[0], officer: 'not returned' }], history: history.map(x => ({ ...x, changed_by: 'not returned' })) })
  assert.deepEqual(parsed, detail)
  const timeline = reportTimeline(parsed)
  assert.equal(timeline[0].label, 'Report: Submitted')
  assert.equal(timeline[1].label, 'Report: Submitted → Linked to incident')
  assert.equal(timeline[2].note, 'Lamp replaced')
  assert.equal(timeline[0].time, timeline[1].time)
  assert.equal(parseReportDetail({ ...detail, tasks: [{ department: 'CDA', status: 'Assigned', work_note: null }], can_respond: false }).tasks[0].work_note, null)
})
test('pending review has no departmental task or response action and report-only timeline', () => {
  assert.deepEqual(parseReportDetail(pendingDetail), pendingDetail)
  assert.deepEqual(reportTimeline(pendingDetail).map(x => x.label), ['Report: Submitted', 'Report: Submitted → Pending Admin Review'])
  for (const value of [
    { ...pendingDetail, tasks: detail.tasks }, { ...pendingDetail, can_respond: true },
    { ...pendingDetail, incident: { id: 10, status: 'InProgress' } },
    { ...detail, can_respond: true, is_confirmed: true }, { ...detail, incident: { id: 9, status: 'Open' } },
    { ...detail, latitude: '33.613900' }, { ...detail, longitude: 181 },
    { ...detail, history: [...history].reverse() }, { ...detail, history: [{ ...history[0], to_status: 'Imaginary' }] },
    { ...detail, history: [{ ...history[2], department: null }] },
    { ...detail, tasks: [{ department: 'CDA', status: 'Resolved' }] },
  ]) assert.throws(() => parseReportDetail(value))
})
test('authenticated report reads use fixed endpoints, numeric pagination, cancellation and no mock fallback', async () => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { value: {
    getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key),
  }, configurable: true })
  globalThis.window = new EventTarget()
  globalThis.window.localStorage = { removeItem() {} }
  setSession('demo-access', 'demo-refresh')
  const adapter = api.defaults.adapter
  const controller = new AbortController()
  let calls = 0
  try {
    api.defaults.adapter = async config => {
      calls++
      assert.equal(config.method, 'get')
      assert.equal(config.timeout, 10000)
      assert.equal(config.signal, controller.signal)
      assert.equal(config.headers.Authorization, 'Bearer demo-access')
      if (calls === 1) {
        assert.equal(config.url, '/reports/')
        assert.deepEqual(config.params, { page: 2 })
        return { data: page, config, status: 200 }
      }
      assert.equal(config.url, '/reports/12/')
      return { data: detail, config, status: 200 }
    }
    assert.deepEqual(await getMyReports(2, controller.signal), page)
    assert.deepEqual(await getReport(12, controller.signal), detail)
    await assert.rejects(getMyReports(0), /page number/)
    await assert.rejects(getReport('12'), /report id/)
    assert.equal(calls, 2)
    api.defaults.adapter = async config => ({ data: pendingDetail, config, status: 200 })
    await assert.rejects(getReport(12), /Unexpected report id/)
    api.defaults.adapter = async config => { throw new AxiosError('Denied', 'ERR_BAD_REQUEST', config, undefined, { status: 403, data: {}, config, statusText: 'Forbidden', headers: {} }) }
    await assert.rejects(getMyReports(), error => reportReadError(error).includes('permission'))
    api.defaults.adapter = async () => { throw new AxiosError('Network Error', 'ERR_NETWORK') }
    await assert.rejects(getReport(12), error => reportReadError(error).includes('Check your connection'))
    assert.equal(REPORT_TRACKING_API_READY, true, 'T-05 is merged; protected report reads are enabled')
  } finally { api.defaults.adapter = adapter }
})

test('submission messages distinguish definitive rejections from an unknown persisted outcome', () => {
  const bad = (status, data = {}) => new AxiosError('private server exception', 'ERR_BAD_REQUEST', {}, undefined, { status, data })
  assert.match(reportSubmissionError(bad(400, { category: ['bad'], description: ['bad'], private_field: ['secret'] })), /Category, Description/)
  assert.doesNotMatch(reportSubmissionError(bad(400, { category: ['secret data'] })), /secret/)
  assert.match(reportSubmissionError(bad(403)), /permission/)
  assert.match(reportSubmissionError(bad(401)), /sign in again/)
  assert.match(reportSubmissionError(bad(429)), /wait/)
  const unknown = reportSubmissionError(new UnknownReportOutcomeError())
  assert.match(unknown, /may already be saved/)
  assert.equal(unknown, 'We could not confirm that your report was saved. It may already be saved. Wait one minute and check My reports before submitting again. If it is not there, open the report form again and submit it.')
  assert.doesNotMatch(unknown, /administrator/)
})

test('T-07 validates all three response paths and rejects inconsistent or non-boolean results', () => {
  const closed = { incident_status: 'Closed', report_status: 'Closed' }
  const partial = { incident_status: 'Resolved', report_status: 'LinkedToIncident' }
  const reopened = { incident_status: 'Reopened', report_status: 'LinkedToIncident' }
  assert.deepEqual(parseResolutionResult({ ...closed, extra: 'ignored' }, true), closed)
  assert.deepEqual(parseResolutionResult(partial, true), partial)
  assert.deepEqual(parseResolutionResult(reopened, false), reopened)
  for (const [data, answer] of [[closed, false], [reopened, true], [partial, false],
    [{ ...closed, report_status: 'LinkedToIncident' }, true], [{}, true], [null, false], [closed, 'true']])
    assert.throws(() => parseResolutionResult(data, answer))
})

test('T-07 POST uses incident ID and exact boolean, no retry on ambiguous response', async () => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { value: { getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key) }, configurable: true })
  globalThis.window = new EventTarget()
  globalThis.window.localStorage = { removeItem() {} }
  setSession('demo-access', 'demo-refresh')
  const adapter = api.defaults.adapter
  let calls = 0
  try {
    api.defaults.adapter = async config => {
      calls++
      assert.equal(config.url, '/incidents/9/respond/')
      assert.equal(config.method, 'post')
      assert.equal(config.timeout, 15000)
      assert.equal(config.headers.Authorization, 'Bearer demo-access')
      assert.deepEqual(JSON.parse(config.data), { resolved: calls === 1 })
      return { data: calls === 1 ? { incident_status: 'Closed', report_status: 'Closed' } :
        { incident_status: 'Reopened', report_status: 'LinkedToIncident' }, status: 200, config }
    }
    assert.equal((await respondToResolution(9, true)).incident_status, 'Closed')
    assert.equal((await respondToResolution(9, false)).incident_status, 'Reopened')
    await assert.rejects(respondToResolution(0, true))
    await assert.rejects(respondToResolution(9, 'false'))
    assert.equal(calls, 2)
    api.defaults.adapter = async () => { calls++; throw new AxiosError('Network Error', 'ERR_NETWORK') }
    await assert.rejects(respondToResolution(9, true), ResolutionUnknownError)
    assert.equal(calls, 3)
    api.defaults.adapter = async config => ({ data: { incident_status: 'Closed', report_status: 'Closed' }, config, status: 200 })
    await assert.rejects(respondToResolution(9, false), ResolutionUnknownError)
    for (const status of [400, 403, 404, 429]) {
      api.defaults.adapter = async config => { throw new AxiosError('Rejected', 'ERR_BAD_REQUEST', config, undefined, { status, data: {}, config, statusText: 'Rejected', headers: {} }) }
      await assert.rejects(respondToResolution(9, false), error => resolutionError(error).inaccessible === [403, 404].includes(status))
    }
    assert.match(resolutionError(new ResolutionUnknownError()).message, /may already be saved/)
  } finally { api.defaults.adapter = adapter }
})

test('T-07 one answer in flight prevents a second click', async () => {
  let release, calls = 0
  const send = createResolutionSubmitter(() => { calls++; return new Promise(resolve => { release = resolve }) })
  const first = send(9, false)
  await assert.rejects(send(9, true), ResolutionInProgressError)
  assert.equal(calls, 1)
  const result = { incident_status: 'Reopened', report_status: 'LinkedToIncident' }
  release(result)
  assert.deepEqual(await first, result)
})


test('T-07 success and stale-state 400 reload the report exactly once, without another POST', async () => {
  const closed = { ...detail, status: 'Closed', incident: { id: 9, status: 'Closed' }, is_confirmed: true, can_respond: false }
  const bad = new AxiosError('Rejected', 'ERR_BAD_REQUEST', {}, undefined, { status: 400, data: { detail: 'Only resolved incidents can be answered.' } })
  for (const rejection of [null, bad]) {
    const calls = []
    const signal = new AbortController().signal
    const result = await submitResolutionAndReload(12, 9, true, signal, async (incident, resolved) => {
      calls.push(['POST', incident, resolved])
      if (rejection) throw rejection
      return { incident_status: 'Closed', report_status: 'Closed' }
    }, async (id, readSignal) => { calls.push(['GET', id]); assert.equal(readSignal, signal); return closed })
    assert.deepEqual(calls, [['POST', 9, true], ['GET', 12]])
    assert.equal(result.data, closed)
    assert.equal(result.blocked, false)
    assert.equal(result.failed, Boolean(rejection))
    assert.match(result.message, rejection ? /Only resolved incidents can be answered/ : /answer has been saved/)
  }
})

test('T-07 lost reply reloads once and keeps an eligible answer locked until explicit refresh', async () => {
  for (const canRespond of [true, false]) {
    const updated = canRespond ? detail : { ...detail, incident: { id: 9, status: 'Reopened' }, can_respond: false }
    const calls = []
    const result = await submitResolutionAndReload(12, 9, false, undefined,
      async () => { calls.push('POST'); throw new ResolutionUnknownError() },
      async () => { calls.push('GET'); return updated })
    assert.deepEqual(calls, ['POST', 'GET'])
    assert.equal(result.data, updated)
    assert.equal(result.blocked, canRespond)
    assert.equal(result.failed, true)
    assert.match(result.message, /may already be saved/)
  }
})

test('T-07 failed reload distinguishes saved and uncertain answers; permission denial hides the record', async () => {
  for (const uncertain of [false, true]) {
    for (const inaccessible of [false, true]) {
      const calls = []
      const result = await submitResolutionAndReload(12, 9, true, undefined, async () => {
        calls.push('POST')
        if (uncertain) throw new ResolutionUnknownError()
        return { incident_status: 'Closed', report_status: 'Closed' }
      }, async () => {
        calls.push('GET')
        throw inaccessible ? new AxiosError('Forbidden', 'ERR_BAD_REQUEST', {}, undefined, { status: 403, data: {} }) : new Error('Offline')
      })
      assert.deepEqual(calls, ['POST', 'GET'])
      assert.equal(result.data, null)
      assert.equal(result.inaccessible, inaccessible)
      assert.equal(result.blocked, true)
      assert.match(result.message, uncertain ? /may already be saved/ : /answer was saved/)
      assert.match(result.message, /could not refresh/)
    }
  }
})

test('T-07 definitive permission denial and navigation cancellation never trigger another request', async () => {
  const denied = new AxiosError('Forbidden', 'ERR_BAD_REQUEST', {}, undefined, { status: 403, data: {} })
  let reads = 0
  const read = async () => { reads++; return detail }
  const result = await submitResolutionAndReload(12, 9, true, undefined, async () => { throw denied }, read)
  assert.equal(result.inaccessible, true)
  const controller = new AbortController()
  assert.equal(await submitResolutionAndReload(12, 9, true, controller.signal, async () => {
    controller.abort()
    throw new ResolutionUnknownError()
  }, read), null)
  assert.equal(reads, 0)
})
