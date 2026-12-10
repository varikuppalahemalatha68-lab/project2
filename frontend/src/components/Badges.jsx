import React from 'react'
import {
  AlertOctagon,
  AlertTriangle,
  BellRing,
  Info,
  BadgeCheck,
  Clock,
  ShieldAlert,
} from 'lucide-react'

const SEVERITY_CONFIG = {
  Critical: {
    icon: AlertOctagon,
    classes: 'border-red-500/50 bg-red-500/15 text-red-200',
    prefix: 'CRITICAL',
  },
  Warning: {
    icon: AlertTriangle,
    classes: 'border-amber-500/50 bg-amber-500/15 text-amber-200',
    prefix: 'WARNING',
  },
  Advisory: {
    icon: BellRing,
    classes: 'border-sky-500/50 bg-sky-500/15 text-sky-200',
    prefix: 'ADVISORY',
  },
  Informational: {
    icon: Info,
    classes: 'border-slate-600 bg-slate-800/80 text-slate-200',
    prefix: 'INFO',
  },
}

export function SeverityBadge({ severity }) {
  const cfg = SEVERITY_CONFIG[severity] || SEVERITY_CONFIG.Informational
  const Icon = cfg.icon
  return (
    <span className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-bold uppercase ${cfg.classes}`}>
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{cfg.prefix}</span>
    </span>
  )
}

export function VerificationBadge({ status }) {
  if (status === 'verified') {
    return (
      <span className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-0.5 text-xs font-semibold text-emerald-200">
        <BadgeCheck className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Verified</span>
      </span>
    )
  }
  if (status === 'disputed') {
    return (
      <span className="inline-flex items-center gap-1 rounded bg-red-500/20 px-2 py-0.5 text-xs font-semibold text-red-200">
        <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Disputed</span>
      </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2 py-0.5 text-xs font-semibold text-amber-200">
      <Clock className="h-3.5 w-3.5" aria-hidden="true" />
      <span>Pending Review</span>
    </span>
  )
}
