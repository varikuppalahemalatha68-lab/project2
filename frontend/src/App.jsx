import React, { Suspense, lazy, useCallback, useEffect, useState } from 'react'
import { AuthProvider } from './context/AuthContext'
import ErrorBoundary from './components/ErrorBoundary'
import Sidebar from './components/Sidebar'
import TopBar from './components/TopBar'
import DashboardOverview from './pages/DashboardOverview'
import AlertsPage from './pages/AlertsPage'
import LiveFeedPage from './pages/LiveFeedPage'
import AssistancePage from './pages/AssistancePage'
import SupplyChainPage from './pages/SupplyChainPage'
import LogisticsPage from './pages/LogisticsPage'
import AgentsPage from './pages/AgentsPage'
import { apiRequest } from './services/api'

// Lazy-load Leaflet map page so initial bundle stays fast
const SafeRoutePage = lazy(() => import('./pages/SafeRoutePage'))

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

  function renderActivePage() {
    switch (activeTab) {
      case 'alerts':
        return <AlertsPage />
      case 'feed':
        return <LiveFeedPage />
      case 'saferoute':
        return (
          <Suspense fallback={<p className="text-sm text-slate-300" role="status">Loading interactive map...</p>}>
            <SafeRoutePage />
          </Suspense>
        )
      case 'assistance':
        return <AssistancePage />
      case 'supply':
        return <SupplyChainPage />
      case 'logistics':
        return <LogisticsPage />
      case 'agents':
        return <AgentsPage />
      case 'overview':
      default:
        return (
          <DashboardOverview
            summary={summary}
            backendStatus={backendStatus}
            onSelectTab={setActiveTab}
            onRefresh={fetchSummary}
          />
        )
    }
  }

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-sky-400 focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-slate-950"
      >
        Skip to main content
      </a>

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
        <main id="main-content" tabIndex={-1} className="flex-1 p-4 focus:outline-none lg:p-6">
          <ErrorBoundary key={activeTab}>
            {renderActivePage()}
          </ErrorBoundary>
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
