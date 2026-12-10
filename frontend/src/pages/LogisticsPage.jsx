import React, { useEffect, useState } from 'react'
import { Truck, CheckCircle2, XCircle, RefreshCw } from 'lucide-react'
import { apiRequest } from '../services/api'
import { hasAnyRole, useAuth } from '../context/AuthContext'

export default function LogisticsPage() {
  const { user } = useAuth()
  const [vehicles, setVehicles] = useState([])
  const [orders, setOrders] = useState([])
  const [approvals, setApprovals] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [error, setError] = useState('')

  const canApprove = hasAnyRole(user, ['verified_authority', 'emergency_responder'])
  const canViewFleet = hasAnyRole(user, ['delivery_team', 'emergency_responder', 'verified_authority', 'supplier'])
  const canUpdateDelivery = hasAnyRole(user, ['delivery_team', 'emergency_responder', 'verified_authority'])
  const canViewAudit = hasAnyRole(user, ['verified_authority'])

  async function loadAll() {
    if (!canViewFleet) {
      setVehicles([])
      setOrders([])
      setApprovals([])
      setAuditLogs([])
      return
    }
    const calls = [
      apiRequest('/api/v1/logistics/vehicles'),
      apiRequest('/api/v1/logistics/orders'),
      canApprove ? apiRequest('/api/v1/logistics/approvals') : Promise.resolve([]),
      canViewAudit ? apiRequest('/api/v1/auth/audit-logs?limit=15') : Promise.resolve([]),
    ]
    const [v, o, a, logs] = await Promise.all(calls)
    setVehicles(v)
    setOrders(o)
    setApprovals(a)
    setAuditLogs(logs)
  }

  useEffect(() => {
    setError('')
    loadAll().catch((e) => setError(e.message))
  }, [user])

  async function handleSimulateGps() {
    setError('')
    try {
      await apiRequest('/api/v1/logistics/vehicles/simulate-tick', { method: 'POST' })
      loadAll()
    } catch (err) {
      setError(err.message)
    }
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

  async function handleOrderStatus(id, status) {
    setError('')
    try {
      await apiRequest(`/api/v1/logistics/orders/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      })
      loadAll()
    } catch (err) {
      setError(err.message)
    }
  }

  if (!canViewFleet) {
    return (
      <div role="status" className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-200">
        <h2 className="text-lg font-bold text-white mb-2">Vehicles &amp; Dispatch Approvals</h2>
        Sign in as <strong>Delivery Team</strong>, <strong>Supplier</strong>, <strong>Emergency Response Team</strong>, <strong>Verified Government Authority</strong>, or <strong>Administrator</strong> to access fleet tracking, delivery orders, and the Human-in-the-Loop approval queue.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}

      {canApprove && (
        <section aria-labelledby="hitl-heading" className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5">
          <h2 id="hitl-heading" className="text-base font-bold text-white">Human-in-the-Loop Approval Queue</h2>
          <p className="text-xs text-slate-300 mb-3">
            AI-proposed vehicle dispatches and supply orders require authorized human approval before execution.
          </p>

          {approvals.length === 0 ? (
            <p className="text-xs text-slate-300">No approval items yet. Run the Multi-Agent Cycle to generate proposals.</p>
          ) : (
            <div className="space-y-2.5">
              {approvals.map((a) => (
                <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900/90 p-3.5">
                  <div>
                    <p className="text-sm font-semibold text-white">{a.title}</p>
                    <p className="text-xs text-slate-300">{a.proposed_by_agent} • {a.details}</p>
                  </div>
                  {a.status === 'pending' ? (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => handleDecide(a.id, 'approved')}
                        className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-3 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/30"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> Approve Dispatch
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDecide(a.id, 'rejected')}
                        className="inline-flex items-center gap-1 rounded bg-red-500/20 px-3 py-1.5 text-xs font-semibold text-red-200 hover:bg-red-500/30"
                      >
                        <XCircle className="h-3.5 w-3.5" aria-hidden="true" /> Reject
                      </button>
                    </div>
                  ) : (
                    <span className="rounded bg-slate-800 px-2.5 py-1 text-xs font-semibold uppercase text-slate-200">
                      {a.status} {a.reviewed_by ? `by ${a.reviewed_by}` : ''}
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <section aria-labelledby="fleet-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 id="fleet-heading" className="text-base font-bold text-white">Vehicle Fleet (Simulated GPS)</h3>
            <p className="text-xs text-slate-300">Live simulated coordinates for prototype demonstration</p>
          </div>
          {canUpdateDelivery && (
            <button
              type="button"
              onClick={handleSimulateGps}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-sky-200 hover:bg-slate-700"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> Simulate GPS Tick
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {vehicles.map((v) => (
            <div key={v.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 font-semibold text-white">
                  <Truck className="h-4 w-4 text-sky-300" aria-hidden="true" /> {v.callsign}
                </span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-200">{v.status}</span>
              </div>
              <p className="mt-1 text-xs text-slate-300">{v.vehicle_type} • Driver: {v.driver_name}</p>
              <p className="mt-1 text-xs text-slate-300">GPS: {v.lat}, {v.lng} ({v.current_zone})</p>
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="orders-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <h3 id="orders-heading" className="mb-3 text-base font-bold text-white">Delivery Orders</h3>
        {orders.length === 0 ? (
          <p className="text-xs text-slate-300">No delivery orders yet.</p>
        ) : (
          <div className="space-y-2">
            {orders.map((o) => (
              <div key={o.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs">
                <div>
                  <span className="font-semibold text-white">Order #{o.id}</span> → {o.destination_zone} (Qty: {o.quantity})
                  <p className="text-slate-300">{o.route_summary} • ETA: {o.eta_minutes} min</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-800 px-2.5 py-1 font-semibold uppercase text-sky-200">
                    {o.status}
                  </span>
                  {canUpdateDelivery && o.status === 'in_transit' && (
                    <>
                      <button
                        type="button"
                        onClick={() => handleOrderStatus(o.id, 'delivered')}
                        className="rounded bg-emerald-500/20 px-2 py-1 text-emerald-200 hover:bg-emerald-500/30"
                      >
                        Mark Delivered
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOrderStatus(o.id, 'delayed')}
                        className="rounded bg-amber-500/20 px-2 py-1 text-amber-200 hover:bg-amber-500/30"
                      >
                        Report Delay
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {canViewAudit && auditLogs.length > 0 && (
        <section aria-labelledby="audit-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h3 id="audit-heading" className="mb-3 text-base font-bold text-white">Decision Audit Log</h3>
          <div className="space-y-1.5 text-xs text-slate-300">
            {auditLogs.map((log) => (
              <div key={log.id} className="flex flex-wrap justify-between gap-2 border-b border-slate-800/80 py-1.5">
                <span><strong className="text-white">{log.action}</strong> ({log.actor_role}) — {log.details}</span>
                <span className="text-slate-300">{log.created_at}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
