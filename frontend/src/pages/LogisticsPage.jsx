import React, { useEffect, useState } from 'react'
import { Truck, CheckCircle2, XCircle, RefreshCw } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function LogisticsPage() {
  const { user } = useAuth()
  const [vehicles, setVehicles] = useState([])
  const [orders, setOrders] = useState([])
  const [approvals, setApprovals] = useState([])
  const [error, setError] = useState('')

  async function loadAll() {
    const [v, o, a] = await Promise.all([
      apiRequest('/api/v1/logistics/vehicles'),
      apiRequest('/api/v1/logistics/orders'),
      apiRequest('/api/v1/logistics/approvals'),
    ])
    setVehicles(v)
    setOrders(o)
    setApprovals(a)
  }

  useEffect(() => {
    loadAll().catch((e) => setError(e.message))
  }, [])

  async function handleSimulateGps() {
    await apiRequest('/api/v1/logistics/vehicles/simulate-tick', { method: 'POST' })
    loadAll()
  }

  async function handleDecide(id, decision) {
    setError('')
    try {
      await apiRequest(`/api/v1/logistics/approvals/${id}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decision }),
      })
      loadAll()
    } catch (err) {
      setError(err.message)
    }
  }

  const canApprove = user && ['verified_authority', 'emergency_responder', 'administrator'].includes(user.role)

  return (
    <div className="space-y-6">
      {error && <p className="text-sm text-red-400">{error}</p>}

      {/* Human-in-the-Loop Approval Queue */}
      <section className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5">
        <h2 className="text-base font-bold text-white">Human-in-the-Loop Approval Queue</h2>
        <p className="text-xs text-slate-400 mb-3">
          AI-proposed vehicle dispatches and supply orders require authorized human approval before execution.
        </p>

        {approvals.length === 0 ? (
          <p className="text-xs text-slate-400">No approval items yet. Run the Multi-Agent Cycle to generate proposals.</p>
        ) : (
          <div className="space-y-2.5">
            {approvals.map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900/90 p-3.5">
                <div>
                  <p className="text-sm font-semibold text-white">{a.title}</p>
                  <p className="text-xs text-slate-400">{a.proposed_by_agent} • {a.details}</p>
                </div>
                {a.status === 'pending' ? (
                  canApprove ? (
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleDecide(a.id, 'approved')}
                        className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/30"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve Dispatch
                      </button>
                      <button
                        onClick={() => handleDecide(a.id, 'rejected')}
                        className="inline-flex items-center gap-1 rounded bg-red-500/20 px-3 py-1.5 text-xs font-semibold text-red-300 hover:bg-red-500/30"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Reject
                      </button>
                    </div>
                  ) : (
                    <span className="text-xs text-amber-300">Pending Authority/Responder Sign-in</span>
                  )
                ) : (
                  <span className="rounded bg-slate-800 px-2.5 py-1 text-xs font-semibold uppercase text-slate-300">
                    {a.status} {a.reviewed_by ? `by ${a.reviewed_by}` : ''}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Fleet Tracking */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-white">Vehicle Fleet (Simulated GPS)</h3>
            <p className="text-xs text-slate-400">Live simulated coordinates for prototype demonstration</p>
          </div>
          <button
            onClick={handleSimulateGps}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Simulate GPS Tick
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {vehicles.map((v) => (
            <div key={v.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 font-semibold text-white">
                  <Truck className="h-4 w-4 text-sky-400" /> {v.callsign}
                </span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">{v.status}</span>
              </div>
              <p className="mt-1 text-xs text-slate-400">{v.vehicle_type} • Driver: {v.driver_name}</p>
              <p className="mt-1 text-xs text-slate-500">GPS: {v.lat}, {v.lng} ({v.current_zone})</p>
            </div>
          ))}
        </div>
      </section>

      {/* Delivery Orders */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <h3 className="mb-3 text-base font-bold text-white">Delivery Orders</h3>
        {orders.length === 0 ? (
          <p className="text-xs text-slate-400">No delivery orders yet.</p>
        ) : (
          <div className="space-y-2">
            {orders.map((o) => (
              <div key={o.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs">
                <div>
                  <span className="font-semibold text-white">Order #{o.id}</span> → {o.destination_zone} (Qty: {o.quantity})
                  <p className="text-slate-400">{o.route_summary} • ETA: {o.eta_minutes} min</p>
                </div>
                <span className="rounded bg-slate-800 px-2.5 py-1 font-semibold uppercase text-sky-300">
                  {o.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
