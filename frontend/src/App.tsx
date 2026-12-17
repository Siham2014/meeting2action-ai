import { useState } from 'react'
import { Routes, Route, Navigate, Outlet } from 'react-router-dom'
import { Sidebar } from './components/Sidebar'
import { Header } from './components/Header'
import { ToastProvider } from './components/ToastContainer'
import { MockModeProvider } from './hooks/useMockMode'
import { Dashboard } from './pages/Dashboard'
import { MeetingImport } from './pages/MeetingImport'
import { ProposalsAnalysis } from './pages/ProposalsAnalysis'
import { ActionsTracking } from './pages/ActionsTracking'
import { Validation } from './pages/Validation'
import { History } from './pages/History'
import { MeetingDetail } from './pages/MeetingDetail'
import { LiveMeeting } from './pages/LiveMeeting'
import { MeetingReview } from './pages/MeetingReview'
import { useMockMode } from './hooks/useMockMode'

function PrivateLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <div className="app-layout">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-content">
        <Header onMenuClick={() => setSidebarOpen(true)} />
        <main className="page-content" role="main">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <MockModeProvider>
      <ToastProvider>
        <AppInner />
      </ToastProvider>
    </MockModeProvider>
  )
}

function AppInner() {
  const { isMockMode } = useMockMode()

  return (
    <>
      {isMockMode && (
        <div style={{
          position: 'fixed',
          top: 0,
          right: 0,
          zIndex: 9999,
          background: '#f59e0b',
          color: 'white',
          padding: '6px 12px',
          fontSize: '12px',
          fontWeight: 500,
          borderBottomLeftRadius: '8px',
          boxShadow: '0 2px 8px rgba(0,0,0,0.15)'
        }}>
          MODE MOCK ACTIVÉ
        </div>
      )}
      <Routes>
        <Route path="/" element={<PrivateLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="meetings/import" element={<MeetingImport />} />
          <Route path="meetings/live" element={<LiveMeeting />} />
          <Route path="meetings/:id/live" element={<LiveMeeting />} />
          <Route path="meetings/:id/review" element={<MeetingReview />} />
          <Route path="meetings/:id" element={<MeetingDetail />} />
          <Route path="meetings/:id/proposals" element={<ProposalsAnalysis />} />
          <Route path="actions" element={<ActionsTracking />} />
          <Route path="validation" element={<Validation />} />
          <Route path="history" element={<History />} />
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </>
  )
}