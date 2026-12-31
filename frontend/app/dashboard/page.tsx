"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, CheckCircle2, Clock, Package, ShieldAlert, Truck } from "lucide-react";
import { CargoMindAPI } from "@/services/api";

const RISK_COLORS: Record<string, string> = {
  HIGH: "#dc2626",
  MEDIUM: "#f59e0b",
  LOW: "#10b981",
};

export default function DashboardPage() {
  const [data, setData] = useState<any>(null);
  const [carriers, setCarriers] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([CargoMindAPI.overview(), CargoMindAPI.carriers()])
      .then(([ov, cr]) => {
        setData(ov);
        setCarriers(cr.carriers || []);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
        <div className="font-semibold mb-1">Authentication or backend required</div>
        <p>{error}</p>
        <Link href="/settings" className="inline-block mt-3 text-blue-700 font-medium underline">
          Go to Settings to sign in with a demo role →
        </Link>
      </div>
    );
  }

  if (!data) {
    return <div className="text-sm text-slate-500 py-12 text-center">Loading CargoMind overview…</div>;
  }

  const kpis = [
    { label: "Total Shipments", value: data.total_shipments, icon: Package, color: "text-slate-900" },
    { label: "In Transit", value: data.in_transit, icon: Truck, color: "text-blue-600" },
    { label: "Delivered", value: data.delivered, icon: CheckCircle2, color: "text-emerald-600" },
    { label: "Delayed", value: data.delayed, icon: Clock, color: "text-amber-600" },
    { label: "Customs Holds", value: data.customs_hold, icon: ShieldAlert, color: "text-orange-600" },
    { label: "High-Risk Active", value: data.high_risk_shipments, icon: AlertTriangle, color: "text-red-600" },
    { label: "Open Tasks", value: data.open_tasks, icon: Clock, color: "text-indigo-600" },
    { label: "On-Time Delivery", value: `${data.on_time_delivery_pct}%`, icon: CheckCircle2, color: "text-emerald-700" },
  ];

  const riskChartData = Object.entries(data.risk_distribution || {}).map(([name, value]) => ({
    name,
    value,
  }));
  const statusChartData = Object.entries(data.status_distribution || {}).map(([name, value]) => ({
    name,
    value,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Operations Dashboard</h1>
        <p className="text-sm text-slate-500">
          Real-time snapshot anchored to <code className="text-slate-700">{data.snapshot_timestamp}</code> · Heuristic SOP-007 risk scoring (not ML probability)
        </p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                <span>{k.label}</span>
                <Icon className="w-4 h-4 text-slate-400" />
              </div>
              <div className={`text-2xl font-bold mt-2 ${k.color}`}>{k.value}</div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-3">Shipment Status Breakdown</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statusChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-3">Critical Delay Rate by Carrier (%)</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={carriers.slice(0, 6)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="carrier" width={115} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="critical_delay_rate_pct" fill="#dc2626" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-3">Active Risk Distribution (SOP-007)</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={riskChartData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={75} label>
                  {riskChartData.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || "#64748b"} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Top High-Risk Active Shipments</h2>
          <Link href="/shipments" className="text-xs font-medium text-blue-600 hover:underline">
            View all shipments →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
              <tr>
                <th className="px-4 py-2.5 text-left">Shipment</th>
                <th className="px-4 py-2.5 text-left">Customer</th>
                <th className="px-4 py-2.5 text-left">Tier</th>
                <th className="px-4 py-2.5 text-left">Carrier</th>
                <th className="px-4 py-2.5 text-left">Status</th>
                <th className="px-4 py-2.5 text-right">Raw Risk Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data.top_high_risk || []).map((s: any) => (
                <tr key={s.shipment_id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium">
                    <Link href={`/shipments/${s.shipment_id}`} className="text-blue-600 hover:underline">
                      {s.shipment_id}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5">{s.customer_name}</td>
                  <td className="px-4 py-2.5">{s.service_tier}</td>
                  <td className="px-4 py-2.5">{s.carrier}</td>
                  <td className="px-4 py-2.5">
                    <span className="inline-flex px-2 py-0.5 rounded-full text-xs font-medium bg-red-50 text-red-700 border border-red-200">
                      {s.status}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold text-red-700">{s.raw_risk_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
