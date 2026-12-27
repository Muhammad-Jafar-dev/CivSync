import { Link } from 'react-router-dom'
import PortalLayout from '../../components/PortalLayout'

export default function CitizenHomePage() {
  return <PortalLayout title="Citizen portal" description="Report local civic issues and follow their progress.">
    <div className="grid gap-4 md:grid-cols-2">
      <Link to="/citizen/report" className="rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700"><h2 className="font-bold">Report an issue</h2><p className="mt-2 text-sm text-slate-600">Select a category, description and location.</p></Link>
      <Link to="/citizen/reports" className="rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700"><h2 className="font-bold">My reports</h2><p className="mt-2 text-sm text-slate-600">View your report history and progress.</p></Link>
    </div>
  </PortalLayout>
}
