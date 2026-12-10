import React, { useEffect, useState } from 'react'
import { AlertTriangle, Package } from 'lucide-react'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function SupplyChainPage() {
  const { user } = useAuth()
  const [suppliers, setSuppliers] = useState([])
  const [inventory, setInventory] = useState([])
  const [error, setError] = useState('')

  async function loadSupply() {
    const [s, i] = await Promise.all([
      apiRequest('/api/v1/supply/suppliers'),
      apiRequest('/api/v1/supply/inventory'),
    ])
    setSuppliers(s)
    setInventory(i)
  }

  useEffect(() => {
    loadSupply().catch((e) => setError(e.message))
  }, [])

  async function handleRestock(item) {
    setError('')
    try {
      await apiRequest(`/api/v1/supply/inventory/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ quantity_available: item.quantity_available + 50 }),
      })
      loadSupply()
    } catch (err) {
      setError(err.message)
    }
  }

  const canManageStock = user && ['supplier', 'emergency_responder', 'verified_authority', 'administrator'].includes(user.role)

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-white">Emergency Supply Chain &amp; Inventory</h2>
        <p className="text-xs text-slate-300">Regional warehouses, unreserved stock, and automated shortage alerts (Simulated Demo Data).</p>
      </div>

      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {suppliers.map((s) => (
          <div key={s.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <h3 className="font-semibold text-white">{s.name}</h3>
            <p className="text-xs text-slate-300">Zone: {s.zone} • Node: {s.node_name} • {s.contact}</p>
          </div>
        ))}
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-sm" aria-label="Regional emergency supply inventory">
          <caption className="sr-only">Available and reserved emergency supplies across regional suppliers</caption>
          <thead className="border-b border-slate-800 bg-slate-950/60 text-xs uppercase text-slate-300">
            <tr>
              <th scope="col" className="px-4 py-3">Item</th>
              <th scope="col" className="px-4 py-3">Supplier</th>
              <th scope="col" className="px-4 py-3">Available</th>
              <th scope="col" className="px-4 py-3">Reserved</th>
              <th scope="col" className="px-4 py-3">Status</th>
              {canManageStock && <th scope="col" className="px-4 py-3">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {inventory.map((item) => (
              <tr key={item.id}>
                <td className="px-4 py-3 font-medium text-white">
                  <span className="inline-flex items-center gap-2">
                    <Package className="h-4 w-4 text-sky-300" aria-hidden="true" /> {item.item_name}
                  </span>
                </td>
                <td className="px-4 py-3 text-slate-200">{item.supplier_name}</td>
                <td className="px-4 py-3 text-slate-100">{item.net_available} {item.unit}</td>
                <td className="px-4 py-3 text-slate-300">{item.reserved_quantity} {item.unit}</td>
                <td className="px-4 py-3">
                  {item.is_shortage ? (
                    <span className="inline-flex items-center gap-1 rounded bg-red-500/20 px-2 py-0.5 text-xs font-semibold text-red-200">
                      <AlertTriangle className="h-3 w-3" aria-hidden="true" /> Shortage Alert
                    </span>
                  ) : (
                    <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-xs font-semibold text-emerald-200">
                      Stocked
                    </span>
                  )}
                </td>
                {canManageStock && (
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => handleRestock(item)}
                      className="rounded bg-sky-500/20 px-2.5 py-1 text-xs font-medium text-sky-200 hover:bg-sky-500/30"
                    >
                      +50 {item.unit}
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
