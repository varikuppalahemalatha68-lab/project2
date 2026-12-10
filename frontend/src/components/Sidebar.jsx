import React from 'react'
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
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-slate-800 bg-slate-900/95 backdrop-blur transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-red-500/15 text-red-400 ring-1 ring-red-500/30">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">
                SurakshaGrid
              </h1>
              <p className="text-[11px] text-slate-400">
                Disaster AI &amp; Relief Ops
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const isActive = activeTab === item.id
            return (
              <button
                key={item.id}
                onClick={() => {
                  onSelectTab(item.id)
                  onClose()
                }}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition ${
                  isActive
                    ? 'bg-sky-500/15 text-sky-300 ring-1 ring-sky-500/30'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="font-medium">{item.label}</span>
                </span>
                <span className="h-2 w-2 rounded-full bg-emerald-400/80" />
              </button>
            )
          })}
        </nav>

        <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
          <p className="font-semibold text-slate-300">Safety &amp; Trust Policy</p>
          <p className="mt-1 leading-relaxed">
            High-impact dispatches require human approval. Unknown road segments
            are never labelled safe.
          </p>
        </div>
      </aside>
    </>
  )
}
