import { useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { getStoredUser } from './api/client'
import { DashboardPage } from './pages/DashboardPage'
import { FlightReportPage } from './pages/FlightReportPage'
import { LoginPage } from './pages/LoginPage'
import type { User } from './types'

export function App() {
  const [user, setUser] = useState<User | null>(() => getStoredUser())

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/login"
          element={
            user ? (
              <Navigate to="/" replace />
            ) : (
              <LoginPage onAuthSuccess={(u) => setUser(u)} />
            )
          }
        />
        <Route
          path="/"
          element={
            user ? (
              <DashboardPage user={user} onLogout={() => setUser(null)} />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
        <Route
          path="/flights/:id"
          element={
            user ? <FlightReportPage /> : <Navigate to="/login" replace />
          }
        />
        <Route path="*" element={<Navigate to={user ? '/' : '/login'} replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
