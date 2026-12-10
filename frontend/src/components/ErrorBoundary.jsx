import React from 'react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'Unexpected UI error' }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="m-6 rounded-xl border border-red-500/40 bg-red-500/10 p-6 text-red-100">
          <h2 className="text-lg font-bold">Something went wrong</h2>
          <p className="mt-1 text-sm">{this.state.message}</p>
          <button
            type="button"
            onClick={() => this.setState({ hasError: false, message: '' })}
            className="mt-4 rounded-lg bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-300"
          >
            Recover View
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
