"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { CargoMindAPI } from "@/services/api";

export default function TasksPage() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [status, setStatus] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const qs = status ? `?task_status=${status}&page_size=60` : "?page_size=60";
    CargoMindAPI.tasks(qs.replace("task_status", "status"))
      .then((res) => setTasks(res.items || []))
      .catch((e) => setError(e.message));
  }, [status]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Operational Tasks</h1>
          <p className="text-sm text-slate-500">Follow-up actions linked to disrupted or at-risk shipments</p>
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
          <option value="">All Statuses</option>
          <option value="OPEN">OPEN</option>
          <option value="IN_PROGRESS">IN_PROGRESS</option>
          <option value="WAITING_EXTERNAL">WAITING_EXTERNAL</option>
          <option value="COMPLETED">COMPLETED</option>
        </select>
      </div>

      {error && <div className="p-4 text-sm text-amber-900 bg-amber-50 rounded-lg">{error}</div>}

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2 text-left">Task ID</th>
              <th className="px-4 py-2 text-left">Shipment</th>
              <th className="px-4 py-2 text-left">Type</th>
              <th className="px-4 py-2 text-left">Title</th>
              <th className="px-4 py-2 text-left">Priority</th>
              <th className="px-4 py-2 text-left">Owner</th>
              <th className="px-4 py-2 text-left">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {tasks.map((t) => (
              <tr key={t.task_id} className="hover:bg-slate-50">
                <td className="px-4 py-2 font-mono text-xs">{t.task_id}</td>
                <td className="px-4 py-2">
                  <Link href={`/shipments/${t.shipment_id}`} className="text-blue-600 hover:underline">{t.shipment_id}</Link>
                </td>
                <td className="px-4 py-2 text-xs">{t.task_type}</td>
                <td className="px-4 py-2">{t.title}</td>
                <td className="px-4 py-2">{t.priority}</td>
                <td className="px-4 py-2">{t.assigned_to}</td>
                <td className="px-4 py-2"><span className="px-2 py-0.5 rounded bg-slate-100 text-xs">{t.task_status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
