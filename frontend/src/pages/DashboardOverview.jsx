import React, { useState } from 'react'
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

export default function DashboardOverview({ summary, backendStatus, onSelectTab, onRefresh }) {
  const { user } = useAuth()
  const [runningDemo, setRunningDemo] = useState(false)
  const [demoResult, setDemoResult] = useState(null)

  const counts = summary?.alert_counts || { critical: 0, warning: 0, advisory: 0, informational: 0 }
  const metrics = summary?.metrics || {}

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
    { label: 'Critical Alerts', count: counts.critical, icon: AlertOctagon, style: 'border-red-500/30 bg-red-500/10 text-red-300' },
    { label: 'Warning Alerts', count: counts.warning, icon: AlertTriangle, style: 'border-amber-500/30 bg-amber-500/10 text-amber-300' },
    { label: 'Advisory Alerts', count: counts.advisory, icon: BellRing, style: 'border-sky-500/30 bg-sky-500/10 text-sky-300' },
    { label: 'Informational', count: counts.informational, icon: Info, style: 'border-slate-700 bg-slate-800/60 text-slate-300' },
  ]

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-500/15 px-2.5 py-0.5 text-xs font-semibold text-sky-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              {summary?.data_source || 'SIMULATED DEMO DATA'}
            </span>
            <h2 className="mt-2 text-xl font-bold text-white sm:text-2xl">
              {summary?.scenario || 'Chennai Urban Flood Emergency Command'}
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Active User:{' '}
              <span className="font-medium text-sky-300">
                {user ? `${user.name} (${user.role})` : 'Guest (Select a Demo Role in top bar)'}
              </span>
            </p>
          </div>

          <button
            onClick={handleRunChennaiDemo}
            disabled={runningDemo || backendStatus !== 'connected'}
            className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {runningDemo ? 'Running 10-Agent Workflow...' : 'Run Chennai Demo AI Cycle'}
          </button>
        </div>

        {demoResult && (
          <div className="mt-4 rounded-lg border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-200">
            {demoResult.error ? (
              <p className="text-red-300">{demoResult.error}</p>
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
      </div>

      {/* Alert Severity Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {severityCards.map((card) => {
          const Icon = card.icon
          return (
            <button
              key={card.label}
              onClick={() => onSelectTab('alerts')}
              className={`rounded-xl border p-4 text-left transition hover:brightness-110 ${card.style}`}
            >
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">{card.label}</span>
                <Icon className="h-5 w-5 opacity-80" />
              </div>
              <p className="mt-3 text-3xl font-bold text-white">{card.count}</p>
            </button>
          )
        })}
      </div>

      {/* Operational Command Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <button onClick={() => onSelectTab('assistance')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Pending Help Requests</span>
            <LifeBuoy className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{metrics.pending_help_requests ?? 0}</p>
        </button>

        <button onClick={() => onSelectTab('logistics')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">HITL Approvals Pending</span>
            <Bot className="h-4 w-4 text-sky-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{metrics.pending_approvals ?? 0}</p>
        </button>

        <button onClick={() => onSelectTab('supply')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Supply Shortages</span>
            <Package className="h-4 w-4 text-red-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{metrics.supply_shortages ?? 0}</p>
        </button>

        <button onClick={() => onSelectTab('logistics')} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-left hover:border-slate-700">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Available Vehicles</span>
            <Truck className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{metrics.available_vehicles ?? 0}</p>
        </button>
      </div>
    </div>
  )
}
