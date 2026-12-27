import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { roleHome } from '../auth/roleHome'
import { api } from '../api/client'
import MapView, { type LatLng } from '../components/MapView'

// Foundation check page: shows whether the frontend can reach the API (WBS 3.5)
// and whether the map works (WBS 3.4). It is replaced by the real home page later.
export default function HomePage() {
  const auth = useAuth()
  const [apiStatus, setApiStatus] = useState<'checking' | 'connected' | 'failed'>('checking')
  const [pin, setPin] = useState<LatLng | null>(null)

  useEffect(() => {
    api
      .get('/health/')
      .then(() => setApiStatus('connected'))
      .catch(() => setApiStatus('failed'))
  }, [])

  const statusText = {
    checking: 'Checking the API…',
    connected: 'API connected',
    failed: 'API not reachable. Is the backend running on port 8000?',
  }[apiStatus]

  const statusColour = {
    checking: 'bg-gray-100 text-gray-700',
    connected: 'bg-green-100 text-green-800',
    failed: 'bg-red-100 text-red-800',
  }[apiStatus]

  return (
    <main className="mx-auto max-w-4xl p-6">
      <h1 className="text-3xl font-bold">CivSync</h1>
      <p className="mt-1 text-gray-600">Smart Civic Complaint and Incident Coordination System</p>

      <p className={`mt-6 inline-block rounded px-3 py-2 font-medium ${statusColour}`}>{statusText}</p>

      <nav aria-label="Account" className="mt-5 flex flex-wrap gap-3">
        <Link to={auth.user ? roleHome[auth.user.role] : "/login"} className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white hover:bg-teal-900">{auth.user ? "Open my portal" : "Sign in"}</Link>
        <Link to="/register" className="rounded-lg border border-teal-800 px-4 py-2 font-semibold text-teal-800 hover:bg-teal-50">Create account</Link>
      {import.meta.env.DEV && <Link to="/preview/report" className="rounded-lg border border-amber-500 px-4 py-2 font-semibold text-amber-900">MVP UI preview</Link>}
      </nav>
      <h2 className="mt-8 text-xl font-semibold">Map check</h2>
      <p className="mb-2 text-gray-600">
        Click on the map to place a pin.
        {pin && ` Selected: ${pin.lat.toFixed(5)}, ${pin.lng.toFixed(5)}`}
      </p>
      <MapView pin={pin} onPick={setPin} />
    </main>
  )
}
