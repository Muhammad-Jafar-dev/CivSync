import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import MapView from '../../components/MapView'
import type { LatLng } from '../../components/MapView'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, validateDraft } from '../../preview/workflow'
import { getCategories, type Category } from '../../api/categories'
import { selectedCategoryId } from '../../validation/report'
import { createReportSubmitter, prepareReportSubmission, reportSubmissionError, UnknownReportOutcomeError, type ReportSubmissionResponse } from '../../api/reports'
import { requestDeviceLocation, type DeviceLocation } from '../../validation/geolocation'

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
  const [deviceLocation, setDeviceLocation] = useState<DeviceLocation | null>(null)
  const [locating, setLocating] = useState(false)
  const [locationError, setLocationError] = useState('')
  const locationRequest = useRef(0)
  useEffect(() => () => { locationRequest.current += 1 }, [])
  const [error, setError] = useState('')
  const [submissionState, setSubmissionState] = useState<'idle' | 'submitting' | 'success' | 'unknown'>('idle')
  const submissionStateRef = useRef<'idle' | 'submitting' | 'success' | 'unknown'>('idle')
  const [receipt, setReceipt] = useState<ReportSubmissionResponse | null>(null)
  const submitter = useRef(createReportSubmitter())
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

  const locked = !isPreview && submissionState !== 'idle'

  function updateSubmissionState(value: typeof submissionState) {
    submissionStateRef.current = value
    setSubmissionState(value)
  }

  async function findCurrentLocation() {
    if (locating || submissionStateRef.current !== 'idle') return
    const current = ++locationRequest.current
    setLocating(true)
    setLocationError('')
    setDeviceLocation(null)
    const result = await requestDeviceLocation(navigator.geolocation)
    if (current !== locationRequest.current) return
    setLocating(false)
    if (result.ok) setDeviceLocation(result.location)
    else setLocationError(result.message)
  }

  function choosePin(point: LatLng) {
    if (submissionStateRef.current !== 'idle') return
    setPin(point)
    setError('')
  }

  function reloadCategories() {
    if (submissionStateRef.current !== 'idle') return
    setError('')
    setLive({ status: 'loading' })
    setRequest(value => value + 1)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submissionStateRef.current !== 'idle') return
    setError('')
    const draft = { category, description: description.trim(), pin }
    if (preview) {
      const validation = validateDraft(draft)
      setError(validation)
      if (validation) return
      const reference = preview.create(draft)
      navigate('/preview/reports/detail?ref=' + reference)
    } else {
      if (categoryUnavailable) {
        setError('Load available categories before submitting your report.')
        return
      }
      const submission = prepareReportSubmission(draft, liveOptions)
      setError(submission.error)
      if (!submission.payload) return
      // The selected issue pin and real category ID are submitted once through the authenticated API.
      updateSubmissionState('submitting')
      locationRequest.current += 1
      setLocating(false)
      try {
        const result = await submitter.current(submission.payload)
        setReceipt(result)
        updateSubmissionState('success')
      } catch (failure) {
        setError(reportSubmissionError(failure))
        // A timeout or unexpected response may have happened after the server saved the report.
        // Lock this draft rather than encourage a duplicate submission.
        updateSubmissionState(failure instanceof UnknownReportOutcomeError ? 'unknown' : 'idle')
      }
    }
  }

  function newReport() {
    if (submissionStateRef.current !== 'success') return
    setReceipt(null)
    setCategory('')
    setDescription('')
    setPin(null)
    setDeviceLocation(null)
    setLocationError('')
    setError('')
    updateSubmissionState('idle')
  }

  return <WorkflowLayout title="Report a civic issue" description="Select a category, describe the issue and place a pin on the map.">
    <form onChange={() => { if (submissionStateRef.current === 'idle') setError('') }} onSubmit={handleSubmit} aria-busy={submissionState === 'submitting'} className="grid gap-6 lg:grid-cols-2">
      <section className="min-w-0 space-y-4 rounded-xl border border-slate-200 bg-white p-6">
        <label className="block text-sm font-semibold">Category
          <select className="mt-2 w-full max-w-full rounded-lg border border-slate-300 p-3 disabled:bg-slate-100" value={category} onChange={(e) => setCategory(e.target.value)} required disabled={categoryUnavailable || locked} aria-busy={!isPreview && live.status === 'loading'}>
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
            {live.status !== 'loading' && <button type="button" onClick={reloadCategories} disabled={locked} className="rounded border border-slate-300 px-3 py-2 font-semibold text-teal-800">{live.status === 'error' ? 'Retry categories' : 'Refresh categories'}</button>}
            {liveOptions.find(option => String(option.id) === category)?.description && <p>{liveOptions.find(option => String(option.id) === category)?.description}</p>}
          </div>}
        <label className="block text-sm font-semibold">Description
          <textarea className="mt-2 w-full rounded-lg border border-slate-300 p-3" value={description} onChange={(e) => setDescription(e.target.value)} required disabled={locked} minLength={10} maxLength={1000} rows={5} placeholder="Describe the civic issue clearly." />
        </label>
        <p className="text-right text-xs text-slate-500">{description.length}/1000 characters</p>
        {error && <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {receipt && <section role="status" aria-label="Report submission receipt" className="space-y-2 rounded-lg border border-teal-200 bg-teal-50 p-4 text-sm text-teal-950">
          <h2 className="text-lg font-bold">Report submitted successfully</h2>
          <p>Reference number: <strong className="select-all">{receipt.reference_number}</strong></p>
          <p>Category: {receipt.category}</p>
          <p>Status: <strong>{receipt.status === 'PendingAdminReview' ? 'Pending Admin Review' : 'Linked to incident'}</strong></p>
          {receipt.status === 'PendingAdminReview'
            ? <p>Your report is waiting for administrator review because no department could be assigned automatically.</p>
            : <p>Assigned department{receipt.departments.length === 1 ? '' : 's'}: {receipt.departments.join(', ')}</p>}
          <p>Keep your reference number. <Link to="/citizen/reports" className="font-semibold underline">My reports</Link> shows your saved complaints and their status.</p>
          <button type="button" onClick={newReport} className="rounded border border-teal-800 px-3 py-2 font-semibold">Submit another report</button>
        </section>}
        {submissionState !== 'success' && <button className="w-full rounded-lg bg-teal-800 p-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" type="submit" disabled={categoryUnavailable || locked}>{preview ? 'Create simulated report' : submissionState === 'submitting' ? 'Submitting report...' : submissionState === 'unknown' ? 'Submission status unknown' : 'Submit report'}</button>}
        <p className="text-xs text-slate-500">Photographs and related-report search are stretch features.</p>
      </section>
      <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-bold">Issue location</h2>
        <p className="mb-4 text-sm text-slate-600">Click on the map to set the issue pin. Or find your approximate current location first.</p>
        <div className="mb-3 space-y-2">
          <button type="button" onClick={findCurrentLocation} disabled={locating || locked} aria-busy={locating}
            className="rounded border border-teal-800 px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50">
            {locating ? 'Finding your location...' : 'Use My Current Location'}
          </button>
          {locationError && <p role="alert" className="text-sm text-red-800">{locationError}</p>}
          {deviceLocation && <div className="space-y-2 rounded-lg bg-blue-50 p-3 text-sm text-blue-900">
            <p role="status">Current location found (approximate, accuracy ±{Math.ceil(deviceLocation.accuracy)} m). Your issue pin has not changed.</p>
            <button type="button" className="rounded border border-blue-700 px-3 py-2 font-semibold"
              disabled={locked} onClick={() => choosePin(deviceLocation.point)}>Set issue pin here</button>
          </div>}
        </div>
        {isPreview && <button type="button" className="mb-3 rounded border border-teal-800 px-3 py-2 text-sm font-semibold text-teal-800"
          onClick={() => { setPin({ lat: 33.627, lng: 72.98 }); setError('') }}>
          Use Golra Mor demo pin
        </button>}
        <MapView pin={pin} onPick={locked ? undefined : choosePin} deviceLocation={deviceLocation} height="360px" />
        <p className="mt-3 text-sm" role="status">{pin ? 'Selected: ' + pin.lat.toFixed(6) + ', ' + pin.lng.toFixed(6) : 'No location selected.'}</p>
      </section>
    </form>
  </WorkflowLayout>
}
