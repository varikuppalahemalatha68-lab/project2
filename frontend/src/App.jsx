import React, { useCallback, useEffect, useState } from 'react'
import { AuthProvider } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import TopBar from './components/TopBar'
import DashboardOverview from './pages/DashboardOverview'
import AlertsPage from './pages/AlertsPage'
import LiveFeedPage from './pages/LiveFeedPage'
import SafeRoutePage from './pages/SafeRoutePage'
import AssistancePage from './pages/AssistancePage'
import SupplyChainPage from './pages/SupplyChainPage'
import LogisticsPage from './pages/LogisticsPage'
import AgentsPage from './pages/AgentsPage'
import { apiRequest } from './services/api'

function AppShell() {
  const [activeTab, setActiveTab] = useState('overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [backendStatus, setBackendStatus] = useState('offline')
  const [summary, setSummary] = useState(null)

  const fetchSummary = useCallback(async () => {
    try {
      await apiRequest('/health')
      const data = await apiRequest('/api/v1/dashboard/summary')
      setBackendStatus('connected')
      setSummary(data)
    } catch {
      setBackendStatus('offline')
    }
  }, [])

  useEffect(() => {
    fetchSummary()
  }, [fetchSummary])

  const pages = {
    overview: (
      <DashboardOverview
        summary={summary}
        backendStatus={backendStatus}
        onSelectTab={setActiveTab}
        onRefresh={fetchSummary}
      />
    ),
    alerts: <AlertsPage />,
    feed: <LiveFeedPage />,
    saferoute: <SafeRoutePage />,
    assistance: <AssistancePage />,
    supply: <SupplyChainPage />,
    logistics: <LogisticsPage />,
    agents: <AgentsPage />,
  }

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar
          onOpenMenu={() => setSidebarOpen(true)}
          backendStatus={backendStatus}
        />
        <main className="flex-1 p-4 lg:p-6">
          {pages[activeTab] || pages.overview}
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  )
}
