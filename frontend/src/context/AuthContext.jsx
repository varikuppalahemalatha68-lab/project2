import React, { createContext, useContext, useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

const AuthContext = createContext(null)

export const DEMO_ACCOUNTS = [
  { label: 'General Public', email: 'citizen@demo.in', role: 'general_public' },
  { label: 'Verified Government Authority', email: 'authority@demo.in', role: 'verified_authority' },
  { label: 'Emergency Response Team', email: 'responder@demo.in', role: 'emergency_responder' },
  { label: 'Supplier', email: 'supplier@demo.in', role: 'supplier' },
  { label: 'Delivery Team', email: 'delivery@demo.in', role: 'delivery_team' },
  { label: 'Administrator', email: 'admin@demo.in', role: 'administrator' },
]

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = typeof window !== 'undefined' && window.localStorage?.getItem ? window.localStorage.getItem('sg_token') : null
    if (!token) {
      setLoading(false)
      return
    }
    apiRequest('/api/v1/auth/me')
      .then((u) => setUser(u))
      .catch(() => {
        localStorage.removeItem('sg_token')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  async function login(email, password) {
    const data = await apiRequest('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    localStorage.setItem('sg_token', data.access_token)
    setUser(data.user)
    return data.user
  }

  async function quickDemoLogin(email) {
    return login(email, 'Demo@1234')
  }

  async function toggleLocationConsent(consent) {
    if (!user) return
    const updated = await apiRequest('/api/v1/auth/consent', {
      method: 'PATCH',
      body: JSON.stringify({
        location_consent: consent,
        lat: consent ? 12.9815 : null,
        lng: consent ? 80.218 : null,
      }),
    })
    setUser(updated)
  }

  async function logout() {
    try {
      await apiRequest('/api/v1/auth/logout', { method: 'POST' })
    } catch {
      // Ignore network/expired token errors during logout
    }
    if (typeof window !== 'undefined' && window.localStorage?.removeItem) {
      window.localStorage.removeItem('sg_token')
    }
    setUser(null)
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, quickDemoLogin, toggleLocationConsent, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}

export function hasAnyRole(user, allowedRoles) {
  if (!user) return false
  return user.role === 'administrator' || allowedRoles.includes(user.role)
}
