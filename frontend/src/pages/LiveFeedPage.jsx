import React, { useEffect, useState } from 'react'
import { BadgeCheck, AlertCircle, Clock, ShieldAlert } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function LiveFeedPage() {
  const { user } = useAuth()
  const [channel, setChannel] = useState('official')
  const [posts, setPosts] = useState([])
  const [form, setForm] = useState({ category: 'flood_update', title: '', content: '', zone: 'Velachery' })
  const [error, setError] = useState('')

  async function loadPosts() {
    const data = await apiRequest(`/api/v1/feed?channel=${channel}`)
    setPosts(data)
  }

  useEffect(() => {
    loadPosts().catch((e) => setError(e.message))
  }, [channel])

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    try {
      const endpoint = channel === 'official' ? '/api/v1/feed/official' : '/api/v1/feed/community'
      await apiRequest(endpoint, { method: 'POST', body: JSON.stringify(form) })
      setForm({ category: 'flood_update', title: '', content: '', zone: 'Velachery' })
      loadPosts()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleModerate(id, verification_status) {
    try {
      await apiRequest(`/api/v1/feed/${id}/moderate`, {
        method: 'PATCH',
        body: JSON.stringify({ verification_status }),
      })
      loadPosts()
    } catch (err) {
      setError(err.message)
    }
  }

  const isModerator = user && ['verified_authority', 'emergency_responder', 'administrator'].includes(user.role)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            onClick={() => setChannel('official')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
              channel === 'official' ? 'bg-sky-500 text-slate-950' : 'bg-slate-800 text-slate-300'
            }`}
          >
            Official Updates (Verified)
          </button>
          <button
            onClick={() => setChannel('community')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
              channel === 'community' ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-300'
            }`}
          >
            Community Updates (AI Moderated)
          </button>
        </div>
      </div>

      {channel === 'community' && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
          Safety Notice: Unverified community reports are never presented as confirmed emergency instructions.
        </div>
      )}

      {error && <p className="text-sm text-red-400">{error}</p>}

      {user && (
        <form onSubmit={handleSubmit} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-white">
            Post to {channel === 'official' ? 'Official Channel' : 'Community Channel'}
          </h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              required
              placeholder="Headline"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              required
              placeholder="Zone (e.g. Velachery)"
              value={form.zone}
              onChange={(e) => setForm({ ...form, zone: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="flood_update">Flood Update</option>
              <option value="road_closure">Road Closure</option>
              <option value="rescue">Rescue Update</option>
              <option value="food_water">Food &amp; Water</option>
              <option value="relief_centre">Relief Centre</option>
            </select>
          </div>
          <textarea
            required
            rows={2}
            placeholder="Describe the situation..."
            value={form.content}
            onChange={(e) => setForm({ ...form, content: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          />
          <button className="rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400">
            Submit Update
          </button>
        </form>
      )}

      <div className="space-y-3">
        {posts.map((p) => (
          <div key={p.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-white">{p.author_name}</span>
                {p.author_badge && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 px-2 py-0.5 text-xs text-sky-300">
                    <BadgeCheck className="h-3.5 w-3.5" /> {p.author_badge}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2 text-xs">
                <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">{p.zone}</span>
                {p.verification_status === 'verified' && (
                  <span className="inline-flex items-center gap-1 rounded bg-emerald-500/15 px-2 py-0.5 text-emerald-300">
                    <BadgeCheck className="h-3 w-3" /> Verified
                  </span>
                )}
                {p.verification_status === 'pending' && (
                  <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-2 py-0.5 text-amber-300">
                    <Clock className="h-3 w-3" /> Pending Review
                  </span>
                )}
                {p.verification_status === 'disputed' && (
                  <span className="inline-flex items-center gap-1 rounded bg-red-500/15 px-2 py-0.5 text-red-300">
                    <ShieldAlert className="h-3 w-3" /> Disputed
                  </span>
                )}
              </div>
            </div>

            <h4 className="mt-2 font-semibold text-white">{p.title}</h4>
            <p className="mt-1 text-sm text-slate-300">{p.content}</p>

            {p.ai_moderation_notes && (
              <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-400">
                <AlertCircle className="h-3.5 w-3.5 text-sky-400" />
                AI Moderation: {p.ai_moderation_notes} (Urgency {p.urgency_score}/5)
              </p>
            )}

            {isModerator && p.channel === 'community' && (
              <div className="mt-3 flex gap-2">
                <button
                  onClick={() => handleModerate(p.id, 'verified')}
                  className="rounded bg-emerald-500/20 px-2.5 py-1 text-xs font-medium text-emerald-300 hover:bg-emerald-500/30"
                >
                  Mark Verified
                </button>
                <button
                  onClick={() => handleModerate(p.id, 'disputed')}
                  className="rounded bg-red-500/20 px-2.5 py-1 text-xs font-medium text-red-300 hover:bg-red-500/30"
                >
                  Mark Disputed
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
