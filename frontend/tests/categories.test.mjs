import test from 'node:test'
import assert from 'node:assert/strict'
import { parseCategoryList, getCategories } from '../src/api/categories.ts'
import { api, setSession } from '../src/api/client.ts'
import { validateLiveDraft, selectedCategoryId } from '../src/validation/report.ts'
import { validateDraft, makePreview } from '../src/preview/workflow.ts'

const options = [
  { id: 19, name: 'Road Damage', description: 'Roads' },
  { id: 3, name: 'Streetlights', description: 'Lights' },
  { id: 11, name: 'Other', description: 'Other issue' },
]
const draft = { category: '3', description: 'Streetlight is broken', pin: { lat: 33.6139, lng: 72.967 } }

test('category response preserves real IDs and server order including Other last', () => {
  assert.deepEqual(parseCategoryList(options), options)
  assert.deepEqual(parseCategoryList([]), [])
})
test('malformed responses and duplicate/invalid IDs fail closed', () => {
  for (const value of [null, {}, { results: options }, [null], [{ ...options[0], id: '19' }],
    [{ ...options[0], id: 0 }], [{ ...options[0], id: 1.5 }], [{ ...options[0], name: '' }],
    [{ ...options[0], description: null }], [options[0], { ...options[1], id: 19 }]]) {
    assert.throws(() => parseCategoryList(value), /Invalid category list response/)
  }
})
test('live category selection uses only an ID from the loaded list', () => {
  assert.deepEqual(validateLiveDraft(draft, options), { error: '', categoryId: 3 })
  assert.equal(selectedCategoryId('11', options), 11)
  for (const category of ['', '03', 'streetlight', '99', 'Other']) {
    assert.match(validateLiveDraft({ ...draft, category }, options).error, /category/)
  }
  assert.match(validateLiveDraft(draft, options.filter(option => option.id !== 3)).error, /category/)
  assert.match(validateLiveDraft(draft, []).error, /category/)
})
test('shared fields are required for live and preview drafts', () => {
  assert.match(validateLiveDraft({ ...draft, description: 'short' }, options).error, /10 to 1000/)
  assert.match(validateLiveDraft({ ...draft, pin: null }, options).error, /location/)
  const preview = { ...draft, category: 'other' }
  assert.equal(validateDraft(preview), '')
  assert.match(validateDraft(draft), /category/)
  assert.equal(makePreview(preview).taskStatus, null)
})
test('getCategories uses the authenticated shared client and exact endpoint', async () => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { value: {
    getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: key => storage.delete(key),
  } })
  globalThis.window = new EventTarget()
  setSession('demo-access', 'demo-refresh')
  const adapter = api.defaults.adapter
  try {
    api.defaults.adapter = async config => {
      assert.equal(config.url, '/configuration/categories/')
      assert.equal(config.method, 'get')
      assert.equal(config.headers.Authorization, 'Bearer demo-access')
      return { data: options, config, status: 200 }
    }
    assert.deepEqual(await getCategories(), options)
  } finally { api.defaults.adapter = adapter }
})
