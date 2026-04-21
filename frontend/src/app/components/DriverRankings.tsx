"use client";

interface DriverData {
  DriverID: string;
  total_deliveries: number;
  avg_delay_min: number;
  delivered_count: number;
  delayed_count: number;
  primary_zone: string;
  deliveries_per_hour: number;
  on_time_pct: number;
}

function getPctColor(pct: number): string {
  if (pct >= 75) return "text-green-400";
  if (pct >= 60) return "text-yellow-400";
  return "text-red-400";
}

function getPctBg(pct: number): string {
  if (pct >= 75) return "bg-green-500";
  if (pct >= 60) return "bg-yellow-500";
  return "bg-red-500";
}

export default function DriverRankings({ data }: { data: DriverData[] }) {
  const sorted = [...data].sort((a, b) => b.on_time_pct - a.on_time_pct);
  const top5 = sorted.slice(0, 5);
  const bottom5 = sorted.slice(-5).reverse();

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <h3 className="text-lg font-semibold mb-1">Driver Performance</h3>
      <p className="text-gray-500 text-xs mb-4">
        Ranked by on-time delivery percentage
      </p>

      <div className="grid grid-cols-2 gap-4">
        {/* Top performers */}
        <div>
          <p className="text-xs text-green-400 font-medium uppercase tracking-wide mb-2">
            Top 5 Drivers
          </p>
          <ul className="space-y-2">
            {top5.map((d, i) => (
              <li
                key={d.DriverID}
                className="flex items-center gap-3 bg-gray-800/40 rounded-lg px-3 py-2"
              >
                <span className="text-xs text-gray-500 w-4">#{i + 1}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">
                      Driver {d.DriverID}
                    </span>
                    <span className={`text-sm font-bold ${getPctColor(d.on_time_pct)}`}>
                      {d.on_time_pct}%
                    </span>
                  </div>
                  <div className="w-full bg-gray-700 rounded-full h-1.5 mt-1">
                    <div
                      className={`h-1.5 rounded-full ${getPctBg(d.on_time_pct)}`}
                      style={{ width: `${d.on_time_pct}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    {d.total_deliveries} deliveries &middot; Zone {d.primary_zone} &middot; {d.deliveries_per_hour}/hr
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        {/* Bottom performers */}
        <div>
          <p className="text-xs text-red-400 font-medium uppercase tracking-wide mb-2">
            Needs Improvement
          </p>
          <ul className="space-y-2">
            {bottom5.map((d, i) => (
              <li
                key={d.DriverID}
                className="flex items-center gap-3 bg-gray-800/40 rounded-lg px-3 py-2"
              >
                <span className="text-xs text-gray-500 w-4">
                  #{sorted.length - 4 + i}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">
                      Driver {d.DriverID}
                    </span>
                    <span className={`text-sm font-bold ${getPctColor(d.on_time_pct)}`}>
                      {d.on_time_pct}%
                    </span>
                  </div>
                  <div className="w-full bg-gray-700 rounded-full h-1.5 mt-1">
                    <div
                      className={`h-1.5 rounded-full ${getPctBg(d.on_time_pct)}`}
                      style={{ width: `${d.on_time_pct}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    {d.total_deliveries} deliveries &middot; Zone {d.primary_zone} &middot; avg {d.avg_delay_min}m delay
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
