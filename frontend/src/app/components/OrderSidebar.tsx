"use client";

import { useEffect, useRef } from "react";
import type { DriverUpdate } from "@/lib/websocket";

const RISK_STYLES: Record<string, string> = {
  green: "border-green-500 bg-green-500/10",
  yellow: "border-yellow-500 bg-yellow-500/10",
  red: "border-red-500 bg-red-500/10",
};

const RISK_DOT: Record<string, string> = {
  green: "bg-green-500",
  yellow: "bg-yellow-500",
  red: "bg-red-500",
};

const STATUS_BADGE: Record<string, { label: string; cls: string }> = {
  en_route: { label: "Delivering", cls: "bg-blue-900/50 text-blue-300" },
  picking_up: { label: "Picking up", cls: "bg-purple-900/50 text-purple-300" },
  idle: { label: "Idle", cls: "bg-gray-800 text-gray-500" },
};

interface Props {
  drivers: DriverUpdate[];
  selectedDriverId: number | null;
  highlightDriverId: number | null;
  onSelect: (driver: DriverUpdate) => void;
}

export default function OrderSidebar({ drivers, selectedDriverId, highlightDriverId, onSelect }: Props) {
  const itemRefs = useRef<Map<number, HTMLLIElement>>(new Map());

  // Scroll to highlighted driver
  useEffect(() => {
    if (highlightDriverId !== null) {
      const el = itemRefs.current.get(highlightDriverId);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  }, [highlightDriverId]);

  const activeCount = drivers.filter((d) => d.status !== "idle").length;
  const idleCount = drivers.length - activeCount;

  // Sort: red first, then yellow, then green; idle always last
  const sorted = [...drivers].sort((a, b) => {
    if (a.status === "idle" && b.status !== "idle") return 1;
    if (a.status !== "idle" && b.status === "idle") return -1;
    const order: Record<string, number> = { red: 0, yellow: 1, green: 2 };
    return (order[a.risk] ?? 2) - (order[b.risk] ?? 2);
  });

  return (
    <aside className="w-80 bg-gray-900 border-l border-gray-800 overflow-y-auto">
      <div className="p-4 border-b border-gray-800">
        <h2 className="text-lg font-semibold">Fleet Status</h2>
        <p className="text-gray-500 text-sm mt-1">
          <span className="text-gray-300 font-medium">{activeCount}</span> active
          <span className="mx-1.5">&middot;</span>
          <span className="text-gray-500">{idleCount} idle</span>
          <span className="mx-1.5">&middot;</span>
          {drivers.length} total
        </p>
      </div>
      <ul className="divide-y divide-gray-800">
        {sorted.map((d) => {
          const isIdle = d.status === "idle";
          const badge = STATUS_BADGE[d.status] || STATUS_BADGE.en_route;

          return (
            <li
              key={d.driver_id}
              ref={(el) => { if (el) itemRefs.current.set(d.driver_id, el); }}
              onClick={() => onSelect(d)}
              className={`p-3 cursor-pointer hover:bg-gray-800/50 border-l-2 ${
                isIdle ? "border-gray-700 bg-gray-900/50" : RISK_STYLES[d.risk]
              } ${
                selectedDriverId === d.driver_id ? "bg-gray-800" : ""
              } ${highlightDriverId === d.driver_id ? "search-highlight" : ""} ${
                isIdle ? "opacity-60" : ""
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`font-medium text-sm ${isIdle ? "text-gray-500" : ""}`}>
                  {d.driver_name}
                </span>
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] px-1.5 py-0.5 rounded ${badge.cls}`}>
                    {badge.label}
                  </span>
                  {!isIdle && (
                    <span className={`w-2.5 h-2.5 rounded-full ${RISK_DOT[d.risk]}`} />
                  )}
                </div>
              </div>
              {!isIdle ? (
                <>
                  <p className="text-xs text-gray-400 mt-1">
                    {d.tracking_number} &middot; Zone {d.zone}
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    SLA: {new Date(d.sla_deadline).toLocaleTimeString()}
                  </p>
                  {d.eta_minutes != null && d.eta_minutes > 0 && (
                    <p className={`text-xs mt-0.5 font-medium ${
                      new Date(d.eta_time) > new Date(d.sla_deadline)
                        ? "text-red-400"
                        : "text-blue-400"
                    }`}>
                      ETA: {d.eta_minutes} min ({new Date(d.eta_time).toLocaleTimeString()})
                    </p>
                  )}
                </>
              ) : (
                <p className="text-xs text-gray-600 mt-1">
                  Zone {d.zone} &middot; Waiting for order
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
