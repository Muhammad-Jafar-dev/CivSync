import { Link } from 'react-router-dom'
import PortalLayout from '../../components/PortalLayout'

export default function OfficerHomePage() {
  return <PortalLayout title="Department officer portal" description="Manage tasks assigned to your department.">
    <Link to="/officer/tasks" className="block rounded-xl border border-slate-200 bg-white p-6 hover:border-teal-700">
      <h2 className="font-bold">Assigned tasks</h2><p className="mt-2 text-sm text-slate-600">View work, accept assignments and update task status.</p>
    </Link>
  </PortalLayout>
}
