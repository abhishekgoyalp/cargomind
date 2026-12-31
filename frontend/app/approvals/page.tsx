"use client";

import { useEffect, useState } from "react";
import { CargoMindAPI, getStoredPermissions } from "@/services/api";

export default function ApprovalsPage() {
  const [drafts, setDrafts] = useState<any[]>([]);
  const [filter, setFilter] = useState("PENDING_APPROVAL");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const canApprove = getStoredPermissions().includes("notifications:approve");

  const load = () => {
    CargoMindAPI.notifications(`?approval_status=${filter}&page_size=50`)
      .then((res) => {
        setDrafts(res.items || []);
        setError(null);
      })
      .catch((e) => setError(e.message));
  };

  useEffect(() => {
    load();
  }, [filter]);

  const act = async (id: string, kind: "approve" | "reject") => {
    setMsg(null);
    setError(null);
    try {
      if (kind === "approve") await CargoMindAPI.approveDraft(id, "Reviewed via CargoMind UI");
      else await CargoMindAPI.rejectDraft(id, "Rejected via CargoMind UI");
      setMsg(`Draft ${id} marked ${kind === "approve" ? "APPROVED" : "REJECTED"} (draft-only; nothing transmitted).`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Human-in-the-Loop Approvals</h1>
          <p className="text-sm text-slate-500">
            Draft-only customer communications (SOP-004 / SOP-009). Only <strong>MANAGER</strong> or <strong>ADMIN</strong> can approve/reject.
          </p>
        </div>
        <select value={filter} onChange={(e) => setFilter(e.target.value)} className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white">
          <option value="PENDING_APPROVAL">PENDING_APPROVAL</option>
          <option value="APPROVED">APPROVED</option>
          <option value="REJECTED">REJECTED</option>
        </select>
      </div>

      {msg && <div className="p-3 text-sm bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg">{msg}</div>}
      {error && <div className="p-3 text-sm bg-red-50 border border-red-200 text-red-700 rounded-lg">{error}</div>}

      <div className="grid gap-4">
        {drafts.map((d) => (
          <div key={d.draft_id} className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-sm font-semibold text-slate-900">
                {d.draft_id} · {d.shipment_id} ({d.customer_name} · {d.service_tier})
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200">
                {d.approval_status} · {d.channel}
              </span>
            </div>
            <div className="text-xs text-slate-500">
              To: {d.recipient} · Subject: <strong>{d.subject}</strong>
              {d.created_at && (
                <span className="ml-2 text-slate-400">
                  · Created: {new Date(d.created_at).toLocaleString()}
                </span>
              )}
              {d.approved_by && (
                <span className="ml-2 text-slate-500">
                  · Reviewed by: <strong>{d.approved_by}</strong>
                </span>
              )}
            </div>
            <div className="text-sm text-slate-700 bg-slate-50 rounded-lg p-3 whitespace-pre-wrap border border-slate-100">
              {d.body}
            </div>
            {d.approval_status === "PENDING_APPROVAL" && canApprove && (
              <div className="flex gap-2 pt-1">
                <button onClick={() => act(d.draft_id, "approve")} className="px-3 py-1.5 text-xs font-medium bg-emerald-600 text-white rounded-lg hover:bg-emerald-700">
                  Approve (Draft-Only)
                </button>
                <button onClick={() => act(d.draft_id, "reject")} className="px-3 py-1.5 text-xs font-medium bg-red-600 text-white rounded-lg hover:bg-red-700">
                  Reject
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
