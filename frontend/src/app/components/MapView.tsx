"use client";

import { MapContainer, TileLayer, useMap } from "react-leaflet";
import { useEffect } from "react";
import DriverMarker from "./DriverMarker";
import DestinationMarkers from "./DestinationMarkers";
import RouteOverlay from "./RouteOverlay";
import ZoneHeatmapLayer from "./ZoneHeatmapLayer";
import MapLegend from "./MapLegend";
import type { DriverUpdate } from "@/lib/websocket";
import type { RouteData, ZoneHeatmapData } from "@/lib/api";
import "leaflet/dist/leaflet.css";

interface Props {
  drivers: DriverUpdate[];
  center: [number, number];
  zoom: number;
  onDriverClick: (driver: DriverUpdate) => void;
  flyToTarget?: { lat: number; lng: number } | null;
  selectedRoute?: RouteData | null;
  heatmapData?: ZoneHeatmapData[];
}

function ChangeView({ center, zoom }: { center: [number, number]; zoom: number }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, zoom);
  }, [map, center, zoom]);
  return null;
}

function FlyToDriver({ target }: { target: { lat: number; lng: number } | null }) {
  const map = useMap();
  useEffect(() => {
    if (target) {
      map.flyTo([target.lat, target.lng], 14, { duration: 1.2 });
    }
  }, [map, target]);
  return null;
}

export default function MapView({ drivers, center, zoom, onDriverClick, flyToTarget, selectedRoute, heatmapData }: Props) {
  return (
    <div className="flex-1 h-full relative">
      <MapContainer
        center={center}
        zoom={zoom}
        className="w-full h-full"
        zoomControl={true}
      >
        <ChangeView center={center} zoom={zoom} />
        <FlyToDriver target={flyToTarget ?? null} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {heatmapData && heatmapData.length > 0 && <ZoneHeatmapLayer zones={heatmapData} />}
        <DestinationMarkers drivers={drivers} />
        {selectedRoute && <RouteOverlay route={selectedRoute} />}
        {drivers.map((d) => (
          <DriverMarker key={d.driver_id} driver={d} onClick={onDriverClick} />
        ))}
      </MapContainer>
      <MapLegend />
    </div>
  );
}
