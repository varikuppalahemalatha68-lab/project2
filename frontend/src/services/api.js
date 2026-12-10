const API_BASE = ''

function getStoredToken() {
  if (typeof window !== 'undefined' && window.localStorage?.getItem) {
    return window.localStorage.getItem('sg_token')
  }
  return null
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken()
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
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
