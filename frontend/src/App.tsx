import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { WorkflowPreviewProvider } from './preview/WorkflowPreviewContext'
import ReportFormPage from './pages/citizen/ReportFormPage'
import MyReportsPage from './pages/citizen/MyReportsPage'
import ReportDetailPage from './pages/citizen/ReportDetailPage'
import { AuthProvider } from './auth/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import CitizenHomePage from './pages/citizen/CitizenHomePage'
import OfficerHomePage from './pages/officer/OfficerHomePage'
import TaskListPage from './pages/officer/TaskListPage'
import TaskDetailPage from './pages/officer/TaskDetailPage'
import AdminHomePage from './pages/admin/AdminHomePage'

// Presentation layer (Figure 4.1). Backend APIs still enforce all permissions.
export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        {import.meta.env.DEV && <Route path="/dev/checks" element={<HomePage />} />}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute role="Citizen" />}>
          <Route path="/citizen" element={<CitizenHomePage />} />
          <Route path="/citizen/report" element={<ReportFormPage />} />
          <Route path="/citizen/reports" element={<MyReportsPage />} />
          <Route path="/citizen/reports/:id" element={<ReportDetailPage />} />
        </Route>
        <Route element={<ProtectedRoute role="DepartmentOfficer" />}>
          <Route path="/officer" element={<OfficerHomePage />} />
          <Route path="/officer/tasks" element={<TaskListPage />} />
          <Route path="/officer/tasks/:id" element={<TaskDetailPage />} />
        </Route>
        <Route element={<ProtectedRoute role="SystemAdministrator" />}>
          <Route path="/admin" element={<AdminHomePage />} />
        </Route>
        {import.meta.env.DEV && (
          <Route element={<WorkflowPreviewProvider><Outlet /></WorkflowPreviewProvider>}>
            <Route path="/preview/report" element={<ReportFormPage />} />
            <Route path="/preview/reports" element={<MyReportsPage />} />
            <Route path="/preview/reports/detail" element={<ReportDetailPage />} />
            <Route path="/preview/officer" element={<TaskListPage />} />
            <Route path="/preview/officer/detail" element={<TaskDetailPage />} />
          </Route>
        )}
      </Routes>
    </AuthProvider>
  )
}
