"use client";

import { Circle, Tooltip } from "react-leaflet";
import type { ZoneHeatmapData } from "@/lib/api";

const INTENSITY_COLORS: Record<string, { fill: string; border: string }> = {
  green: { fill: "#22c55e", border: "#16a34a" },
  yellow: { fill: "#eab308", border: "#ca8a04" },
  red: { fill: "#ef4444", border: "#dc2626" },
};

interface Props {
  zones: ZoneHeatmapData[];
}

export default function ZoneHeatmapLayer({ zones }: Props) {
  return (
    <>
      {zones.map((z) => {
        const colors = INTENSITY_COLORS[z.intensity] || INTENSITY_COLORS.green;
        return (
          <Circle
            key={z.zone_name}
            center={[z.center_lat, z.center_lng]}
            radius={z.radius_km * 1000}
            pathOptions={{
              color: colors.border,
              fillColor: colors.fill,
              fillOpacity: 0.2,
              weight: 2,
            }}
          >
            <Tooltip direction="top" sticky>
              <div style={{ color: "#111", fontSize: 12, lineHeight: 1.5 }}>
                <strong>Zone {z.zone_name}</strong>
                <br />
                Active: {z.active_orders} | Pending: {z.pending_orders}
                <br />
                Available Drivers: {z.available_drivers}
                <br />
                Load Ratio: {z.load_ratio}x
              </div>
            </Tooltip>
          </Circle>
        );
      })}
    </>
  );
}
