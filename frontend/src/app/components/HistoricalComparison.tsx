"use client";

import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { fetchHistorical, type HistoricalData } from "@/lib/api";

type Metric = "avg_delay_minutes" | "total_deliveries";

interface Props {
  zoneNames: string[];
}

export default function HistoricalComparison({ zoneNames }: Props) {
  const [data, setData] = useState<HistoricalData | null>(null);
  const [metric, setMetric] = useState<Metric>("avg_delay_minutes");
  const [zone, setZone] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchHistorical(7, zone || undefined)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [zone]);

  if (loading) {
    return (
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
        <p className="text-gray-500 text-sm">Loading historical data...</p>
      </div>
    );
  }

  if (!data || (data.current_period.length === 0 && data.previous_period.length === 0)) {
    return (
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
        <p className="text-gray-500 text-sm">No historical snapshot data available. Switch city to generate.</p>
      </div>
    );
  }

  const metricLabel = metric === "avg_delay_minutes" ? "Avg Delay (min)" : "Total Deliveries";

  // Merge current and previous into aligned chart data by day index
  const maxLen = Math.max(data.current_period.length, data.previous_period.length);
  const chartData = [];
  for (let i = 0; i < maxLen; i++) {
    const current = data.current_period[i];
    const previous = data.previous_period[i];
    chartData.push({
      day: current?.date?.slice(5) || previous?.date?.slice(5) || `Day ${i + 1}`,
      "This Week": current?.[metric] ?? null,
      "Last Week": previous?.[metric] ?? null,
    });
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">Historical Comparison</h3>
        <div className="flex items-center gap-3">
          {/* Zone filter */}
          <select
            value={zone}
            onChange={(e) => setZone(e.target.value)}
            className="bg-gray-800 border border-gray-700 text-gray-200 text-xs rounded-lg px-2 py-1 focus:outline-none"
          >
            <option value="">All Zones</option>
            {zoneNames.map((z) => (
              <option key={z} value={z}>Zone {z}</option>
            ))}
          </select>

          {/* Metric toggle */}
          <div className="flex rounded-lg overflow-hidden border border-gray-700">
            <button
              onClick={() => setMetric("avg_delay_minutes")}
              className={`text-xs px-3 py-1 transition-colors ${
                metric === "avg_delay_minutes"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700"
              }`}
            >
              Avg Delay
            </button>
            <button
              onClick={() => setMetric("total_deliveries")}
              className={`text-xs px-3 py-1 transition-colors ${
                metric === "total_deliveries"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700"
              }`}
            >
              Deliveries
            </button>
          </div>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="day" tick={{ fill: "#9ca3af", fontSize: 11 }} />
          <YAxis tick={{ fill: "#9ca3af", fontSize: 11 }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1f2937",
              border: "1px solid #374151",
              borderRadius: 8,
              fontSize: 12,
            }}
            labelStyle={{ color: "#e5e7eb" }}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line
            type="monotone"
            dataKey="This Week"
            stroke="#3b82f6"
            strokeWidth={2}
            dot={{ r: 3 }}
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="Last Week"
            stroke="#6b7280"
            strokeWidth={2}
            strokeDasharray="6 4"
            dot={{ r: 3 }}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>

      <p className="text-gray-500 text-xs mt-2 text-center">
        {metricLabel}: This Week (solid blue) vs Last Week (dashed gray)
      </p>
    </div>
  );
}
