"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { CargoMindAPI } from "@/services/api";

export default function ShipmentDetailPage() {
  const params = useParams();
  const id = String(params?.id || "");
  const [detail, setDetail] = useState<any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    Promise.all([CargoMindAPI.shipmentDetail(id), CargoMindAPI.shipmentEvents(id)])
      .then(([d, ev]) => {
        setDetail(d);
        setEvents(ev.events || []);
      })
      .catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="p-4 text-sm text-red-700 bg-red-50 rounded-lg">{error}</div>;
  if (!detail) return <div className="p-8 text-sm text-slate-500">Loading shipment {id}…</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Link href="/shipments" className="text-xs text-blue-600 hover:underline">← Back to Shipments</Link>
          <h1 className="text-2xl font-semibold text-slate-900 mt-1">{detail.shipment_id}</h1>
          <p className="text-sm text-slate-500">
            {detail.origin_city}, {detail.origin_country} → {detail.destination_city}, {detail.destination_country} · {detail.carrier} ({detail.transport_mode})
          </p>
        </div>
        <span className="px-3 py-1 rounded-full text-sm font-semibold bg-slate-900 text-white">
          {detail.status}
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-2 text-sm">
          <h2 className="font-semibold text-slate-900">Shipment & SLA Summary</h2>
          <div><strong>Customer:</strong> {detail.customer.customer_name} ({detail.customer.service_tier})</div>
          <div><strong>Tracking Ref:</strong> <code>{detail.tracking_reference}</code></div>
          <div><strong>Promised Delivery:</strong> <code>{detail.promised_delivery_at}</code></div>
          <div><strong>Current ETA:</strong> <code>{detail.current_eta}</code></div>
          <div><strong>Actual Delivery:</strong> <code>{detail.actual_delivery_at || "NULL (not delivered)"}</code></div>
          <div><strong>Product / Weight:</strong> {detail.product_category} · {detail.weight_kg} kg</div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 text-sm">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-slate-900">SOP-007 Heuristic Risk Score</h2>
            <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
              detail.risk.risk_category === "HIGH" ? "bg-red-100 text-red-700" :
              detail.risk.risk_category === "MEDIUM" ? "bg-amber-100 text-amber-800" :
              "bg-emerald-100 text-emerald-700"
            }`}>
              {detail.risk.raw_risk_score} · {detail.risk.risk_category}
            </span>
          </div>
          <p className="text-xs text-slate-500 italic">{detail.risk.disclaimer}</p>
          <ul className="space-y-1.5">
            {detail.risk.triggered_factors.map((f: any) => (
              <li key={f.rule} className="flex items-start justify-between gap-2 text-xs">
                <span className={f.triggered ? "font-medium text-slate-900" : "text-slate-400"}>
                  {f.triggered ? "●" : "○"} {f.rule}
                </span>
                <span className={f.triggered ? "font-bold text-red-600" : "text-slate-400"}>
                  {f.triggered ? `+${f.points}` : "+0"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <h2 className="font-semibold text-slate-900 mb-4">Chronological Tracking Timeline ({events.length} events)</h2>
        <ol className="relative border-l border-slate-200 ml-3 space-y-4">
          {events.map((ev) => (
            <li key={ev.event_id} className="ml-5">
              <div className="absolute -left-1.5 mt-1.5 w-3 h-3 rounded-full bg-blue-600 border-2 border-white" />
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-900">{ev.event_type}</span>
                <span className="text-[11px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">{ev.source}</span>
                <span className="text-xs text-slate-400">{ev.event_time}</span>
              </div>
              <div className="text-sm text-slate-700 mt-0.5">{ev.description}</div>
              <div className="text-xs text-slate-500">{ev.location_city}, {ev.location_country}</div>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
