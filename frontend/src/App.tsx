import { Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'

// Presentation layer (Figure 4.1). Each portal adds its pages here:
// citizen pages in pages/citizen, officer pages in pages/officer, admin pages in pages/admin.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
    </Routes>
  )
}
