import test from 'node:test'
import assert from 'node:assert/strict'
import { validateDraft, makePreview, advancePreview, confirmPreview, nextTaskAction, citizenStatus, canConfirmPreview } from '../src/preview/workflow.ts'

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
  report = advancePreview(report, 'Repaired the streetlight.')
  assert.equal(report.incidentStatus, 'Resolved')
  assert.equal(report.workNote, 'Repaired the streetlight.')
  assert.equal(confirmPreview(report, true).reportStatus, 'Closed')
  assert.equal(confirmPreview(report, false).taskStatus, 'Reopened')
})
test('Other category preview never assigns a department task', () => {
  const report = makePreview({ ...draft, category: 'other' })
  assert.equal(report.reportStatus, 'PendingAdminReview')
  assert.equal(report.taskStatus, null)
  assert.equal(report.incidentStatus, 'Open')
  assert.equal(citizenStatus(report), 'Pending Admin Review')
  assert.equal(canConfirmPreview(report), false)
  assert.equal(report.history.length, 2)
  assert.match(report.history[1].label, /Pending Admin Review/)
  assert.equal(advancePreview(report), report)
})

test('reopen, resume and close preserve history and prevent further actions', () => {
  const initial = makePreview(draft)
  const resolved = advancePreview(advancePreview(advancePreview(initial)), 'Replaced the broken bulb.')
  const reopened = confirmPreview(resolved, false)
  assert.equal(reopened.incidentStatus, 'Reopened')
  assert.equal(reopened.reference, initial.reference)
  assert.equal(reopened.workNote, 'Replaced the broken bulb.')
  assert.equal(confirmPreview(reopened, true), reopened)
  const resumed = advancePreview(reopened)
  assert.equal(resumed.taskStatus, 'InProgress')
  assert.equal(resumed.incidentStatus, 'InProgress')
  assert.equal(resumed.reference, initial.reference)
  assert.equal(advancePreview(resumed), resumed)
  const resolvedAgain = advancePreview(resumed, 'Repaired the damaged wiring.')
  assert.equal(resolvedAgain.workNote, 'Repaired the damaged wiring.')
  assert.equal(resolvedAgain.reference, initial.reference)
  assert.deepEqual(resolvedAgain.history.filter(x => x.note).map(x => x.note),
    ['Replaced the broken bulb.', 'Repaired the damaged wiring.'])
  const closed = confirmPreview(resolvedAgain, true)
  assert.equal(closed.incidentStatus, 'Closed')
  assert.equal(closed.history.length, initial.history.length + 7)
  assert.equal(advancePreview(closed), closed)
  assert.equal(confirmPreview(closed, false), closed)
  assert.equal(initial.taskStatus, 'Assigned')
})

test('draft limits apply after trimming and reject non-finite or out-of-range pins', () => {
  for (const size of [10, 1000]) assert.equal(validateDraft({ ...draft, description: 'a'.repeat(size) }), '')
  assert.match(validateDraft({ ...draft, description: '   short    ' }), /10 to 1000/)
  for (const lng of [NaN, Infinity, -181]) assert.match(validateDraft({ ...draft, pin: { lat: 0, lng } }), /location/)
  assert.match(validateDraft({ ...draft, category: 'unknown' }), /category/)
})

test('resolve rejects empty and whitespace work notes and permits confirmation only after a valid note', () => {
  const report = advancePreview(advancePreview(makePreview(draft)))
  assert.equal(report.taskStatus, 'InProgress')
  for (const note of ['', '   ', '\n\t']) {
    assert.equal(advancePreview(report, note), report)
    assert.equal(canConfirmPreview(report), false)
    assert.equal(confirmPreview(report, true), report)
  }
  const resolved = advancePreview(report, '  Patched the damaged road surface.  ')
  assert.equal(resolved.workNote, 'Patched the damaged road surface.')
  assert.equal(resolved.history.at(-1).note, resolved.workNote)
  assert.equal(canConfirmPreview(resolved), true)
  assert.equal(canConfirmPreview({ ...resolved, workNote: null }), false)
})

test('resolved and cancelled tasks have no officer action', () => {
  for (const state of ['Resolved', 'Cancelled']) assert.equal(nextTaskAction(state), null)
  const cancelled = { ...makePreview(draft), taskStatus: 'Cancelled' }
  assert.equal(advancePreview(cancelled, 'Should not change'), cancelled)
})

test('MVP allows repeat reopen of the same task; no admin escalation state is added', () => {
  let report = advancePreview(advancePreview(advancePreview(makePreview(draft))), 'First repair.')
  const ref = report.reference
  for (const note of ['Second repair.', 'Third repair.']) {
    report = confirmPreview(report, false)
    assert.equal(report.taskStatus, 'Reopened')
    assert.equal(report.reference, ref)
    report = advancePreview(report)
    report = advancePreview(report, note)
    assert.equal(report.taskStatus, 'Resolved')
    assert.equal(report.workNote, note)
  }
  assert.equal(confirmPreview(report, true).reportStatus, 'Closed')
})

test('preview start and resume record optional notes, preserve staff and resolution with the same task ID', () => {
  let report = advancePreview(makePreview(draft))
  const id = report.taskId
  assert.equal(advancePreview(report, '', { fieldStaffName: 'a'.repeat(101) }), report)
  assert.equal(advancePreview(report, '', { progressNote: 'a'.repeat(1001) }), report)
  report = advancePreview(report, '', { fieldStaffName: '  Team A  ', progressNote: '  Inspect lamp.  ' })
  assert.equal(report.fieldStaffName, 'Team A')
  assert.equal(report.history.at(-1).note, 'Inspect lamp.')
  assert.equal(report.workNote, null)
  assert.equal(advancePreview(report, 'x'.repeat(1001)), report)
  report = advancePreview(report, 'Lamp replaced.')
  report = confirmPreview(report, false)
  report = advancePreview(report, '', { fieldStaffName: '   ', progressNote: 'Check wiring.' })
  assert.equal(report.taskId, id)
  assert.equal(report.fieldStaffName, 'Team A')
  assert.equal(report.workNote, 'Lamp replaced.')
  assert.equal(report.history.at(-1).note, 'Check wiring.')
  assert.equal(makePreview({ ...draft, category: 'other' }).taskId, null)
})
