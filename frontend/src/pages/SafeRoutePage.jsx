import React, { useEffect, useState } from 'react'
import { MapContainer, TileLayer, Polyline, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { Navigation, AlertTriangle } from 'lucide-react'
import { apiRequest } from '../services/api'

// Fix default Leaflet marker icon paths in Vite bundles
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
  const [roads, setRoads] = useState([])
  const [facilities, setFacilities] = useState([])
  const [origin, setOrigin] = useState('Guindy Hub')
  const [destination, setDestination] = useState('Velachery Relief Camp')
  const [verifiedOnly, setVerifiedOnly] = useState(false)
  const [routeResult, setRouteResult] = useState(null)

  useEffect(() => {
    Promise.all([
      apiRequest('/api/v1/saferoute/roads'),
      apiRequest('/api/v1/saferoute/facilities'),
    ]).then(([r, f]) => {
      setRoads(r)
      setFacilities(f)
    })
  }, [])

  async function findRoute(e) {
    e.preventDefault()
    const res = await apiRequest(
      `/api/v1/saferoute/recommend?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}&verified_only=${verifiedOnly}`
    )
    setRouteResult(res)
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-lg font-bold text-white">AI-Powered SafeRoute Map</h2>
            <p className="text-xs text-slate-400">
              Green = Confirmed Safe • Red = Hazard Reported • Amber Dashed = Unknown Condition (Never assumed safe)
            </p>
          </div>
        </div>

        <form onSubmit={findRoute} className="mb-4 flex flex-wrap items-center gap-3">
          <select value={origin} onChange={(e) => setOrigin(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white">
            <option value="Guindy Hub">Guindy Hub</option>
            <option value="Saidapet">Saidapet</option>
            <option value="Adyar Junction">Adyar Junction</option>
          </select>
          <span className="text-slate-400">→</span>
          <select value={destination} onChange={(e) => setDestination(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white">
            <option value="Velachery Relief Camp">Velachery Relief Camp</option>
            <option value="Adyar Junction">Adyar Junction</option>
            <option value="Guindy Hub">Guindy Hub</option>
          </select>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} />
            Verified Safe Roads Only
          </label>
          <button className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400">
            <Navigation className="h-4 w-4" /> Find SafeRoute
          </button>
        </form>

        {routeResult && (
          <div className={`mb-4 rounded-lg border p-3 text-sm ${
            routeResult.route_safety === 'CONFIRMED_SAFE'
              ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200'
              : 'border-amber-500/40 bg-amber-500/10 text-amber-200'
          }`}>
            <p className="font-semibold">
              Status: {routeResult.route_safety} {routeResult.total_distance_km != null && `(${routeResult.total_distance_km} km)`}
            </p>
            {routeResult.safety_warning && (
              <p className="mt-1 flex items-center gap-1.5 text-xs">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0" /> {routeResult.safety_warning}
              </p>
            )}
            {routeResult.segments?.length > 0 && (
              <p className="mt-1 text-xs opacity-90">
                Path: {routeResult.segments.map((s) => `${s.name} [${s.safety_status}]`).join(' → ')}
              </p>
            )}
          </div>
        )}

        <div className="h-96 overflow-hidden rounded-xl border border-slate-800">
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
      </div>
    </div>
  )
}
