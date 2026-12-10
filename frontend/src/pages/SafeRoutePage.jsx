import React, { useEffect, useState } from 'react'
import { MapContainer, TileLayer, Polyline, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { Navigation, AlertTriangle, Flag, ShieldCheck } from 'lucide-react'
import { apiRequest } from '../services/api'
import { hasAnyRole, useAuth } from '../context/AuthContext'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const ROAD_COLORS = {
  CONFIRMED_SAFE: '#10b981',
  HAZARD_REPORTED: '#ef4444',
  UNKNOWN: '#f59e0b',
}

export default function SafeRoutePage() {
  const { user } = useAuth()
  const [roads, setRoads] = useState([])
  const [facilities, setFacilities] = useState([])
  const [origin, setOrigin] = useState('Guindy Hub')
  const [destination, setDestination] = useState('Velachery Relief Camp')
  const [verifiedOnly, setVerifiedOnly] = useState(false)
  const [routeResult, setRouteResult] = useState(null)
  const [reportRoadId, setReportRoadId] = useState('')
  const [reportCondition, setReportCondition] = useState('flooded')
  const [verifyStatus, setVerifyStatus] = useState('CONFIRMED_SAFE')
  const [reportMsg, setReportMsg] = useState('')
  const [error, setError] = useState('')

  const canVerifyRoad = hasAnyRole(user, ['verified_authority', 'emergency_responder'])

  async function loadMapData() {
    try {
      const [r, f] = await Promise.all([
        apiRequest('/api/v1/saferoute/roads'),
        apiRequest('/api/v1/saferoute/facilities'),
      ])
      setRoads(r)
      setFacilities(f)
      if (r.length > 0 && !reportRoadId) setReportRoadId(String(r[0].id))
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    loadMapData()
  }, [])

  async function findRoute(e) {
    e.preventDefault()
    setError('')
    try {
      const res = await apiRequest(
        `/api/v1/saferoute/recommend?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}&verified_only=${verifiedOnly}`
      )
      setRouteResult(res)
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleRoadReport(e) {
    e.preventDefault()
    setReportMsg('')
    setError('')
    try {
      const res = await apiRequest('/api/v1/saferoute/report-road', {
        method: 'POST',
        body: JSON.stringify({ road_id: Number(reportRoadId), condition: reportCondition }),
      })
      setReportMsg(`Updated road status to ${res.safety_status} (Source: ${res.source})`)
      loadMapData()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleVerifyRoad(e) {
    e.preventDefault()
    setReportMsg('')
    setError('')
    try {
      const res = await apiRequest(`/api/v1/saferoute/roads/${Number(reportRoadId)}/verify`, {
        method: 'PATCH',
        body: JSON.stringify({ safety_status: verifyStatus }),
      })
      setReportMsg(`Authority verified road #${res.id} as ${res.safety_status}`)
      loadMapData()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="mb-4">
          <h2 className="text-lg font-bold text-white">AI-Powered SafeRoute Map</h2>
          <p className="text-xs text-slate-300">
            Solid Green = CONFIRMED SAFE • Solid Red = HAZARD REPORTED • Dashed Amber = UNKNOWN CONDITION (Never assumed safe)
          </p>
        </div>

        {error && <p role="alert" className="mb-3 text-sm text-red-300">{error}</p>}

        <form onSubmit={findRoute} className="mb-4 flex flex-wrap items-end gap-3">
          <div>
            <label htmlFor="route-origin" className="block text-xs text-slate-300 mb-1">Origin</label>
            <select id="route-origin" value={origin} onChange={(e) => setOrigin(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white">
              <option value="Guindy Hub">Guindy Hub</option>
              <option value="Saidapet">Saidapet</option>
              <option value="Adyar Junction">Adyar Junction</option>
            </select>
          </div>
          <div>
            <label htmlFor="route-destination" className="block text-xs text-slate-300 mb-1">Destination</label>
            <select id="route-destination" value={destination} onChange={(e) => setDestination(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white">
              <option value="Velachery Relief Camp">Velachery Relief Camp</option>
              <option value="Adyar Junction">Adyar Junction</option>
              <option value="Guindy Hub">Guindy Hub</option>
            </select>
          </div>
          <label className="flex items-center gap-2 pb-2 text-xs text-slate-200">
            <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} />
            Verified Safe Roads Only
          </label>
          <button type="submit" className="inline-flex items-center gap-2 rounded-lg bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white">
            <Navigation className="h-4 w-4" aria-hidden="true" /> Find SafeRoute
          </button>
        </form>

        {routeResult && (
          <div
            role="status"
            className={`mb-4 rounded-lg border p-3 text-sm ${
              routeResult.route_safety === 'CONFIRMED_SAFE'
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-100'
                : 'border-amber-500/40 bg-amber-500/15 text-amber-100'
            }`}
          >
            <p className="font-semibold">
              Status: {routeResult.route_safety} {routeResult.total_distance_km != null && `(${routeResult.total_distance_km} km)`}
            </p>
            {routeResult.safety_warning && (
              <p className="mt-1 flex items-center gap-1.5 text-xs">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" /> {routeResult.safety_warning}
              </p>
            )}
            {routeResult.segments?.length > 0 && (
              <p className="mt-1 text-xs">
                Path: {routeResult.segments.map((s) => `${s.name} [${s.safety_status}]`).join(' → ')}
              </p>
            )}
          </div>
        )}

        <div className="h-96 overflow-hidden rounded-xl border border-slate-800" role="region" aria-label="Interactive disaster and safe route map">
          <MapContainer center={[13.0, 80.23]} zoom={13} className="h-full w-full">
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {roads.map((r) => (
              <Polyline
                key={r.id}
                positions={[[r.start_lat, r.start_lng], [r.end_lat, r.end_lng]]}
                pathOptions={{
                  color: ROAD_COLORS[r.safety_status] || '#f59e0b',
                  weight: 5,
                  dashArray: r.safety_status === 'UNKNOWN' ? '8 8' : undefined,
                }}
              >
                <Popup>
                  <strong>{r.name}</strong><br />
                  Status: {r.safety_status}<br />
                  Source: {r.source}<br />
                  {r.hazard_reason && <span>Note: {r.hazard_reason}</span>}
                </Popup>
              </Polyline>
            ))}
            {facilities.map((f) => (
              <Marker key={f.id} position={[f.lat, f.lng]}>
                <Popup>
                  <strong>{f.name}</strong><br />
                  Type: {f.facility_type}<br />
                  Available Slots: {f.available_slots}/{f.capacity}
                </Popup>
              </Marker>
            ))}
          </MapContainer>
        </div>

        {user && (
          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
            <form onSubmit={handleRoadReport} className="flex flex-wrap items-end gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div>
                <label htmlFor="report-road-select" className="block text-xs text-slate-300 mb-1">Report Road Condition</label>
                <select
                  id="report-road-select"
                  value={reportRoadId}
                  onChange={(e) => setReportRoadId(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white"
                >
                  {roads.map((r) => (
                    <option key={r.id} value={r.id}>{r.name} ({r.safety_status})</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="report-condition-select" className="block text-xs text-slate-300 mb-1">Observed Condition</label>
                <select
                  id="report-condition-select"
                  value={reportCondition}
                  onChange={(e) => setReportCondition(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white"
                >
                  <option value="flooded">Flooded</option>
                  <option value="blocked">Blocked</option>
                  <option value="clear">Appears Clear (Needs Verification)</option>
                </select>
              </div>
              <button type="submit" className="inline-flex items-center gap-1.5 rounded-lg bg-amber-400 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-300">
                <Flag className="h-3.5 w-3.5" aria-hidden="true" /> Submit Road Report
              </button>
            </form>

            {canVerifyRoad && (
              <form onSubmit={handleVerifyRoad} className="flex flex-wrap items-end gap-3 rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-3">
                <div>
                  <label htmlFor="verify-status-select" className="block text-xs text-slate-300 mb-1">Authority Verification Status</label>
                  <select
                    id="verify-status-select"
                    value={verifyStatus}
                    onChange={(e) => setVerifyStatus(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white"
                  >
                    <option value="CONFIRMED_SAFE">CONFIRMED_SAFE</option>
                    <option value="HAZARD_REPORTED">HAZARD_REPORTED</option>
                    <option value="UNKNOWN">UNKNOWN</option>
                  </select>
                </div>
                <button type="submit" className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-400 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-300">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> Verify Selected Road
                </button>
              </form>
            )}
          </div>
        )}
        {reportMsg && <p role="status" className="mt-2 text-xs text-sky-200">{reportMsg}</p>}
      </div>
    </div>
  )
}
