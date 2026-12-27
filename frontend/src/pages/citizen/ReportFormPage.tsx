import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import MapView from '../../components/MapView'
import type { LatLng } from '../../components/MapView'
import WorkflowLayout from '../../components/WorkflowLayout'
import { useWorkflowPreview } from '../../preview/WorkflowPreviewContext'
import { categories, validateDraft } from '../../preview/workflow'

export default function ReportFormPage() {
  const [category, setCategory] = useState('')
  const [description, setDescription] = useState('')
  const [pin, setPin] = useState<LatLng | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const preview = useWorkflowPreview()
  const navigate = useNavigate()
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    const draft = { category, description: description.trim(), pin }
    const validation = validateDraft(draft)
    setError(validation)
    if (validation) return
    if (preview) {
      const reference = preview.create(draft)
      navigate('/preview/reports/detail?ref=' + reference)
    } else {
      setMessage('Draft is valid. The report API is not connected; nothing has been submitted.')
    }
  }
  return <WorkflowLayout title="Report a civic issue" description="Select a category, describe the issue and place a pin on the map.">
    <form onChange={() => { setError(''); setMessage('') }} onSubmit={handleSubmit} className="grid gap-6 lg:grid-cols-2">
      <section className="min-w-0 space-y-4 rounded-xl border border-slate-200 bg-white p-6">
        <label className="block text-sm font-semibold">Category
          <select className="mt-2 w-full max-w-full rounded-lg border border-slate-300 p-3" value={category} onChange={(e) => setCategory(e.target.value)} required>
            <option value="">Choose a category</option>
            {categories.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
          </select>
        </label>
        <p className="text-xs text-slate-500">Demo configuration categories; live category API is pending.</p>
        <label className="block text-sm font-semibold">Description
          <textarea className="mt-2 w-full rounded-lg border border-slate-300 p-3" value={description} onChange={(e) => setDescription(e.target.value)} required minLength={10} maxLength={1000} rows={5} placeholder="Describe the civic issue clearly." />
        </label>
        <p className="text-right text-xs text-slate-500">{description.length}/1000 characters</p>
        {error && <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {message && <p role="status" className="rounded bg-teal-50 p-3 text-sm text-teal-900">{message}</p>}
        <button className="w-full rounded-lg bg-teal-800 p-3 font-semibold text-white" type="submit">{preview ? 'Create simulated report' : 'Validate draft'}</button>
        <p className="text-xs text-slate-500">Photographs and related-report search are stretch features.</p>
      </section>
      <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-bold">Issue location</h2>
        <p className="mb-4 text-sm text-slate-600">Click on the map to set the pin. Use zoom to find the location.</p>
        <button type="button" className="mb-3 rounded border border-teal-800 px-3 py-2 text-sm font-semibold text-teal-800"
          onClick={() => { setPin({ lat: 33.627, lng: 72.98 }); setError(''); setMessage('') }}>
          Use Golra Mor demo pin
        </button>
        <MapView pin={pin} onPick={point => { setPin(point); setError(''); setMessage('') }} height="360px" />
        <p className="mt-3 text-sm" role="status">{pin ? 'Selected: ' + pin.lat.toFixed(6) + ', ' + pin.lng.toFixed(6) : 'No location selected.'}</p>
      </section>
    </form>
  </WorkflowLayout>
}
