const API_BASE = ''

export async function apiRequest(path, options = {}) {
  const token = typeof window !== 'undefined' && window.localStorage?.getItem ? window.localStorage.getItem('sg_token') : null
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const err = await res.json()
      message = err.detail || message
    } catch {
      // ignore json parse error
    }
    throw new Error(message)
  }
  return res.json()
}
