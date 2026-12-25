import PortalLayout from '../../components/PortalLayout'

export default function OfficerHomePage() {
  return (
    <PortalLayout title="Department officer portal" description="Manage tasks assigned to your department.">
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold">Assigned work</h2>
        <p className="mt-2 text-sm text-slate-600">Your assigned task list and workflow actions will be available when the task module is connected.</p>
      </div>
    </PortalLayout>
  )
}
