import React, { useEffect, useState } from 'react'
import {
  AlertTriangle,
  AlertOctagon,
  Info,
  BellRing,
  Bot,
  LifeBuoy,
  Package,
  Truck,
  ShieldCheck,
  Play,
} from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { SeverityBadge } from '../components/Badges'

export default function DashboardOverview({ summary, backendStatus, onSelectTab, onRefresh }) {
  const { user } = useAuth()
  const [runningDemo, setRunningDemo] = useState(false)
  const [demoResult, setDemoResult] = useState(null)
  const [zoneFilter, setZoneFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [filteredAlerts, setFilteredAlerts] = useState([])

  const counts = summary?.alert_counts || { critical: 0, warning: 0, advisory: 0, informational: 0 }
  const metrics = summary?.metrics || {}
  const canRunAgent = user && ['verified_authority', 'emergency_responder', 'administrator'].includes(user.role)

  useEffect(() => {
    if (backendStatus !== 'connected') return
    const params = new URLSearchParams()
    if (severityFilter) params.set('severity', severityFilter)
    apiRequest(`/api/v1/alerts?${params.toString()}`)
      .then((items) => {
        const z = zoneFilter.trim().toLowerCase()
        setFilteredAlerts(z ? items.filter((a) => a.zone.toLowerCase().includes(z)) : items)
      })
      .catch(() => {})
  }, [backendStatus, severityFilter, zoneFilter, summary])

  async function handleRunChennaiDemo() {
    setRunningDemo(true)
    try {
      const res = await apiRequest('/api/v1/agents/run-cycle?region=Chennai', { method: 'POST' })
      setDemoResult(res)
      onRefresh()
    } catch (err) {
      setDemoResult({ error: err.message })
    } finally {
      setRunningDemo(false)
    }
  }

  const severityCards = [
    { label: 'Critical Alerts', count: counts.critical, icon: AlertOctagon, style: 'border-red-500/40 bg-red-500/10 text-red-200' },
    { label: 'Warning Alerts', count: counts.warning, icon: AlertTriangle, style: 'border-amber-500/40 bg-amber-500/10 text-amber-200' },
    { label: 'Advisory Alerts', count: counts.advisory, icon: BellRing, style: 'border-sky-500/40 bg-sky-500/10 text-sky-200' },
    { label: 'Informational', count: counts.informational, icon: Info, style: 'border-slate-700 bg-slate-800/70 text-slate-200' },
  ]

  return (
    <div className="space-y-6">
      <section aria-labelledby="scenario-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-500/15 px-2.5 py-0.5 text-xs font-semibold text-sky-200">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              {summary?.data_source || 'SIMULATED DEMO DATA'}
            </span>
            <h2 id="scenario-heading" className="mt-2 text-xl font-bold text-white sm:text-2xl">
              {summary?.scenario || 'Chennai Urban Flood Emergency Command'}
            </h2>
            <p className="mt-1 text-sm text-slate-300">
              Active User:{' '}
              <span className="font-medium text-sky-200">
                {user ? `${user.name} (${user.role})` : 'Guest (Select a Demo Role in top bar)'}
              </span>
            </p>
          </div>

          <button
            type="button"
            onClick={handleRunChennaiDemo}
            disabled={runningDemo || backendStatus !== 'connected' || !canRunAgent}
            title={!canRunAgent ? 'Sign in as Emergency Responder, Verified Authority, or Admin to run' : undefined}
            className="inline-flex items-center gap-2 rounded-lg bg-sky-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-sky-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {runningDemo ? 'Running 10-Agent Workflow...' : 'Run Chennai Demo AI Cycle'}
          </button>
        </div>

        {!canRunAgent && (
          <p className="mt-2 text-xs text-amber-200">
            Sign in as <strong>Emergency Response Team</strong>, <strong>Verified Government Authority</strong>, or <strong>Administrator</strong> to trigger the AI Orchestrator.
          </p>
        )}

        {demoResult && (
          <div
            role={demoResult.error ? 'alert' : 'status'}
            className="mt-4 rounded-lg border border-sky-500/40 bg-sky-500/10 p-3 text-xs text-sky-100"
          >
            {demoResult.error ? (
              <p className="text-red-200">{demoResult.error}</p>
            ) : (
              <div>
                <p className="font-semibold">
                  LangGraph Run {demoResult.run_id} completed ({demoResult.step_logs?.length} agent steps)
                </p>
                <p className="mt-1">{demoResult.decisions?.[0]}</p>
              </div>
            )}
          </div>
        )}
      </section>

      {/* Alert Severity Grid */}
      <section aria-label="Alert severity counts">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {severityCards.map((card) => {
            const Icon = card.icon
            return (
              <button
                key={card.label}
                type="button"
                onClick={() => onSelectTab('alerts')}
                className={`rounded-xl border p-4 text-left transition hover:brightness-110 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400 ${card.style}`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">{card.label}</span>
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <p className="mt-3 text-3xl font-bold text-white">{card.count}</p>
              </button>
            )
          })}
        </div>
      </section>

      {/* Operational Command Metrics */}
      <section aria-label="Operational metrics">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <button type="button" onClick={() => onSelectTab('assistance')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400">
            <div className="flex items-center justify-between text-slate-300">
              <span className="text-xs font-medium uppercase">Pending Help Requests</span>
              <LifeBuoy className="h-4 w-4 text-amber-300" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-white">{metrics.pending_help_requests ?? 0}</p>
          </button>

          <button type="button" onClick={() => onSelectTab('logistics')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400">
            <div className="flex items-center justify-between text-slate-300">
              <span className="text-xs font-medium uppercase">HITL Approvals Pending</span>
              <Bot className="h-4 w-4 text-sky-300" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-white">{metrics.pending_approvals ?? 0}</p>
          </button>

          <button type="button" onClick={() => onSelectTab('supply')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400">
            <div className="flex items-center justify-between text-slate-300">
              <span className="text-xs font-medium uppercase">Supply Shortages</span>
              <Package className="h-4 w-4 text-red-300" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-white">{metrics.supply_shortages ?? 0}</p>
          </button>

          <button type="button" onClick={() => onSelectTab('logistics')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400">
            <div className="flex items-center justify-between text-slate-300">
              <span className="text-xs font-medium uppercase">Available Vehicles</span>
              <Truck className="h-4 w-4 text-emerald-300" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-white">{metrics.available_vehicles ?? 0}</p>
          </button>
        </div>
      </section>

      {/* Command Dashboard Quick Filter */}
      <section aria-labelledby="cmd-filter-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 id="cmd-filter-heading" className="text-base font-bold text-white">
            Command Alert Monitor
          </h3>
          <div className="flex flex-wrap gap-3">
            <div>
              <label htmlFor="cmd-zone-filter" className="sr-only">Filter by Zone</label>
              <input
                id="cmd-zone-filter"
                placeholder="Filter by zone (e.g. Velachery)"
                value={zoneFilter}
                onChange={(e) => setZoneFilter(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
              />
            </div>
            <div>
              <label htmlFor="cmd-severity-filter" className="sr-only">Filter by Severity</label>
              <select
                id="cmd-severity-filter"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
              >
                <option value="">All Severities</option>
                <option value="Critical">Critical</option>
                <option value="Warning">Warning</option>
                <option value="Advisory">Advisory</option>
                <option value="Informational">Informational</option>
              </select>
            </div>
          </div>
        </div>

        <div className="space-y-2.5">
          {filteredAlerts.length === 0 ? (
            <p className="text-xs text-slate-300">No matching alerts.</p>
          ) : (
            filteredAlerts.slice(0, 5).map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                <div className="flex items-center gap-3">
                  <SeverityBadge severity={a.severity} />
                  <div>
                    <p className="text-sm font-medium text-white">{a.title}</p>
                    <p className="text-xs text-slate-300">{a.zone} • {a.source}</p>
                  </div>
                </div>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs uppercase text-slate-200">{a.status}</span>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  )
}
