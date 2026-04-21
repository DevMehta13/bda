export interface CityInfo {
  key: string;
  name: string;
  center: [number, number];
  zoom: number;
}

export async function fetchCities(): Promise<CityInfo[]> {
  const res = await fetch("/api/cities");
  if (!res.ok) throw new Error("Failed to fetch cities");
  return res.json();
}

export async function switchCity(
  cityKey: string
): Promise<{ status: string; city: string; center: [number, number]; zoom: number }> {
  const res = await fetch(`/api/cities/${cityKey}`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to switch city");
  return res.json();
}

export interface RouteData {
  order_id: number;
  waypoints: [number, number][];
  current_index: number;
  pickup: [number, number];
  delivery: [number, number];
}

export async function fetchOrderRoute(orderId: number): Promise<RouteData> {
  const res = await fetch(`/api/orders/${orderId}/route`);
  if (!res.ok) throw new Error("No active route");
  return res.json();
}

export interface ZoneHeatmapData {
  zone_name: string;
  center_lat: number;
  center_lng: number;
  radius_km: number;
  active_orders: number;
  pending_orders: number;
  available_drivers: number;
  load_ratio: number;
  intensity: "green" | "yellow" | "red";
}

export async function fetchZoneHeatmap(): Promise<ZoneHeatmapData[]> {
  const res = await fetch("/api/zones/heatmap");
  if (!res.ok) throw new Error("Failed to fetch heatmap");
  return res.json();
}

export interface LiveStats {
  total_delivered_today: number;
  avg_delivery_minutes: number;
  success_rate: number;
  total_active: number;
  total_pending: number;
}

export async function fetchLiveStats(): Promise<LiveStats> {
  const res = await fetch("/api/orders/stats/live");
  if (!res.ok) throw new Error("Failed to fetch stats");
  return res.json();
}

export interface HistoricalDataPoint {
  date: string;
  total_deliveries: number;
  avg_delay_minutes: number;
  on_time_pct: number;
}

export interface HistoricalData {
  current_period: HistoricalDataPoint[];
  previous_period: HistoricalDataPoint[];
}

export async function fetchHistorical(days: number = 7, zone?: string): Promise<HistoricalData> {
  const params = new URLSearchParams({ days: days.toString() });
  if (zone) params.set("zone", zone);
  const res = await fetch(`/api/analytics/historical?${params}`);
  if (!res.ok) throw new Error("Failed to fetch historical data");
  return res.json();
}
