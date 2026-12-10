import React, { useEffect, useState } from 'react'
import { Bot, Play, CheckCircle2 } from 'lucide-react'
import { apiRequest } from '../services/api'

export default function AgentsPage() {
  const [logs, setLogs] = useState([])
  const [running, setRunning] = useState(false)

  async function loadLogs() {
    const data = await apiRequest('/api/v1/agents/logs')
    setLogs(data)
  }

  useEffect(() => {
    loadLogs()
  }, [])

  async function handleRun() {
    setRunning(true)
    try {
      await apiRequest('/api/v1/agents/run-cycle?region=Chennai', { method: 'POST' })
      await loadLogs()
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-white">
            <Bot className="h-5 w-5 text-sky-400" />
            10-Agent LangGraph Multi-Agent Orchestrator
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Structured state workflow coordinating Weather, Detection, Alerts, Verification, Location, SafeRoute, Supply, Allocation, Logistics, and Community Assistance agents.
          </p>
        </div>
        <button
          onClick={handleRun}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
        >
          <Play className="h-4 w-4" />
          {running ? 'Executing Graph...' : 'Run Multi-Agent Cycle'}
        </button>
      </div>

      <div className="space-y-2.5">
        {logs.length === 0 ? (
          <p className="text-sm text-slate-400">Click "Run Multi-Agent Cycle" to execute the LangGraph workflow.</p>
        ) : (
          logs.map((l) => (
            <div key={l.id} className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-white">
                    Step {l.step_order}: {l.agent_name}
                  </span>
                  <span className="text-[11px] text-slate-500">Run {l.run_id}</span>
                </div>
                <p className="mt-1 text-xs text-slate-300">{l.summary}</p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
