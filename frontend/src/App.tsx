import { Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import CitizenHomePage from './pages/citizen/CitizenHomePage'
import OfficerHomePage from './pages/officer/OfficerHomePage'
import AdminHomePage from './pages/admin/AdminHomePage'

// Presentation layer (Figure 4.1). Backend APIs still enforce all permissions.
export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute role="Citizen" />}>
          <Route path="/citizen" element={<CitizenHomePage />} />
        </Route>
        <Route element={<ProtectedRoute role="DepartmentOfficer" />}>
          <Route path="/officer" element={<OfficerHomePage />} />
        </Route>
        <Route element={<ProtectedRoute role="SystemAdministrator" />}>
          <Route path="/admin" element={<AdminHomePage />} />
        </Route>
      </Routes>
    </AuthProvider>
  )
}
