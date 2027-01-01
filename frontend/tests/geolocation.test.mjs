import test from 'node:test'
import assert from 'node:assert/strict'
import { GEOLOCATION_OPTIONS, requestDeviceLocation, validDeviceLocation } from '../src/validation/geolocation.ts'

test('valid approximate device fix has numeric coordinates and accuracy', () => {
  const expected = { point: { lat: 33.6139, lng: 72.967 }, accuracy: 500 }
  assert.deepEqual(validDeviceLocation(33.6139, 72.967, 500), expected)
  assert.deepEqual(validDeviceLocation(-90, 180, 0), { point: { lat: -90, lng: 180 }, accuracy: 0 })
  for (const fix of [[91, 0, 1], [0, 181, 1], [NaN, 0, 1], [0, 0, Infinity], [0, 0, -1]]) {
    assert.equal(validDeviceLocation(...fix), null)
  }
})

test('request uses a fresh fix, finite timeout and does not choose an issue pin', async () => {
  const original = { lat: 33.62, lng: 72.99 }
  const result = await requestDeviceLocation({ getCurrentPosition(success, _error, options) {
    assert.deepEqual(options, GEOLOCATION_OPTIONS)
    assert.equal(options.timeout, 12000)
    success({ coords: { latitude: 33.6139, longitude: 72.967, accuracy: 500 } })
  } })
  assert.deepEqual(result, { ok: true, location: { point: { lat: 33.6139, lng: 72.967 }, accuracy: 500 } })
  assert.deepEqual(original, { lat: 33.62, lng: 72.99 })
})

test('unsupported, denied, unavailable, timeout and invalid fixes fail safely', async () => {
  assert.match((await requestDeviceLocation()).message, /does not support/)
  for (const [code, expected] of [[1, /denied/], [2, /unavailable/], [3, /timed out/]]) {
    const result = await requestDeviceLocation({ getCurrentPosition(_success, error) { error({ code }) } })
    assert.equal(result.ok, false)
    assert.match(result.message, expected)
  }
  const invalid = await requestDeviceLocation({ getCurrentPosition(success) {
    success({ coords: { latitude: 100, longitude: 0, accuracy: 1 } })
  } })
  assert.equal(invalid.ok, false)
  const thrown = await requestDeviceLocation({ getCurrentPosition() { throw new Error('Unavailable') } })
  assert.equal(thrown.ok, false)
})
