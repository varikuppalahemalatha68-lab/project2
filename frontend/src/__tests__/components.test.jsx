import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { describe, it, expect, vi } from 'vitest'
import { SeverityBadge, VerificationBadge } from '../components/Badges'
import ErrorBoundary from '../components/ErrorBoundary'
import Sidebar from '../components/Sidebar'
import TopBar from '../components/TopBar'
import AssistancePage from '../pages/AssistancePage'
import LogisticsPage from '../pages/LogisticsPage'
import { AuthProvider, hasAnyRole } from '../context/AuthContext'

function BrokenChild() {
  throw new Error('Simulated crash')
}

describe('Accessible UI Components & Contracts', () => {
  it('SeverityBadge communicates severity with text labels, not color alone', () => {
    render(
      <div>
        <SeverityBadge severity="Critical" />
        <SeverityBadge severity="Warning" />
        <SeverityBadge severity="Advisory" />
        <SeverityBadge severity="Informational" />
      </div>
    )
    expect(screen.getByText('CRITICAL')).toBeInTheDocument()
    expect(screen.getByText('WARNING')).toBeInTheDocument()
    expect(screen.getByText('ADVISORY')).toBeInTheDocument()
    expect(screen.getByText('INFO')).toBeInTheDocument()
  })

  it('VerificationBadge distinguishes verified, pending, and disputed states', () => {
    render(
      <div>
        <VerificationBadge status="verified" />
        <VerificationBadge status="pending" />
        <VerificationBadge status="disputed" />
      </div>
    )
    expect(screen.getByText('Verified')).toBeInTheDocument()
    expect(screen.getByText('Pending Review')).toBeInTheDocument()
    expect(screen.getByText('Disputed')).toBeInTheDocument()
  })

  it('Sidebar sets aria-current="page" on active tab and handles clicks', () => {
    const onSelectTab = vi.fn()
    const onClose = vi.fn()
    render(<Sidebar activeTab="alerts" onSelectTab={onSelectTab} isOpen={false} onClose={onClose} />)

    const alertsBtn = screen.getByRole('button', { name: /Early Warning Alerts/i })
    expect(alertsBtn).toHaveAttribute('aria-current', 'page')

    const mapBtn = screen.getByRole('button', { name: /SafeRoute Map/i })
    fireEvent.click(mapBtn)
    expect(onSelectTab).toHaveBeenCalledWith('saferoute')
  })

  it('TopBar renders simulation banner, labeled role selector, and API status', () => {
    render(
      <AuthProvider>
        <TopBar onOpenMenu={vi.fn()} backendStatus="connected" />
      </AuthProvider>
    )
    expect(screen.getByText(/SIMULATED DEMO DATA/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Select Demo Role/i)).toBeInTheDocument()
    expect(screen.getByText(/API: Connected/i)).toBeInTheDocument()
  })

  it('AssistancePage and LogisticsPage show accessible role prompts when unauthenticated', () => {
    render(
      <AuthProvider>
        <AssistancePage />
        <LogisticsPage />
      </AuthProvider>
    )
    expect(screen.getByText(/Citizen requests are private for your safety/i)).toBeInTheDocument()
    expect(screen.getByText(/access fleet tracking, delivery orders, and the Human-in-the-Loop/i)).toBeInTheDocument()
  })

  it('ErrorBoundary catches crashes and renders accessible recovery alert', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {})
    render(
      <ErrorBoundary>
        <BrokenChild />
      </ErrorBoundary>
    )
    expect(screen.getByRole('alert')).toHaveTextContent('Simulated crash')
    expect(screen.getByRole('button', { name: /Recover View/i })).toBeInTheDocument()
    spy.mockRestore()
  })

  it('hasAnyRole enforces role checks and administrator wildcard', () => {
    expect(hasAnyRole(null, ['supplier'])).toBe(false)
    expect(hasAnyRole({ role: 'general_public' }, ['supplier'])).toBe(false)
    expect(hasAnyRole({ role: 'supplier' }, ['supplier'])).toBe(true)
    expect(hasAnyRole({ role: 'administrator' }, ['supplier'])).toBe(true)
  })
})
