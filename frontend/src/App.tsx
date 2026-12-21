import { useEffect, useState } from 'react'
import { Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom'
import { Sidebar } from './components/Sidebar'
import { Header } from './components/Header'
import { ToastProvider } from './components/ToastContainer'
import { MockModeProvider } from './hooks/useMockMode'
import { Settings } from './pages/Settings'
import { Landing } from './pages/Landing'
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
  const {pathname}=useLocation()
  useEffect(()=>{
    setSidebarOpen(false)
    window.scrollTo(0,0)
    document.getElementById('workspace')?.focus({preventScroll:true})
  },[pathname])
  useEffect(()=>{
    const main=document.querySelector<HTMLElement>('.main-content')!
    const close=(e:KeyboardEvent)=>{if(e.key==='Escape')setSidebarOpen(false)}
    const breakpoint=matchMedia('(max-width: 768px)')
    const resize=()=>{if(!breakpoint.matches)setSidebarOpen(false)}
    if(sidebarOpen){
      main.inert=true
      document.querySelector<HTMLElement>('#drawer .mobile-trigger')?.focus()
      window.addEventListener('keydown',close)
      breakpoint.addEventListener('change',resize)
    }
    return ()=>{
      main.inert=false
      window.removeEventListener('keydown',close)
      breakpoint.removeEventListener('change',resize)
      if(sidebarOpen) main.querySelector<HTMLElement>('button.mobile-trigger')?.focus()
    }
  },[sidebarOpen])

  return (
    <div className="app-layout">
      <a className="jump" href="#workspace">Aller au contenu</a>
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-content">
        <Header onMenuClick={() => setSidebarOpen(true)} />
        <main className="page-content" id="workspace" tabIndex={-1} data-view={pathname.split('/').pop()}>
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
        <Route path="/" element={<Landing />} />
        <Route element={<PrivateLayout />}>

          <Route path="settings" element={<Settings />} />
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