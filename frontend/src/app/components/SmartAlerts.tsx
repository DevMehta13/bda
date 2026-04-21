"use client";

interface RiskData {
  Zone: string;
  ZoneLabel?: string;
  Hour: number;
  delivery_count: number;
  avg_delay_min: number;
  max_delay_min: number;
  delayed_count: number;
  risk_level: "HIGH" | "MEDIUM" | "LOW";
  risk_score: number;
}

const RISK_STYLES = {
  HIGH: {
    border: "border-red-500/50",
    bg: "bg-red-500/10",
    badge: "bg-red-500 text-white",
    icon: "!",
  },
  MEDIUM: {
    border: "border-yellow-500/50",
    bg: "bg-yellow-500/10",
    badge: "bg-yellow-500 text-black",
    icon: "~",
  },
  LOW: {
    border: "border-green-500/30",
    bg: "bg-green-500/5",
    badge: "bg-green-600 text-white",
    icon: "",
  },
};

function formatHour(h: number): string {
  if (h === 0) return "12 AM";
  if (h === 12) return "12 PM";
  return h < 12 ? `${h} AM` : `${h - 12} PM`;
}

export default function SmartAlerts({ data }: { data: RiskData[] }) {
  // Show HIGH and MEDIUM risks only, sorted by risk_score desc then avg_delay desc
  const alerts = data
    .filter((d) => d.risk_level !== "LOW")
    .sort((a, b) => b.risk_score - a.risk_score || b.avg_delay_min - a.avg_delay_min);

  const highCount = alerts.filter((a) => a.risk_level === "HIGH").length;
  const medCount = alerts.filter((a) => a.risk_level === "MEDIUM").length;

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <div className="flex items-center justify-between mb-1">
        <h3 className="text-lg font-semibold">Smart Alerts</h3>
        <div className="flex items-center gap-2 text-xs">
          {highCount > 0 && (
            <span className="bg-red-500 text-white px-2 py-0.5 rounded-full font-medium">
              {highCount} HIGH
            </span>
          )}
          {medCount > 0 && (
            <span className="bg-yellow-500 text-black px-2 py-0.5 rounded-full font-medium">
              {medCount} MEDIUM
            </span>
          )}
        </div>
      </div>
      <p className="text-gray-500 text-xs mb-4">
        Delay risk predictions by zone and hour
      </p>

      {alerts.length === 0 ? (
        <p className="text-green-400 text-sm">All clear - no elevated risk detected.</p>
      ) : (
        <div className="space-y-2 max-h-80 overflow-y-auto">
          {alerts.map((a) => {
            const style = RISK_STYLES[a.risk_level];
            return (
              <div
                key={`${a.Zone}-${a.Hour}`}
                className={`flex items-start gap-3 border ${style.border} ${style.bg} rounded-lg px-4 py-3`}
              >
                <span
                  className={`${style.badge} text-xs font-bold px-2 py-0.5 rounded shrink-0 mt-0.5`}
                >
                  {a.risk_level}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium">
                    {a.ZoneLabel || `Zone ${a.Zone}`} at {formatHour(a.Hour)}
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {a.delivery_count} deliveries &middot; avg delay{" "}
                    <span className="text-gray-300 font-medium">
                      {a.avg_delay_min}m
                    </span>{" "}
                    &middot; max {a.max_delay_min}m &middot; {a.delayed_count}{" "}
                    delayed
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
