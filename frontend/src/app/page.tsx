"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import OrderSidebar from "./components/OrderSidebar";
import LiveToasts, { type Toast } from "./components/LiveToasts";
import { subscribe, type DriverUpdate } from "@/lib/websocket";
import LiveStatsBar from "./components/LiveStatsBar";
import { fetchCities, switchCity, fetchOrderRoute, fetchZoneHeatmap, fetchLiveStats, type CityInfo, type RouteData, type ZoneHeatmapData, type LiveStats } from "@/lib/api";

const MapView = dynamic(() => import("./components/MapView"), { ssr: false });

export default function Home() {
  const [drivers, setDrivers] = useState<DriverUpdate[]>([]);
  const [selectedDriverId, setSelectedDriverId] = useState<number | null>(null);
  const [connected, setConnected] = useState(false);

  // City state
  const [cities, setCities] = useState<CityInfo[]>([]);
  const [currentCity, setCurrentCity] = useState<string>("delhi");
  const [mapCenter, setMapCenter] = useState<[number, number]>([28.6139, 77.2090]);
  const [mapZoom, setMapZoom] = useState(11);
  const [switching, setSwitching] = useState(false);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [flyToTarget, setFlyToTarget] = useState<{ lat: number; lng: number } | null>(null);
  const [highlightDriverId, setHighlightDriverId] = useState<number | null>(null);

  // Route overlay state
  const [selectedRoute, setSelectedRoute] = useState<RouteData | null>(null);

  // Zone heatmap state
  const [heatmapData, setHeatmapData] = useState<ZoneHeatmapData[]>([]);
  const [showHeatmap, setShowHeatmap] = useState(false);

  // Live stats state
  const [liveStats, setLiveStats] = useState<LiveStats | null>(null);

  // Live alerts: track previous risk per driver
  const prevRiskMap = useRef<Map<number, string>>(new Map());
  const [toasts, setToasts] = useState<Toast[]>([]);
  const toastIdRef = useRef(0);

  // Load city list + detect current city on mount
  useEffect(() => {
    fetchCities()
      .then((c) => setCities(c))
      .catch(() => {});
    fetch("/api/cities/current")
      .then((r) => r.json())
      .then((data) => {
        setCurrentCity(data.key);
        setMapCenter(data.center);
        setMapZoom(data.zoom);
      })
      .catch(() => {});
  }, []);

  // WebSocket subscription with risk escalation detection
  useEffect(() => {
    const unsub = subscribe((data) => {
      // Detect risk escalations
      const riskOrder: Record<string, number> = { green: 0, yellow: 1, red: 2 };
      const newToasts: Toast[] = [];

      for (const d of data) {
        const prev = prevRiskMap.current.get(d.driver_id);
        if (prev && riskOrder[d.risk] > riskOrder[prev]) {
          toastIdRef.current += 1;
          newToasts.push({
            id: toastIdRef.current,
            driverName: d.driver_name,
            trackingNumber: d.tracking_number,
            from: prev as "green" | "yellow",
            to: d.risk as "yellow" | "red",
            timestamp: Date.now(),
          });
        }
        prevRiskMap.current.set(d.driver_id, d.risk);
      }

      if (newToasts.length > 0) {
        setToasts((prev) => [...prev, ...newToasts].slice(-10));
      }

      setDrivers(data);
      if (!connected) setConnected(true);
    });
    return unsub;
  }, [connected]);

  // Zone heatmap auto-refresh every 15s
  useEffect(() => {
    if (!showHeatmap) return;
    const load = () => fetchZoneHeatmap().then(setHeatmapData).catch(() => {});
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, [showHeatmap]);

  // Live stats auto-refresh every 10s
  useEffect(() => {
    const load = () => fetchLiveStats().then(setLiveStats).catch(() => {});
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, []);

  // Auto-dismiss toasts after 5s
  useEffect(() => {
    if (toasts.length === 0) return;
    const timer = setInterval(() => {
      setToasts((prev) => prev.filter((t) => Date.now() - t.timestamp < 5000));
    }, 1000);
    return () => clearInterval(timer);
  }, [toasts.length]);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const handleDriverClick = useCallback((d: DriverUpdate) => {
    setSelectedDriverId(d.driver_id);
    // Fetch route for the clicked driver's order
    fetchOrderRoute(d.order_id)
      .then((route) => setSelectedRoute(route))
      .catch(() => setSelectedRoute(null));
  }, []);

  // Search handler
  function handleSearch(query: string) {
    setSearchQuery(query);
    if (!query.trim()) {
      setHighlightDriverId(null);
      setFlyToTarget(null);
      return;
    }
    const match = drivers.find((d) =>
      d.tracking_number.toLowerCase().includes(query.toLowerCase())
    );
    if (match) {
      setHighlightDriverId(match.driver_id);
      setSelectedDriverId(match.driver_id);
      // Create a new object ref to trigger flyTo even if same coords
      setFlyToTarget({ lat: match.lat, lng: match.lng });
    } else {
      setHighlightDriverId(null);
      setFlyToTarget(null);
    }
  }

  async function handleCityChange(cityKey: string) {
    if (cityKey === currentCity || switching) return;
    setSwitching(true);
    setDrivers([]);
    setConnected(false);
    prevRiskMap.current.clear();
    setToasts([]);
    setSelectedRoute(null);
    setSearchQuery("");
    setHighlightDriverId(null);
    setFlyToTarget(null);
    try {
      const result = await switchCity(cityKey);
      setCurrentCity(cityKey);
      setMapCenter(result.center);
      setMapZoom(result.zoom);
    } catch {
      // ignore
    }
    setSwitching(false);
  }

  const activeDrivers = drivers.filter((d) => d.status !== "idle");
  const redCount = activeDrivers.filter((d) => d.risk === "red").length;
  const yellowCount = activeDrivers.filter((d) => d.risk === "yellow").length;
  const greenCount = activeDrivers.filter((d) => d.risk === "green").length;
  const idleCount = drivers.length - activeDrivers.length;

  return (
    <div className="flex flex-col h-screen">
      {/* Top bar */}
      <header className="bg-gray-900 border-b border-gray-800 px-6 py-3 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight">
              Logistics Control Tower
            </h1>
            <p className="text-gray-500 text-xs">Last-Mile Intelligence Platform</p>
          </div>

          {/* City dropdown */}
          <select
            value={currentCity}
            onChange={(e) => handleCityChange(e.target.value)}
            disabled={switching}
            className="bg-gray-800 border border-gray-700 text-gray-200 text-sm rounded-lg px-3 py-1.5 focus:outline-none focus:border-blue-500 disabled:opacity-50"
          >
            {cities.map((c) => (
              <option key={c.key} value={c.key}>
                {c.name}
              </option>
            ))}
            {cities.length === 0 && (
              <option value="delhi">Delhi NCR</option>
            )}
          </select>

          {/* Search by tracking number */}
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
            placeholder="Search tracking #..."
            className="bg-gray-800 border border-gray-700 text-gray-200 text-sm rounded-lg px-3 py-1.5 w-48 focus:outline-none focus:border-blue-500 placeholder-gray-500"
          />

          {switching && (
            <span className="text-xs text-blue-400 animate-pulse">
              Loading city...
            </span>
          )}
        </div>

        <div className="flex items-center gap-4 text-sm">
          <span className="flex items-center gap-1.5" title="On track">
            <span className="w-2 h-2 rounded-full bg-green-500" />
            {greenCount}
          </span>
          <span className="flex items-center gap-1.5" title="At risk">
            <span className="w-2 h-2 rounded-full bg-yellow-500" />
            {yellowCount}
          </span>
          <span className="flex items-center gap-1.5" title="Critical">
            <span className="w-2 h-2 rounded-full bg-red-500" />
            {redCount}
          </span>
          {idleCount > 0 && (
            <span className="flex items-center gap-1.5 text-gray-500" title="Idle drivers">
              <span className="w-2 h-2 rounded-full bg-gray-600" />
              {idleCount}
            </span>
          )}
          <button
            onClick={() => setShowHeatmap((v) => !v)}
            className={`text-xs px-2.5 py-1 rounded-lg transition-colors ${
              showHeatmap
                ? "bg-purple-700 text-purple-100"
                : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            Heatmap
          </button>
          <span className={`text-xs px-2 py-0.5 rounded ${connected ? "bg-green-900 text-green-300" : "bg-red-900 text-red-300"}`}>
            {connected ? "LIVE" : "CONNECTING..."}
          </span>
          <Link
            href="/analytics"
            className="bg-gray-800 hover:bg-gray-700 text-gray-300 text-sm px-4 py-1.5 rounded-lg transition-colors"
          >
            Analytics
          </Link>
        </div>
      </header>

      {/* Live stats bar */}
      <LiveStatsBar stats={liveStats} />

      {/* Main content: map + sidebar */}
      <div className="flex flex-1 overflow-hidden">
        <MapView
          drivers={drivers}
          center={mapCenter}
          zoom={mapZoom}
          onDriverClick={handleDriverClick}
          flyToTarget={flyToTarget}
          selectedRoute={selectedRoute}
          heatmapData={showHeatmap ? heatmapData : []}
        />
        <OrderSidebar
          drivers={drivers}
          selectedDriverId={selectedDriverId}
          highlightDriverId={highlightDriverId}
          onSelect={handleDriverClick}
        />
      </div>

      {/* Live alert toasts */}
      <LiveToasts toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}
