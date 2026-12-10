import React, { useEffect, useState } from 'react'
import { CloudRain, Wind, Waves, Plus } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { SeverityBadge } from '../components/Badges'

export default function AlertsPage() {
  const { user } = useAuth()
  const [weather, setWeather] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [severityFilter, setSeverityFilter] = useState('')
  const [form, setForm] = useState({ title: '', message: '', zone: 'Velachery', severity: 'Warning' })
  const [error, setError] = useState('')

  async function loadData() {
    const [w, a] = await Promise.all([
      apiRequest('/api/v1/alerts/weather-snapshot?region=Chennai'),
      apiRequest(`/api/v1/alerts${severityFilter ? `?severity=${severityFilter}` : ''}`),
    ])
    setWeather(w)
    setAlerts(a)
  }

  useEffect(() => {
    loadData().catch((e) => setError(e.message))
  }, [severityFilter])

  async function handlePublish(e) {
    e.preventDefault()
    setError('')
    try {
      await apiRequest('/api/v1/alerts', { method: 'POST', body: JSON.stringify(form) })
      setForm({ title: '', message: '', zone: 'Velachery', severity: 'Warning' })
      loadData()
    } catch (err) {
      setError(err.message)
    }
  }

  const canPublish = user && ['verified_authority', 'emergency_responder', 'administrator'].includes(user.role)

  return (
    <div className="space-y-6">
      {weather && (
        <section aria-labelledby="weather-heading" className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="weather-heading" className="text-lg font-bold text-white">Weather &amp; Flood Risk Monitor</h2>
            <span className="rounded bg-amber-500/15 px-2 py-0.5 text-xs text-amber-200">
              {weather.data_source}
            </span>
          </div>
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex items-center gap-3 rounded-lg bg-slate-950/60 p-3">
              <CloudRain className="h-6 w-6 text-sky-300" aria-hidden="true" />
              <div>
                <p className="text-xs text-slate-300">Rainfall Rate</p>
                <p className="text-lg font-bold text-white">{weather.rainfall_mm_hr} mm/hr</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg bg-slate-950/60 p-3">
              <Wind className="h-6 w-6 text-cyan-300" aria-hidden="true" />
              <div>
                <p className="text-xs text-slate-300">Wind Speed</p>
                <p className="text-lg font-bold text-white">{weather.wind_kmh} km/h</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg bg-slate-950/60 p-3">
              <Waves className="h-6 w-6 text-red-300" aria-hidden="true" />
              <div>
                <p className="text-xs text-slate-300">River Basins</p>
                <p className="text-sm font-semibold text-white">{weather.river_level_status}</p>
              </div>
            </div>
          </div>
        </section>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-base font-semibold text-white">Active Disaster Alerts</h3>
        <div>
          <label htmlFor="alerts-severity-filter" className="sr-only">Filter alerts by severity</label>
          <select
            id="alerts-severity-filter"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="Warning">Warning</option>
            <option value="Advisory">Advisory</option>
            <option value="Informational">Informational</option>
          </select>
        </div>
      </div>

      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}

      <div className="space-y-3" aria-live="polite">
        {alerts.map((a) => (
          <article key={a.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <SeverityBadge severity={a.severity} />
              <span className="text-xs text-slate-300">{a.zone} • {a.source}</span>
            </div>
            <h4 className="mt-2 font-semibold text-white">{a.title}</h4>
            <p className="mt-1 text-sm text-slate-200">{a.message}</p>
          </article>
        ))}
      </div>

      {canPublish && (
        <form onSubmit={handlePublish} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Plus className="h-4 w-4 text-sky-300" aria-hidden="true" /> Publish Official Alert
          </h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="alert-title" className="block text-xs text-slate-300 mb-1">Alert Title</label>
              <input
                id="alert-title"
                required
                minLength={3}
                placeholder="Alert Title"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div className="flex gap-2">
              <div className="flex-1">
                <label htmlFor="alert-zone" className="block text-xs text-slate-300 mb-1">Zone</label>
                <input
                  id="alert-zone"
                  required
                  placeholder="Zone (e.g., Velachery)"
                  value={form.zone}
                  onChange={(e) => setForm({ ...form, zone: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label htmlFor="alert-severity" className="block text-xs text-slate-300 mb-1">Severity</label>
                <select
                  id="alert-severity"
                  value={form.severity}
                  onChange={(e) => setForm({ ...form, severity: e.target.value })}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                >
                  <option value="Informational">Informational</option>
                  <option value="Advisory">Advisory</option>
                  <option value="Warning">Warning</option>
                  <option value="Critical">Critical</option>
                </select>
              </div>
            </div>
          </div>
          <div>
            <label htmlFor="alert-message" className="block text-xs text-slate-300 mb-1">Alert Message</label>
            <textarea
              id="alert-message"
              required
              minLength={5}
              rows={2}
              placeholder="Alert details and public safety instructions..."
              value={form.message}
              onChange={(e) => setForm({ ...form, message: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <button type="submit" className="rounded-lg bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white">
            Publish Alert
          </button>
        </form>
      )}
    </div>
  )
}
