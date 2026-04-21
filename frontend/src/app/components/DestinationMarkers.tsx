"use client";

import { CircleMarker, Tooltip } from "react-leaflet";
import type { DriverUpdate } from "@/lib/websocket";

interface Props {
  drivers: DriverUpdate[];
}

export default function DestinationMarkers({ drivers }: Props) {
  // Only show destinations for active drivers (not idle)
  const active = drivers.filter(
    (d) => d.status !== "idle" && d.tracking_number !== ""
  );

  return (
    <>
      {active.map((d) => (
        <CircleMarker
          key={`dest-${d.driver_id}`}
          center={[d.delivery_lat, d.delivery_lng]}
          radius={5}
          pathOptions={{
            color: "#ef4444",
            weight: 2,
            fillColor: "#ef4444",
            fillOpacity: 0.3,
            dashArray: "4 3",
          }}
        >
          <Tooltip direction="top" permanent={false}>
            <span style={{ color: "#111", fontSize: 11 }}>
              {d.driver_name} → Delivery
            </span>
          </Tooltip>
        </CircleMarker>
      ))}
    </>
  );
}
