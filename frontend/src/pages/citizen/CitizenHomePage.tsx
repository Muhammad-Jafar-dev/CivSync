import PortalLayout from '../../components/PortalLayout'

export default function CitizenHomePage() {
  return (
    <PortalLayout title="Citizen portal" description="Report local civic issues and follow their progress.">
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold">Reporting and tracking</h2>
        <p className="mt-2 text-sm text-slate-600">Report submission and your report history will be available when the reporting module is connected.</p>
      </div>
    </PortalLayout>
  )
}
