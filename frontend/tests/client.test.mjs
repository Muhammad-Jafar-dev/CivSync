import test from 'node:test'
import assert from 'node:assert/strict'
import { AxiosError } from 'axios'
import { api, setSession, getAccessToken, clearSession, hasSession } from '../src/api/client.ts'

const storage = new Map()
Object.defineProperty(globalThis, 'sessionStorage', { value: {
  getItem: key => storage.get(key) ?? null,
  setItem: (key, value) => storage.set(key, value),
  removeItem: key => storage.delete(key),
} })
globalThis.window = new EventTarget()

function unauthorized(config) {
  throw new AxiosError('Unauthorized', '401', config, null, { status: 401, config })
}

test('two requests share a refresh and retry with the new access token', async () => {
  setSession('old', 'refresh')
  let calls = 0
  api.defaults.adapter = async config => {
    if (config.url === '/auth/refresh/') {
      calls++
      assert.equal(config.headers.Authorization, undefined)
      return { data: { access: 'new' }, config }
    }
    if (config.headers.Authorization === 'Bearer old') unauthorized(config)
    assert.equal(config.headers.Authorization, 'Bearer new')
    return { data: {}, config }
  }
  await Promise.all([api.get('/auth/me/'), api.get('/auth/me/')])
  assert.equal(calls, 1)
})

test('a second 401 ends the session without looping', async () => {
  setSession('old', 'refresh')
  let calls = 0
  api.defaults.adapter = async config => {
    assert.ok(++calls <= 3)
    if (config.url === '/auth/refresh/') return { data: { access: 'new' }, config }
    unauthorized(config)
  }
  await assert.rejects(api.get('/auth/me/'))
  assert.equal(calls, 3)
  assert.equal(hasSession(), false)
})

test('a late 401 cannot retry as another user', async () => {
  setSession('first', 'refresh')
  let calls = 0
  api.defaults.adapter = async config => {
    calls++
    clearSession()
    setSession('second', 'other')
    unauthorized(config)
  }
  await assert.rejects(api.get('/auth/me/'))
  assert.equal(calls, 1)
  assert.equal(getAccessToken(), 'second')
})
