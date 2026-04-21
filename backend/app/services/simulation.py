"""Driver movement simulation with OSRM road routing.

Picks active (in_transit) orders, fetches real road routes via OSRM,
and moves drivers along those routes step by step.
Broadcasts positions via WebSocket every 3 seconds.
"""
import asyncio
import math
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import Driver, Order
from ..routers.websocket import broadcast
from .routing import get_route, prefetch_routes

# Cache routes per order_id so we don't re-fetch OSRM every tick
_route_cache: dict[int, list[list[float]]] = {}
_route_index: dict[int, int] = {}  # current waypoint index per order_id


def clear_route_cache():
    """Clear route cache when city changes."""
    _route_cache.clear()
    _route_index.clear()


def prefetch_all_routes():
    """Pre-fetch OSRM routes for one order per driver (15 routes max).

    Other orders use straight-line fallback and get real routes lazily.
    """
    from ..database import SessionLocal
    from ..models import Order

    db = SessionLocal()
    try:
        active = db.query(Order).filter(Order.status == "in_transit").all()
        # One order per driver (the simulation only moves one per driver anyway)
        seen_drivers: set[int] = set()
        order_dicts = []
        for o in active:
            if o.driver_id and o.driver_id not in seen_drivers:
                seen_drivers.add(o.driver_id)
                order_dicts.append({
                    "id": o.id,
                    "pickup_lat": o.pickup_lat,
                    "pickup_lng": o.pickup_lng,
                    "delivery_lat": o.delivery_lat,
                    "delivery_lng": o.delivery_lng,
                })
        if order_dicts:
            routes = prefetch_routes(order_dicts)
            for order_id, route in routes.items():
                _route_cache[order_id] = route
                _route_index[order_id] = 0
        return len(order_dicts)
    finally:
        db.close()


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _compute_risk(driver_lat: float, driver_lng: float,
                  delivery_lat: float, delivery_lng: float,
                  sla_deadline: datetime) -> str:
    dist_km = _haversine_km(driver_lat, driver_lng, delivery_lat, delivery_lng)
    now = datetime.now(timezone.utc)
    if sla_deadline.tzinfo is None:
        sla_deadline = sla_deadline.replace(tzinfo=timezone.utc)
    remaining_min = (sla_deadline - now).total_seconds() / 60.0

    if dist_km > 2.0 and remaining_min < 10.0:
        return "red"
    if dist_km > 1.0 and remaining_min < 20.0:
        return "yellow"
    return "green"


def _get_or_fetch_route(order: Order) -> list[list[float]]:
    """Get cached route or fetch from OSRM."""
    if order.id not in _route_cache:
        route = get_route(
            order.pickup_lat, order.pickup_lng,
            order.delivery_lat, order.delivery_lng,
        )
        _route_cache[order.id] = route
        _route_index[order.id] = 0
    return _route_cache[order.id]


