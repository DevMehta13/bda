"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

interface ZoneData {
  Zone: string;
  ZoneLabel?: string;
  total_deliveries: number;
  avg_delay_min: number;
  total_delay_min: number;
  delayed_count: number;
  peak_hour: number;
  overloaded_hours: number;
}

const ZONE_COLORS: Record<string, string> = {
  A: "#3b82f6",
  B: "#8b5cf6",
  C: "#f59e0b",
};

export default function ZoneDelayChart({ data }: { data: ZoneData[] }) {
  const sorted = [...data].sort((a, b) => a.Zone.localeCompare(b.Zone));

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <h3 className="text-lg font-semibold mb-1">Total Delay by Area</h3>
      <p className="text-gray-500 text-xs mb-4">
        Cumulative delay minutes across all deliveries
      </p>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={sorted} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="ZoneLabel"
            tick={{ fill: "#9ca3af", fontSize: 11 }}
          />
          <YAxis tick={{ fill: "#9ca3af", fontSize: 12 }} />
          <Tooltip
            contentStyle={{
              background: "#1f2937",
              border: "1px solid #374151",
              borderRadius: 8,
              color: "#f3f4f6",
              fontSize: 13,
            }}
            formatter={(value) => [`${value} min`, "Total Delay"]}
          />
          <Bar dataKey="total_delay_min" radius={[6, 6, 0, 0]}>
            {sorted.map((entry) => (
              <Cell
                key={entry.Zone}
                fill={ZONE_COLORS[entry.Zone] || "#6b7280"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {/* Summary cards below chart */}
      <div className="grid grid-cols-3 gap-3 mt-4">
        {sorted.map((z) => (
          <div
            key={z.Zone}
            className="bg-gray-800/50 rounded-lg p-3 text-center"
          >
            <p className="text-xs text-gray-400 uppercase">
              {z.ZoneLabel || `Zone ${z.Zone}`}
            </p>
            <p className="text-xl font-bold mt-1">{z.total_deliveries}</p>
            <p className="text-xs text-gray-500">
              deliveries &middot; avg {z.avg_delay_min}m delay
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
