import React, { useEffect, useState } from 'react'
import { AlertTriangle, Package } from 'lucide-react'
import { apiRequest } from '../services/api'

export default function SupplyChainPage() {
  const [suppliers, setSuppliers] = useState([])
  const [inventory, setInventory] = useState([])

  useEffect(() => {
    Promise.all([
      apiRequest('/api/v1/supply/suppliers'),
      apiRequest('/api/v1/supply/inventory'),
    ]).then(([s, i]) => {
      setSuppliers(s)
      setInventory(i)
    })
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-white">Emergency Supply Chain &amp; Inventory</h2>
        <p className="text-xs text-slate-400">Regional warehouses, unreserved stock, and automated shortage alerts (Simulated Demo Data).</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {suppliers.map((s) => (
          <div key={s.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <h3 className="font-semibold text-white">{s.name}</h3>
            <p className="text-xs text-slate-400">Zone: {s.zone} • Node: {s.node_name} • {s.contact}</p>
          </div>
        ))}
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 bg-slate-950/60 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-3">Item</th>
              <th className="px-4 py-3">Supplier</th>
              <th className="px-4 py-3">Available</th>
              <th className="px-4 py-3">Reserved</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {inventory.map((item) => (
              <tr key={item.id}>
                <td className="px-4 py-3 font-medium text-white flex items-center gap-2">
                  <Package className="h-4 w-4 text-sky-400" /> {item.item_name}
                </td>
                <td className="px-4 py-3 text-slate-300">{item.supplier_name}</td>
                <td className="px-4 py-3 text-slate-200">{item.net_available} {item.unit}</td>
                <td className="px-4 py-3 text-slate-400">{item.reserved_quantity} {item.unit}</td>
                <td className="px-4 py-3">
                  {item.is_shortage ? (
                    <span className="inline-flex items-center gap-1 rounded bg-red-500/20 px-2 py-0.5 text-xs font-semibold text-red-300">
                      <AlertTriangle className="h-3 w-3" /> Shortage Alert
                    </span>
                  ) : (
                    <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-xs font-semibold text-emerald-300">
                      Stocked
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
