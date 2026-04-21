"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import ZoneDelayChart from "../components/ZoneDelayChart";
import DriverRankings from "../components/DriverRankings";
import SmartAlerts from "../components/SmartAlerts";
import HistoricalComparison from "../components/HistoricalComparison";

type LoadState = "idle" | "loading" | "done" | "error";

export default function AnalyticsPage() {
  const [zones, setZones] = useState<any[]>([]);
  const [drivers, setDrivers] = useState<any[]>([]);
  const [risks, setRisks] = useState<any[]>([]);
  const [loadState, setLoadState] = useState<LoadState>("idle");
  const [pipelineState, setPipelineState] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [cityName, setCityName] = useState<string>("");
  const [zoneLabels, setZoneLabels] = useState<Record<string, string>>({});

  // Fetch current city info
  useEffect(() => {
    fetch("/api/cities/current")
      .then((r) => r.json())
      .then((data) => {
        setCityName(data.name);
        setZoneLabels(data.zone_labels || {});
      })
      .catch(() => {});
  }, []);

  // Map zone codes to labels for display
  function zoneLabel(code: string): string {
    return zoneLabels[code] || `Zone ${code}`;
  }

  // Enrich data with zone labels
  function enrichZones(data: any[]): any[] {
    return data.map((d) => ({ ...d, ZoneLabel: zoneLabel(d.Zone) }));
  }

  function enrichRisks(data: any[]): any[] {
    return data.map((d) => ({ ...d, ZoneLabel: zoneLabel(d.Zone) }));
  }

  async function fetchAnalytics() {
    setLoadState("loading");
    setError(null);
    try {
      const [zRes, dRes, rRes] = await Promise.all([
        fetch("/api/analytics/zones"),
        fetch("/api/analytics/drivers"),
        fetch("/api/analytics/delay-risk"),
      ]);

      if (!zRes.ok || !dRes.ok || !rRes.ok) {
        throw new Error("Analytics data not available. Run the pipeline first.");
      }

      setZones(await zRes.json());
      setDrivers(await dRes.json());
      setRisks(await rRes.json());
      setLoadState("done");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch analytics");
      setLoadState("error");
    }
  }

  async function runPipeline() {
    setPipelineState("Exporting to HDFS...");
    try {
      let res = await fetch("/api/export-to-hdfs", { method: "POST" });
      if (!res.ok) throw new Error("HDFS export failed");

      setPipelineState("Running MapReduce...");
      res = await fetch("/api/run-mapreduce", { method: "POST" });
      if (!res.ok) throw new Error("MapReduce failed");

      const sparkJobs = [
        "zone_analytics",
        "driver_utilization",
        "route_efficiency",
        "delay_prediction",
      ];
      for (const job of sparkJobs) {
        setPipelineState(`Running Spark: ${job}...`);
        res = await fetch(`/api/run-spark/${job}`, { method: "POST" });
        if (!res.ok) throw new Error(`Spark job ${job} failed`);
      }

      setPipelineState("Refreshing dashboard...");
      await fetchAnalytics();
      setPipelineState("");
    } catch (e) {
      setPipelineState("");
      setError(e instanceof Error ? e.message : "Pipeline failed");
    }
  }

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const totalDeliveries = zones.reduce((s, z) => s + (z.total_deliveries || 0), 0);
  const totalDelay = zones.reduce((s, z) => s + (z.total_delay_min || 0), 0);
  const avgDelay = totalDeliveries > 0 ? (totalDelay / totalDeliveries).toFixed(1) : "0";
  const highRisks = risks.filter((r) => r.risk_level === "HIGH").length;

  return (
    <div className="flex flex-col h-screen">
      {/* Top bar */}
      <header className="bg-gray-900 border-b border-gray-800 px-6 py-3 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-bold tracking-tight">
            Analytics Dashboard
            {cityName && (
              <span className="text-blue-400 ml-2 text-lg font-normal">
                — {cityName}
              </span>
            )}
          </h1>
          <p className="text-gray-500 text-xs">
            Big Data Insights &middot; PySpark + HDFS
          </p>
        </div>
        <div className="flex items-center gap-3">
          {pipelineState && (
            <span className="text-xs text-blue-400 animate-pulse">
              {pipelineState}
            </span>
          )}
          <button
            onClick={runPipeline}
            disabled={!!pipelineState}
            className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 text-white text-sm px-4 py-1.5 rounded-lg transition-colors"
          >
            Run Pipeline
          </button>
          <Link
            href="/"
            className="bg-gray-800 hover:bg-gray-700 text-gray-300 text-sm px-4 py-1.5 rounded-lg transition-colors"
          >
            Live Map
          </Link>
        </div>
      </header>

      {/* Content */}
      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        {error && (
          <div className="bg-red-900/30 border border-red-700 rounded-lg p-4">
            <p className="text-red-300 text-sm">{error}</p>
            <button
              onClick={runPipeline}
              className="text-red-400 hover:text-red-300 text-xs mt-2 underline"
            >
              Run the full pipeline to generate analytics
            </button>
          </div>
        )}

        {loadState === "done" && (
          <>
            <div className="grid grid-cols-4 gap-4">
              <SummaryCard label="Total Deliveries" value={totalDeliveries.toString()} />
              <SummaryCard label="Avg Delay" value={`${avgDelay}m`} />
              <SummaryCard label="Zones Tracked" value={zones.length.toString()} />
              <SummaryCard label="High Risk Slots" value={highRisks.toString()} highlight={highRisks > 0} />
            </div>

            <div className="grid grid-cols-2 gap-6">
              <ZoneDelayChart data={enrichZones(zones)} />
              <SmartAlerts data={enrichRisks(risks)} />
            </div>

            <DriverRankings data={drivers} />
          </>
        )}

        {loadState === "loading" && (
          <p className="text-gray-500 text-center py-20">Loading analytics data...</p>
        )}

        {/* Historical comparison — always visible (uses SQLite snapshots, not HDFS) */}
        <HistoricalComparison zoneNames={zones.map((z: any) => z.Zone).filter(Boolean)} />
      </main>
    </div>
  );
}

function SummaryCard({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className={`bg-gray-900 border rounded-xl p-5 ${highlight ? "border-red-500/50" : "border-gray-800"}`}>
      <p className="text-gray-400 text-xs uppercase tracking-wide">{label}</p>
      <p className={`text-3xl font-bold mt-1 ${highlight ? "text-red-400" : "text-gray-100"}`}>{value}</p>
    </div>
  );
}
