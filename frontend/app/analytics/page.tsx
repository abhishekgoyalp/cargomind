"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CargoMindAPI } from "@/services/api";

export default function AnalyticsPage() {
  const [perf, setPerf] = useState<any>(null);
  const [carriers, setCarriers] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([CargoMindAPI.deliveryPerformance(), CargoMindAPI.carriers()])
      .then(([p, c]) => {
        setPerf(p);
        setCarriers(c.carriers || []);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="p-4 text-sm text-amber-900 bg-amber-50 rounded-lg">{error}</div>;
  if (!perf) return <div className="p-8 text-sm text-slate-500">Loading analytics…</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Analytics & SLA Performance</h1>
        <p className="text-sm text-slate-500">Carrier delay rates, mode transit duration, and SLA breach hotspots</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="text-sm font-semibold mb-3">On-Time Delivery (%) by Service Tier</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perf.by_service_tier}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="service_tier" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="on_time_delivery_pct" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h2 className="text-sm font-semibold mb-3">Average Delivery Days by Transport Mode</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perf.by_transport_mode}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="transport_mode" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avg_delivery_days" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <div className="px-4 py-3 border-b border-slate-200 text-sm font-semibold">Carrier Comparison</div>
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2 text-left">Carrier</th>
              <th className="px-4 py-2 text-right">Total</th>
              <th className="px-4 py-2 text-right">Delayed</th>
              <th className="px-4 py-2 text-right">Disruption %</th>
              <th className="px-4 py-2 text-right">Critical Delay %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {carriers.map((c) => (
              <tr key={c.carrier}>
                <td className="px-4 py-2 font-medium">{c.carrier}</td>
                <td className="px-4 py-2 text-right">{c.total_shipments}</td>
                <td className="px-4 py-2 text-right">{c.delayed}</td>
                <td className="px-4 py-2 text-right">{c.disruption_rate_pct}%</td>
                <td className="px-4 py-2 text-right font-semibold text-red-700">{c.critical_delay_rate_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
