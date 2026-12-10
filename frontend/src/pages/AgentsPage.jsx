import React, { useEffect, useState } from 'react'
import { Bot, Play, CheckCircle2 } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function AgentsPage() {
  const { user } = useAuth()
  const [logs, setLogs] = useState([])
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')

  const canRun = user && ['verified_authority', 'emergency_responder', 'administrator'].includes(user.role)

  async function loadLogs() {
    const data = await apiRequest('/api/v1/agents/logs')
    setLogs(data)
  }

  useEffect(() => {
    loadLogs().catch((e) => setError(e.message))
  }, [])

  async function handleRun() {
    setRunning(true)
    setError('')
    try {
      await apiRequest('/api/v1/agents/run-cycle?region=Chennai', { method: 'POST' })
      await loadLogs()
    } catch (err) {
      setError(err.message)
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-white">
            <Bot className="h-5 w-5 text-sky-300" aria-hidden="true" />
            10-Agent LangGraph Multi-Agent Orchestrator
          </h2>
          <p className="mt-1 text-xs text-slate-300">
            Structured state workflow coordinating Weather, Detection, Alerts, Verification, Location, SafeRoute, Supply, Allocation, Logistics, and Community Assistance agents.
          </p>
        </div>
        <button
          type="button"
          onClick={handleRun}
          disabled={running || !canRun}
          title={!canRun ? 'Sign in as Responder, Authority, or Admin to run' : undefined}
          className="inline-flex items-center gap-2 rounded-lg bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-300 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Play className="h-4 w-4" aria-hidden="true" />
          {running ? 'Executing Graph...' : 'Run Multi-Agent Cycle'}
        </button>
      </div>

      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}

      <div className="space-y-2.5" aria-live="polite">
        {logs.length === 0 ? (
          <p className="text-sm text-slate-300">Click "Run Multi-Agent Cycle" (as Responder/Authority/Admin) to execute the LangGraph workflow.</p>
        ) : (
          logs.map((l) => (
            <div key={l.id} className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300" aria-hidden="true" />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-white">
                    Step {l.step_order}: {l.agent_name}
                  </span>
                  <span className="text-xs text-slate-300">Run {l.run_id}</span>
                </div>
                <p className="mt-1 text-xs text-slate-200">{l.summary}</p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
