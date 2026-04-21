"use client";

import { Polyline, CircleMarker, Tooltip } from "react-leaflet";
import type { RouteData } from "@/lib/api";

interface Props {
  route: RouteData;
}

export default function RouteOverlay({ route }: Props) {
  const { waypoints, current_index, pickup, delivery } = route;

  const completed = waypoints.slice(0, current_index + 1);
  const remaining = waypoints.slice(current_index);

  return (
    <>
      {/* Completed portion — dashed gray */}
      {completed.length >= 2 && (
        <Polyline
          positions={completed}
          pathOptions={{ color: "#6b7280", weight: 3, dashArray: "8 6", opacity: 0.7 }}
        />
      )}
      {/* Remaining portion — solid blue */}
      {remaining.length >= 2 && (
        <Polyline
          positions={remaining}
          pathOptions={{ color: "#3b82f6", weight: 3, opacity: 0.9 }}
        />
      )}
      {/* Pickup marker — green */}
      <CircleMarker
        center={pickup}
        radius={7}
        pathOptions={{ color: "#fff", weight: 2, fillColor: "#22c55e", fillOpacity: 1 }}
      >
        <Tooltip direction="top" permanent={false}>Pickup</Tooltip>
      </CircleMarker>
      {/* Delivery marker — red */}
      <CircleMarker
        center={delivery}
        radius={7}
        pathOptions={{ color: "#fff", weight: 2, fillColor: "#ef4444", fillOpacity: 1 }}
      >
        <Tooltip direction="top" permanent={false}>Delivery</Tooltip>
      </CircleMarker>
    </>
  );
}
