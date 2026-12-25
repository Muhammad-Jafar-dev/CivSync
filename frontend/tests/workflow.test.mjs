import test from 'node:test'
import assert from 'node:assert/strict'
import { validateDraft, makePreview, advancePreview, confirmPreview } from '../src/preview/workflow.ts'

const draft = { category: 'streetlight', description: 'Streetlight is not working', pin: { lat: 33.627, lng: 72.98 } }
test('report form validates category, 10-1000 character description, and map pin', () => {
  assert.equal(validateDraft(draft), '')
  assert.match(validateDraft({ ...draft, category: '' }), /category/)
  assert.match(validateDraft({ ...draft, description: 'short' }), /10 to 1000/)
  assert.match(validateDraft({ ...draft, description: 'a'.repeat(1001) }), /10 to 1000/)
  assert.match(validateDraft({ ...draft, pin: null }), /location/)
  assert.match(validateDraft({ ...draft, pin: { lat: 999, lng: 0 } }), /location/)
})
test('preview demonstrates allowed sequence and confirmation without backend writes', () => {
  let report = makePreview(draft)
  assert.equal(report.incidentStatus, 'Open')
  assert.equal(confirmPreview(report, true), report)
  report = advancePreview(report)
  assert.equal(report.taskStatus, 'Accepted')
  report = advancePreview(report)
  assert.equal(report.taskStatus, 'InProgress')
  report = advancePreview(report)
  assert.equal(report.incidentStatus, 'Resolved')
  assert.equal(confirmPreview(report, true).reportStatus, 'Closed')
  assert.equal(confirmPreview(report, false).taskStatus, 'Reopened')
})
test('Other category preview never assigns a department task', () => {
  const report = makePreview({ ...draft, category: 'other' })
  assert.equal(report.reportStatus, 'PendingAdminReview')
  assert.equal(report.taskStatus, null)
  assert.equal(advancePreview(report), report)
})
