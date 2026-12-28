import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import MapView from '../../components/MapView'
import type { LatLng } from '../../components/MapView'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, validateDraft } from '../../preview/workflow'
import { getCategories, type Category } from '../../api/categories'
import { selectedCategoryId, validateLiveDraft } from '../../validation/report'

type CategoryLoad =
  | { status: 'loading' | 'error' }
  | { status: 'ready'; options: Category[] }

export default function ReportFormPage() {
  const preview = useWorkflowPreview()
  // Keep selected preview codes and live database IDs in separate form instances.
  return <ReportForm key={preview ? 'preview' : 'live'} />
}

function ReportForm() {
  const [category, setCategory] = useState('')
  const [description, setDescription] = useState('')
  const [pin, setPin] = useState<LatLng | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [live, setLive] = useState<CategoryLoad>({ status: 'loading' })
  const [request, setRequest] = useState(0)
  const preview = useWorkflowPreview()
  const isPreview = Boolean(preview)
  const navigate = useNavigate()

  useEffect(() => {
    if (isPreview) return
    const controller = new AbortController()
    getCategories(controller.signal)
      .then(options => {
        if (controller.signal.aborted) return
        setCategory(value => selectedCategoryId(value, options) === null ? '' : value)
        setLive({ status: 'ready', options })
      })
      .catch(() => {
        if (!controller.signal.aborted) setLive({ status: 'error' })
      })
    return () => controller.abort()
  }, [isPreview, request])

  const liveOptions = live.status === 'ready' ? live.options : []
  const categoryUnavailable = !isPreview && (live.status !== 'ready' || liveOptions.length === 0)

  function reloadCategories() {
    setError('')
    setMessage('')
    setLive({ status: 'loading' })
    setRequest(value => value + 1)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    const draft = { category, description: description.trim(), pin }
    if (preview) {
      const validation = validateDraft(draft)
      setError(validation)
      if (validation) return
      const reference = preview.create(draft)
      navigate('/preview/reports/detail?ref=' + reference)
    } else {
      if (categoryUnavailable) {
        setError('Load available categories before validating your draft.')
        return
      }
      const validation = validateLiveDraft(draft, liveOptions)
      setError(validation.error)
      if (validation.error || validation.categoryId === null) return
      // The verified numeric categoryId is ready for the future report payload.
      setMessage('Draft is valid. The report API is not connected; nothing has been submitted.')
    }
  }

  return <WorkflowLayout title="Report a civic issue" description="Select a category, describe the issue and place a pin on the map.">
    <form onChange={() => { setError(''); setMessage('') }} onSubmit={handleSubmit} className="grid gap-6 lg:grid-cols-2">
      <section className="min-w-0 space-y-4 rounded-xl border border-slate-200 bg-white p-6">
        <label className="block text-sm font-semibold">Category
          <select className="mt-2 w-full max-w-full rounded-lg border border-slate-300 p-3 disabled:bg-slate-100" value={category} onChange={(e) => setCategory(e.target.value)} required disabled={categoryUnavailable} aria-busy={!isPreview && live.status === 'loading'}>
            <option value="">Choose a category</option>
            {isPreview
              ? categories.map(([code, label]) => <option key={code} value={code}>{label}</option>)
              : liveOptions.map(option => <option key={option.id} value={String(option.id)}>{option.name}</option>)}
          </select>
        </label>
        {isPreview
          ? <p className="text-xs text-slate-500">Simulated configuration categories (preview only).</p>
          : <div className="space-y-2 text-xs text-slate-600">
            {live.status === 'loading' && <p role="status">Loading categories...</p>}
            {live.status === 'error' && <p role="alert" className="text-red-800">Unable to load categories. Check the server or try again.</p>}
            {live.status === 'ready' && (liveOptions.length
              ? <p role="status">Categories loaded from the database.</p>
              : <p role="status">No active categories are available. Please try again later.</p>)}
            {live.status !== 'loading' && <button type="button" onClick={reloadCategories} className="rounded border border-slate-300 px-3 py-2 font-semibold text-teal-800">{live.status === 'error' ? 'Retry categories' : 'Refresh categories'}</button>}
            {liveOptions.find(option => String(option.id) === category)?.description && <p>{liveOptions.find(option => String(option.id) === category)?.description}</p>}
          </div>}
        <label className="block text-sm font-semibold">Description
          <textarea className="mt-2 w-full rounded-lg border border-slate-300 p-3" value={description} onChange={(e) => setDescription(e.target.value)} required minLength={10} maxLength={1000} rows={5} placeholder="Describe the civic issue clearly." />
        </label>
        <p className="text-right text-xs text-slate-500">{description.length}/1000 characters</p>
        {error && <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {message && <p role="status" className="rounded bg-teal-50 p-3 text-sm text-teal-900">{message}</p>}
        <button className="w-full rounded-lg bg-teal-800 p-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" type="submit" disabled={categoryUnavailable}>{preview ? 'Create simulated report' : 'Validate draft'}</button>
        <p className="text-xs text-slate-500">Photographs and related-report search are stretch features.</p>
      </section>
      <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-bold">Issue location</h2>
        <p className="mb-4 text-sm text-slate-600">Click on the map to set the pin. Use zoom to find the location.</p>
        {isPreview && <button type="button" className="mb-3 rounded border border-teal-800 px-3 py-2 text-sm font-semibold text-teal-800"
          onClick={() => { setPin({ lat: 33.627, lng: 72.98 }); setError(''); setMessage('') }}>
          Use Golra Mor demo pin
        </button>}
        <MapView pin={pin} onPick={point => { setPin(point); setError(''); setMessage('') }} height="360px" />
        <p className="mt-3 text-sm" role="status">{pin ? 'Selected: ' + pin.lat.toFixed(6) + ', ' + pin.lng.toFixed(6) : 'No location selected.'}</p>
      </section>
    </form>
  </WorkflowLayout>
}
