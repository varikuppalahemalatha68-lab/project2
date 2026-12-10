import React, { useEffect } from 'react'
import {
  ShieldAlert,
  Radio,
  Map,
  LifeBuoy,
  Package,
  Truck,
  Bot,
  LayoutDashboard,
  X,
} from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview', label: 'Command Overview', icon: LayoutDashboard },
  { id: 'alerts', label: 'Early Warning Alerts', icon: ShieldAlert },
  { id: 'feed', label: 'Official & Community Feed', icon: Radio },
  { id: 'saferoute', label: 'SafeRoute Map', icon: Map },
  { id: 'assistance', label: 'Emergency Assistance', icon: LifeBuoy },
  { id: 'supply', label: 'Supply Chain & Stock', icon: Package },
  { id: 'logistics', label: 'Vehicles & Approvals', icon: Truck },
  { id: 'agents', label: 'AI Agent Orchestrator', icon: Bot },
]

export default function Sidebar({ activeTab, onSelectTab, isOpen, onClose }) {
  useEffect(() => {
    if (!isOpen) return
    function onKeyDown(e) {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [isOpen, onClose])

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Primary Sidebar"
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-slate-800 bg-slate-900/95 backdrop-blur transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-red-500/15 text-red-300 ring-1 ring-red-500/30">
              <ShieldAlert className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">
                SurakshaGrid
              </h1>
              <p className="text-xs text-slate-300">
                Disaster AI &amp; Relief Ops
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400 lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Main navigation" className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const isActive = activeTab === item.id
            return (
              <button
                key={item.id}
                type="button"
                aria-current={isActive ? 'page' : undefined}
                onClick={() => {
                  onSelectTab(item.id)
                  onClose()
                }}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400 ${
                  isActive
                    ? 'bg-sky-500/20 text-sky-200 ring-1 ring-sky-400/40'
                    : 'text-slate-200 hover:bg-slate-800/70 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span className="font-medium">{item.label}</span>
                </span>
                <span className="sr-only">{isActive ? '(current page)' : ''}</span>
              </button>
            )
          })}
        </nav>

        <div className="border-t border-slate-800 p-4 text-xs text-slate-300">
          <p className="font-semibold text-white">Safety &amp; Trust Policy</p>
          <p className="mt-1 leading-relaxed">
            High-impact dispatches require human approval. Unknown road segments
            are never labelled safe.
          </p>
        </div>
      </aside>
    </>
  )
}
