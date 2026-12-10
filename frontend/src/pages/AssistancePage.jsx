import React, { useEffect, useState } from 'react'
import { LifeBuoy, MapPin } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

const CATEGORIES = [
  'Food and drinking water',
  'Medical assistance',
  'Temporary shelter',
  'Rescue assistance',
  'Essential medicines',
  'Other emergency support',
]

export default function AssistancePage() {
  const { user } = useAuth()
  const [requests, setRequests] = useState([])
  const [form, setForm] = useState({
    category: CATEGORIES[0],
    description: '',
    people_count: 1,
    zone: 'Velachery',
    location_consent: false,
  })
  const [error, setError] = useState('')

  async function loadRequests() {
    const data = await apiRequest('/api/v1/assistance')
    setRequests(data)
  }

  useEffect(() => {
    loadRequests().catch((e) => setError(e.message))
  }, [])

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    try {
      await apiRequest('/api/v1/assistance', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          lat: form.location_consent ? 12.9785 : null,
          lng: form.location_consent ? 80.2202 : null,
        }),
      })
      setForm({ category: CATEGORIES[0], description: '', people_count: 1, zone: 'Velachery', location_consent: false })
      loadRequests()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-bold text-white">Emergency Assistance Requests</h2>
      {error && <p className="text-sm text-red-400">{error}</p>}

      {user ? (
        <form onSubmit={handleSubmit} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
            <LifeBuoy className="h-4 w-4 text-amber-400" /> Request Emergency Support
          </h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <input
              required
              placeholder="Zone (e.g., Velachery)"
              value={form.zone}
              onChange={(e) => setForm({ ...form, zone: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              type="number"
              min={1}
              value={form.people_count}
              onChange={(e) => setForm({ ...form, people_count: Number(e.target.value) })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              placeholder="People affected"
            />
          </div>
          <textarea
            required
            rows={2}
            placeholder="Describe your emergency need..."
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          />
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.location_consent}
              onChange={(e) => setForm({ ...form, location_consent: e.target.checked })}
            />
            I consent to share my approximate location with emergency responders
          </label>
          <button className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400">
            Submit Help Request
          </button>
        </form>
      ) : (
        <p className="text-xs text-slate-400">Sign in using the Role selector above to submit a help request.</p>
      )}

      <div className="space-y-3">
        {requests.map((r) => (
          <div key={r.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-white">{r.category} ({r.people_count} people)</span>
              <div className="flex items-center gap-2 text-xs">
                <span className={`rounded px-2 py-0.5 font-semibold uppercase ${
                  r.urgency === 'critical' ? 'bg-red-500/20 text-red-300' : 'bg-amber-500/20 text-amber-300'
                }`}>
                  {r.urgency}
                </span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">{r.status}</span>
              </div>
            </div>
            <p className="mt-1 text-sm text-slate-300">{r.description}</p>
            <p className="mt-2 flex items-center gap-2 text-xs text-slate-400">
              <MapPin className="h-3.5 w-3.5 text-sky-400" />
              Zone: {r.zone} • Nearest Relief Centre: {r.assigned_facility || 'Evaluating'}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
