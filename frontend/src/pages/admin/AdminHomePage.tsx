import PortalLayout from '../../components/PortalLayout'
import { api } from '../../api/client'

export default function AdminHomePage() {
  const adminUrl = new URL('/admin/', new URL(api.defaults.baseURL ?? '/api', window.location.origin)).toString()
  return (
    <PortalLayout title="System administrator" description="Configuration is managed through Django Admin in this MVP.">
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold">System configuration</h2>
        <p className="mt-2 text-sm text-slate-600">Open Django Admin to manage departments, categories, service areas and responsibility rules. Django Admin requires its own login.</p>
        <a href={adminUrl} className="mt-4 inline-block rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white">Open Django Admin</a>
      </div>
    </PortalLayout>
  )
}
