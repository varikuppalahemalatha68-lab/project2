import React, { useState } from 'react'
import { Menu, MapPin, UserCheck, Server, LogOut, LocateFixed } from 'lucide-react'
import { DEMO_ACCOUNTS, useAuth } from '../context/AuthContext'

export default function TopBar({ onOpenMenu, backendStatus }) {
  const { user, quickDemoLogin, toggleLocationConsent, logout } = useAuth()
  const [authError, setAuthError] = useState('')

  async function handleRoleSelect(e) {
    const email = e.target.value
    if (!email) return
    setAuthError('')
    try {
      await quickDemoLogin(email)
    } catch (err) {
      setAuthError(err.message)
    }
  }

  return (
    <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur">
      <div className="border-b border-amber-500/20 bg-amber-500/15 px-4 py-1.5 text-center text-xs font-medium text-amber-300">
        PROTOTYPE MODE — All disaster, weather, road, supply, and vehicle data is{' '}
        <span className="font-bold underline">SIMULATED DEMO DATA</span> (Chennai Flood Scenario).
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 lg:px-6">
        <div className="flex items-center gap-3">
          <button
            onClick={onOpenMenu}
            className="rounded-lg p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="flex items-center gap-2 rounded-full bg-slate-800/90 px-3 py-1.5 text-xs text-slate-200 ring-1 ring-slate-700">
            <MapPin className="h-3.5 w-3.5 text-sky-400" />
            <span>Chennai, Tamil Nadu (India Demo)</span>
          </div>

          {user && (
            <button
              onClick={() => toggleLocationConsent(!user.location_consent)}
              className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium ring-1 transition ${
                user.location_consent
                  ? 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/30'
                  : 'bg-slate-800 text-slate-400 ring-slate-700'
              }`}
              title="Toggle location sharing permission"
            >
              <LocateFixed className="h-3.5 w-3.5" />
              <span>Location: {user.location_consent ? 'Shared' : 'Private'}</span>
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div
            className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium ring-1 ${
              backendStatus === 'connected'
                ? 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/30'
                : 'bg-red-500/10 text-red-300 ring-red-500/30'
            }`}
          >
            <Server className="h-3.5 w-3.5" />
            <span>API: {backendStatus === 'connected' ? 'Connected' : 'Offline'}</span>
          </div>

          <label className="flex items-center gap-2 rounded-lg bg-slate-800 px-3 py-1.5 text-xs text-slate-300 ring-1 ring-slate-700">
            <UserCheck className="h-3.5 w-3.5 text-sky-400" />
            <select
              value={user ? user.email : ''}
              onChange={handleRoleSelect}
              className="bg-transparent font-medium text-white focus:outline-none"
            >
              <option value="" className="bg-slate-900">
                Sign in as Demo Role...
              </option>
              {DEMO_ACCOUNTS.map((acc) => (
                <option key={acc.email} value={acc.email} className="bg-slate-900">
                  {acc.label} ({acc.email})
                </option>
              ))}
            </select>
          </label>

          {user && (
            <button
              onClick={logout}
              className="flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-700"
              title="Sign out"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          )}
        </div>
      </div>

      {authError && (
        <div className="bg-red-500/15 px-4 py-1 text-center text-xs text-red-300">
          {authError}
        </div>
      )}
    </header>
  )
}
