from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Zone, Order, Driver
from ..schemas import ZoneOut

router = APIRouter(prefix="/api/zones", tags=["zones"])


@router.get("", response_model=list[ZoneOut])
def list_zones(db: Session = Depends(get_db)):
    return db.query(Zone).all()


@router.get("/heatmap")
def zone_heatmap(db: Session = Depends(get_db)):
    """Compute per-zone load metrics for heatmap visualization."""
    zones = db.query(Zone).all()
    result = []

    for zone in zones:
        active_orders = db.query(func.count(Order.id)).filter(
            Order.zone_name == zone.name, Order.status == "in_transit"
        ).scalar() or 0

        pending_orders = db.query(func.count(Order.id)).filter(
            Order.zone_name == zone.name, Order.status == "pending"
        ).scalar() or 0

        available_drivers = db.query(func.count(Driver.id)).filter(
            Driver.assigned_zone_id == zone.id, Driver.status == "idle"
        ).scalar() or 0

        total_demand = active_orders + pending_orders
        load_ratio = round(total_demand / max(available_drivers, 1), 2)

        if load_ratio > 5:
            intensity = "red"
        elif load_ratio > 2:
            intensity = "yellow"
        else:
            intensity = "green"

        result.append({
            "zone_name": zone.name,
            "center_lat": zone.center_lat,
            "center_lng": zone.center_lng,
            "radius_km": zone.radius_km,
            "active_orders": active_orders,
            "pending_orders": pending_orders,
            "available_drivers": available_drivers,
            "load_ratio": load_ratio,
            "intensity": intensity,
        })

    return result
