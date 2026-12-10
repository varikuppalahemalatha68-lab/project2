import React, { useEffect, useState } from 'react'
import { BadgeCheck, AlertCircle } from 'lucide-react'
import { apiRequest } from '../services/api'
import { hasAnyRole, useAuth } from '../context/AuthContext'
import { VerificationBadge } from '../components/Badges'

export default function LiveFeedPage() {
  const { user } = useAuth()
  const [channel, setChannel] = useState('official')
  const [posts, setPosts] = useState([])
  const [form, setForm] = useState({ category: 'flood_update', title: '', content: '', zone: 'Velachery', media_url: '' })
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  async function loadPosts() {
    const data = await apiRequest(`/api/v1/feed?channel=${channel}`)
    setPosts(data)
  }

  useEffect(() => {
    loadPosts().catch((e) => setError(e.message))
  }, [channel])

  async function handleFileUpload(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setError('')
    try {
      const fd = new FormData()
      fd.append('file', file)
      const res = await apiRequest('/api/v1/feed/upload', { method: 'POST', body: fd })
      setForm((prev) => ({ ...prev, media_url: res.media_url }))
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    try {
      const endpoint = channel === 'official' ? '/api/v1/feed/official' : '/api/v1/feed/community'
      await apiRequest(endpoint, { method: 'POST', body: JSON.stringify(form) })
      setForm({ category: 'flood_update', title: '', content: '', zone: 'Velachery', media_url: '' })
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

  const isModerator = hasAnyRole(user, ['verified_authority', 'emergency_responder'])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3" role="tablist" aria-label="Information channels">
        <div className="flex gap-2">
          <button
            type="button"
            role="tab"
            aria-selected={channel === 'official'}
            onClick={() => setChannel('official')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400 ${
              channel === 'official' ? 'bg-sky-400 text-slate-950' : 'bg-slate-800 text-slate-200'
            }`}
          >
            Official Updates (Verified)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={channel === 'community'}
            onClick={() => setChannel('community')}
            className={`rounded-lg px-4 py-2 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400 ${
              channel === 'community' ? 'bg-amber-400 text-slate-950' : 'bg-slate-800 text-slate-200'
            }`}
          >
            Community Updates (AI Moderated)
          </button>
        </div>
      </div>

      {channel === 'community' && (
        <div role="note" className="rounded-lg border border-amber-500/40 bg-amber-500/15 p-3 text-xs text-amber-100">
          Safety Notice: Unverified community reports are never presented as confirmed emergency instructions.
        </div>
      )}

      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}

      {user && (
        <form onSubmit={handleSubmit} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-white">
            Post to {channel === 'official' ? 'Official Channel' : 'Community Channel'}
          </h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="feed-title" className="block text-xs text-slate-300 mb-1">Headline</label>
              <input
                id="feed-title"
                required
                minLength={3}
                placeholder="Headline"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label htmlFor="feed-zone" className="block text-xs text-slate-300 mb-1">Zone</label>
              <input
                id="feed-zone"
                required
                placeholder="Zone (e.g. Velachery)"
                value={form.zone}
                onChange={(e) => setForm({ ...form, zone: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label htmlFor="feed-category" className="block text-xs text-slate-300 mb-1">Category</label>
              <select
                id="feed-category"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="flood_update">Flood Update</option>
                <option value="road_closure">Road Closure</option>
                <option value="rescue">Rescue Update</option>
                <option value="food_water">Food &amp; Water</option>
                <option value="relief_centre">Relief Centre</option>
              </select>
            </div>
          </div>
          <div>
            <label htmlFor="feed-content" className="block text-xs text-slate-300 mb-1">Details</label>
            <textarea
              id="feed-content"
              required
              minLength={5}
              rows={2}
              placeholder="Describe the situation..."
              value={form.content}
              onChange={(e) => setForm({ ...form, content: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          {channel === 'community' && (
            <div>
              <label htmlFor="community-media-upload" className="block text-xs text-slate-300 mb-1">
                Attach Photo or Video (JPEG, PNG, WEBP, MP4 — validated on server)
              </label>
              <input
                id="community-media-upload"
                type="file"
                accept="image/jpeg,image/png,image/webp,video/mp4"
                onChange={handleFileUpload}
                className="block w-full text-xs text-slate-300 file:mr-3 file:rounded file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-sky-200 hover:file:bg-slate-700"
              />
              {uploading && <p className="mt-1 text-xs text-sky-200" role="status">Uploading &amp; validating media...</p>}
              {form.media_url && <p className="mt-1 text-xs text-emerald-200" role="status">Attached: {form.media_url}</p>}
            </div>
          )}
          <button type="submit" disabled={uploading} className="rounded-lg bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white disabled:opacity-50">
            Submit Update
          </button>
        </form>
      )}

      <div className="space-y-3">
        {posts.map((p) => (
          <article key={p.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-white">{p.author_name}</span>
                {p.author_badge && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2 py-0.5 text-xs text-sky-200">
                    <BadgeCheck className="h-3.5 w-3.5" aria-hidden="true" /> {p.author_badge}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2 text-xs">
                <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-200">{p.zone}</span>
                <VerificationBadge status={p.verification_status} />
              </div>
            </div>

            <h4 className="mt-2 font-semibold text-white">{p.title}</h4>
            <p className="mt-1 text-sm text-slate-200">{p.content}</p>

            {p.ai_moderation_notes && (
              <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-300">
                <AlertCircle className="h-3.5 w-3.5 text-sky-300" aria-hidden="true" />
                AI Moderation: {p.ai_moderation_notes} (Urgency {p.urgency_score}/5)
              </p>
            )}

            {isModerator && p.channel === 'community' && (
              <div className="mt-3 flex gap-2">
                <button
                  type="button"
                  onClick={() => handleModerate(p.id, 'verified')}
                  className="rounded bg-emerald-500/20 px-2.5 py-1 text-xs font-medium text-emerald-200 hover:bg-emerald-500/30 focus-visible:outline focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  Mark Verified
                </button>
                <button
                  type="button"
                  onClick={() => handleModerate(p.id, 'disputed')}
                  className="rounded bg-red-500/20 px-2.5 py-1 text-xs font-medium text-red-200 hover:bg-red-500/30 focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-400"
                >
                  Mark Disputed
                </button>
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  )
}
