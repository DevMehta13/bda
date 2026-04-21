"use client";

import type { LiveStats } from "@/lib/api";

interface Props {
  stats: LiveStats | null;
}

export default function LiveStatsBar({ stats }: Props) {
  if (!stats) return null;

  const items = [
    { label: "Delivered Today", value: stats.total_delivered_today, color: "text-green-400" },
    { label: "Avg Delay", value: `${stats.avg_delivery_minutes} min`, color: "text-blue-400" },
    { label: "Success Rate", value: `${stats.success_rate}%`, color: "text-emerald-400" },
    { label: "Active", value: stats.total_active, color: "text-yellow-400" },
    { label: "Pending", value: stats.total_pending, color: "text-gray-400" },
  ];

  return (
    <div className="bg-gray-900/90 border-b border-gray-800 px-6 py-1.5 flex items-center justify-center gap-8 text-xs shrink-0">
      {items.map((item) => (
        <span key={item.label} className="flex items-center gap-1.5">
          <span className="text-gray-500">{item.label}:</span>
          <span className={`font-semibold ${item.color}`}>{item.value}</span>
        </span>
      ))}
    </div>
  );
}
