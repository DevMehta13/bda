export interface DriverUpdate {
  driver_id: number;
  driver_name: string;
  lat: number;
  lng: number;
  status: string;
  risk: "green" | "yellow" | "red";
  order_id: number;
  tracking_number: string;
  delivery_lat: number;
  delivery_lng: number;
  zone: string;
  sla_deadline: string;
  eta_minutes: number;
  eta_time: string;
}

type Listener = (data: DriverUpdate[]) => void;

let ws: WebSocket | null = null;
let listeners: Listener[] = [];
let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

function connect() {
  if (ws?.readyState === WebSocket.OPEN) return;

  ws = new WebSocket("ws://localhost:8000/ws/tracking");

  ws.onmessage = (event) => {
    const data: DriverUpdate[] = JSON.parse(event.data);
    listeners.forEach((fn) => fn(data));
  };

  ws.onclose = () => {
    reconnectTimer = setTimeout(connect, 3000);
  };

  ws.onerror = () => {
    ws?.close();
  };
}

export function subscribe(fn: Listener): () => void {
  listeners.push(fn);
  if (!ws || ws.readyState !== WebSocket.OPEN) {
    connect();
  }
  return () => {
    listeners = listeners.filter((l) => l !== fn);
    if (listeners.length === 0) {
      ws?.close();
      ws = null;
      if (reconnectTimer) clearTimeout(reconnectTimer);
    }
  };
}