def _step_drivers(db: Session) -> list[dict]:
    """Move each in_transit driver along their OSRM route.

    Always broadcasts ALL drivers (active + idle) for stable UI count.
    """
    active_orders = (
        db.query(Order)
        .filter(Order.status == "in_transit")
        .all()
    )

    payloads = []
    seen_drivers: set[int] = set()
    now_utc = datetime.now(timezone.utc)

    for order in active_orders:
        driver: Driver | None = order.driver
        if not driver or driver.id in seen_drivers:
            continue
        seen_drivers.add(driver.id)

        route = _get_or_fetch_route(order)
        idx = _route_index.get(order.id, 0)

        if idx >= len(route) - 1:
            # Reached end of route — mark delivered
            order.status = "delivered"
            order.delivered_at = now_utc
            driver.status = "idle"
            _route_cache.pop(order.id, None)
            _route_index.pop(order.id, None)

            pending = (
                db.query(Order)
                .filter(Order.status == "pending", Order.zone_name == order.zone_name)
                .first()
            )
            if pending:
                pending.status = "in_transit"
                pending.driver_id = driver.id
                driver.status = "en_route"
                driver.current_lat = pending.pickup_lat
                driver.current_lng = pending.pickup_lng
                # Include driver at new pickup in this tick's broadcast
                payloads.append({
                    "driver_id": driver.id,
                    "driver_name": driver.name,
                    "lat": driver.current_lat,
                    "lng": driver.current_lng,
                    "status": "picking_up",
                    "risk": "green",
                    "order_id": pending.id,
                    "tracking_number": pending.tracking_number,
                    "delivery_lat": pending.delivery_lat,
                    "delivery_lng": pending.delivery_lng,
                    "zone": pending.zone_name,
                    "sla_deadline": pending.sla_deadline.isoformat(),
                    "eta_minutes": 0,
                    "eta_time": now_utc.isoformat(),
                })
            else:
                # No pending orders — driver goes idle, still broadcast
                payloads.append({
                    "driver_id": driver.id,
                    "driver_name": driver.name,
                    "lat": driver.current_lat,
                    "lng": driver.current_lng,
                    "status": "idle",
                    "risk": "green",
                    "order_id": 0,
                    "tracking_number": "",
                    "delivery_lat": driver.current_lat,
                    "delivery_lng": driver.current_lng,
                    "zone": order.zone_name,
                    "sla_deadline": now_utc.isoformat(),
                    "eta_minutes": 0,
                    "eta_time": now_utc.isoformat(),
                })
            continue

        # Advance along route waypoints
        next_idx = min(idx + 1, len(route) - 1)
        target = route[next_idx]

        # Add slight GPS jitter for realism
        jitter_lat = random.uniform(-0.0001, 0.0001)
        jitter_lng = random.uniform(-0.0001, 0.0001)

        driver.current_lat = round(target[0] + jitter_lat, 6)
        driver.current_lng = round(target[1] + jitter_lng, 6)
        driver.status = "en_route"
        _route_index[order.id] = next_idx

        risk = _compute_risk(
            driver.current_lat, driver.current_lng,
            order.delivery_lat, order.delivery_lng,
            order.sla_deadline,
        )

        # Compute remaining distance along route for ETA
        remaining_km = 0.0
        for i in range(next_idx, len(route) - 1):
            remaining_km += _haversine_km(
                route[i][0], route[i][1],
                route[i + 1][0], route[i + 1][1],
            )
        eta_minutes = round((remaining_km / 25.0) * 60, 1)  # 25 km/h avg
        eta_time = (now_utc + timedelta(minutes=eta_minutes)).isoformat()

        payloads.append({
            "driver_id": driver.id,
            "driver_name": driver.name,
            "lat": driver.current_lat,
            "lng": driver.current_lng,
            "status": driver.status,
            "risk": risk,
            "order_id": order.id,
            "tracking_number": order.tracking_number,
            "delivery_lat": order.delivery_lat,
            "delivery_lng": order.delivery_lng,
            "zone": order.zone_name,
            "sla_deadline": order.sla_deadline.isoformat(),
            "eta_minutes": eta_minutes,
            "eta_time": eta_time,
        })

    # Include idle drivers not in any active order — stable 15-driver count
    all_drivers = db.query(Driver).all()
    for driver in all_drivers:
        if driver.id not in seen_drivers:
            zone = driver.zone
            payloads.append({
                "driver_id": driver.id,
                "driver_name": driver.name,
                "lat": driver.current_lat,
                "lng": driver.current_lng,
                "status": "idle",
                "risk": "green",
                "order_id": 0,
                "tracking_number": "",
                "delivery_lat": driver.current_lat,
                "delivery_lng": driver.current_lng,
                "zone": zone.name if zone else "",
                "sla_deadline": now_utc.isoformat(),
                "eta_minutes": 0,
                "eta_time": now_utc.isoformat(),
            })

    db.commit()
    return payloads


async def simulation_loop():
    """Background task: update driver positions every 3 seconds and broadcast."""
    await asyncio.sleep(2)
    while True:
        db = SessionLocal()
        try:
            payloads = _step_drivers(db)
            if payloads:
                await broadcast(payloads)
        except Exception:
            # Table may be dropped during city switch — survive and retry next tick
            db.rollback()
        finally:
            db.close()
        await asyncio.sleep(3)
