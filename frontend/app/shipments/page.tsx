"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { CargoMindAPI } from "@/services/api";

export default function ShipmentsPage() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [mode, setMode] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (status) params.set("status", status);
    if (mode) params.set("transport_mode", mode);
    params.set("page_size", "30");
    CargoMindAPI.shipments(`?${params.toString()}`)
      .then((res) => {
        setItems(res.items || []);
        setTotal(res.total || 0);
        setError(null);
      })
      .catch((e) => setError(e.message));
  };

  useEffect(() => {
    load();
  }, [status, mode]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Shipments</h1>
          <p className="text-sm text-slate-500">{total} matching records</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()}
            placeholder="Search ID, carrier, city…"
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          />
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
            <option value="">All Statuses</option>
            <option value="BOOKED">BOOKED</option>
            <option value="IN_TRANSIT">IN_TRANSIT</option>
            <option value="DELAYED">DELAYED</option>
            <option value="CUSTOMS_HOLD">CUSTOMS_HOLD</option>
            <option value="EXCEPTION">EXCEPTION</option>
            <option value="DELIVERED">DELIVERED</option>
          </select>
          <select value={mode} onChange={(e) => setMode(e.target.value)} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
            <option value="">All Modes</option>
            <option value="AIR">AIR</option>
            <option value="OCEAN">OCEAN</option>
            <option value="ROAD">ROAD</option>
            <option value="RAIL">RAIL</option>
          </select>
          <button onClick={load} className="px-4 py-2 text-sm font-medium bg-blue-600 text-white rounded-lg hover:bg-blue-700">
            Search
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          {error} · <Link href="/settings" className="underline">Sign in first</Link>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2.5 text-left">ID</th>
              <th className="px-4 py-2.5 text-left">Customer</th>
              <th className="px-4 py-2.5 text-left">Route</th>
              <th className="px-4 py-2.5 text-left">Mode</th>
              <th className="px-4 py-2.5 text-left">Carrier</th>
              <th className="px-4 py-2.5 text-left">Status</th>
              <th className="px-4 py-2.5 text-left">Priority</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {items.map((s) => (
              <tr key={s.shipment_id} className="hover:bg-slate-50">
                <td className="px-4 py-2.5 font-medium">
                  <Link href={`/shipments/${s.shipment_id}`} className="text-blue-600 hover:underline">
                    {s.shipment_id}
                  </Link>
                </td>
                <td className="px-4 py-2.5">{s.customer_name}</td>
                <td className="px-4 py-2.5">{s.origin_city} → {s.destination_city}</td>
                <td className="px-4 py-2.5">{s.transport_mode}</td>
                <td className="px-4 py-2.5">{s.carrier}</td>
                <td className="px-4 py-2.5">
                  <span className="inline-flex px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-800">
                    {s.status}
                  </span>
                </td>
                <td className="px-4 py-2.5">{s.priority}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
