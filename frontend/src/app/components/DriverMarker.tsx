"use client";

import { useEffect, useRef } from "react";
import { Marker, Popup } from "react-leaflet";
import L from "leaflet";
import type { DriverUpdate } from "@/lib/websocket";

const RISK_COLORS: Record<string, string> = {
  green: "#22c55e",
  yellow: "#eab308",
  red: "#ef4444",
};

const STATUS_LABELS: Record<string, string> = {
  en_route: "Delivering",
  picking_up: "Picking up",
  idle: "Idle",
};

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return name.slice(0, 2).toUpperCase();
}

function createIcon(risk: string, initials: string, isIdle: boolean) {
  const color = RISK_COLORS[risk] || RISK_COLORS.green;
  const opacity = isIdle ? "0.5" : "1";
  const size = isIdle ? 24 : 28;
  const fontSize = isIdle ? 9 : 10;
  return L.divIcon({
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    html: `<div style="
      width:${size}px;height:${size}px;border-radius:50%;
      background:${color};
      border:2px solid #fff;
      box-shadow:0 0 8px ${color};
      opacity:${opacity};
      display:flex;align-items:center;justify-content:center;
      font-size:${fontSize}px;font-weight:700;color:#fff;
      font-family:system-ui,sans-serif;
      letter-spacing:0.5px;
      transition:background 0.3s, opacity 0.3s;
    ">${initials}</div>`,
  });
}

interface Props {
  driver: DriverUpdate;
  onClick: (driver: DriverUpdate) => void;
}

// Teleport threshold: if position jumps more than ~500m, skip animation
const TELEPORT_THRESHOLD = 0.005; // ~500m in degrees

export default function DriverMarker({ driver, onClick }: Props) {
  const markerRef = useRef<L.Marker>(null);
  const isIdle = driver.status === "idle";
  const initials = getInitials(driver.driver_name);

  // Smooth transition: animate marker to new position (skip on teleport)
  useEffect(() => {
    const marker = markerRef.current;
    if (!marker) return;

    const target = L.latLng(driver.lat, driver.lng);
    const current = marker.getLatLng();
    const dLat = target.lat - current.lat;
    const dLng = target.lng - current.lng;

    // Teleport detection: large jump means new order pickup, snap instantly
    if (Math.abs(dLat) > TELEPORT_THRESHOLD || Math.abs(dLng) > TELEPORT_THRESHOLD) {
      marker.setLatLng(target);
      return;
    }

    // Animate over 2.5s (just under the 3s tick) for smooth movement
    const steps = 25;
    const stepLat = dLat / steps;
    const stepLng = dLng / steps;
    let step = 0;

    const interval = setInterval(() => {
      step++;
      marker.setLatLng(
        L.latLng(current.lat + stepLat * step, current.lng + stepLng * step)
      );
      if (step >= steps) clearInterval(interval);
    }, 100);

    return () => clearInterval(interval);
  }, [driver.lat, driver.lng]);

  const statusLabel = STATUS_LABELS[driver.status] || driver.status;

  return (
    <Marker
      ref={markerRef}
      position={[driver.lat, driver.lng]}
      icon={createIcon(driver.risk, initials, isIdle)}
      eventHandlers={{ click: () => onClick(driver) }}
    >
      <Popup>
        <div style={{ color: "#111", fontSize: 13, lineHeight: 1.6 }}>
          <strong>{driver.driver_name}</strong>
          <span style={{ color: "#888", fontSize: 11, marginLeft: 6 }}>{statusLabel}</span>
          {driver.tracking_number && (
            <>
              <br />
              Order: {driver.tracking_number}
            </>
          )}
          <br />
          Zone: {driver.zone} | Risk:{" "}
          <span style={{ color: RISK_COLORS[driver.risk], fontWeight: 700 }}>
            {driver.risk.toUpperCase()}
          </span>
          {driver.eta_minutes != null && driver.eta_minutes > 0 && (
            <>
              <br />
              <span style={{
                color: driver.eta_time && new Date(driver.eta_time) > new Date(driver.sla_deadline) ? "#ef4444" : "#3b82f6",
                fontWeight: 600,
              }}>
                ETA: {driver.eta_minutes} min
              </span>
            </>
          )}
        </div>
      </Popup>
    </Marker>
  );
}
