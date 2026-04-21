from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order
from ..schemas import OrderOut
from ..services.simulation import _route_cache, _route_index

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", response_model=list[OrderOut])
def list_orders(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return db.query(Order).offset(offset).limit(limit).all()


@router.get("/stats/live")
def live_stats(db: Session = Depends(get_db)):
    """Return real-time order statistics."""
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    total_delivered_today = db.query(func.count(Order.id)).filter(
        Order.status == "delivered",
        Order.delivered_at >= today_start,
    ).scalar() or 0

    avg_delivery_minutes = db.query(func.avg(Order.delay_minutes)).filter(
        Order.status == "delivered",
        Order.delivered_at >= today_start,
    ).scalar()
    avg_delivery_minutes = round(avg_delivery_minutes, 1) if avg_delivery_minutes else 0.0

    total_delivered_all = db.query(func.count(Order.id)).filter(
        Order.status == "delivered",
    ).scalar() or 0
    total_delayed = db.query(func.count(Order.id)).filter(
        Order.status == "delivered",
        Order.delay_minutes > 0,
    ).scalar() or 0
    success_rate = round(
        ((total_delivered_all - total_delayed) / max(total_delivered_all, 1)) * 100, 1
    )

    total_active = db.query(func.count(Order.id)).filter(
        Order.status == "in_transit",
    ).scalar() or 0

    total_pending = db.query(func.count(Order.id)).filter(
        Order.status == "pending",
    ).scalar() or 0

    return {
        "total_delivered_today": total_delivered_today,
        "avg_delivery_minutes": avg_delivery_minutes,
        "success_rate": success_rate,
        "total_active": total_active,
        "total_pending": total_pending,
    }


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.get("/{order_id}/route")
def get_order_route(order_id: int, db: Session = Depends(get_db)):
    """Return route waypoints and current progress index for an active order."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    waypoints = _route_cache.get(order_id)
    if not waypoints:
        raise HTTPException(status_code=404, detail="No active route for this order")

    current_index = _route_index.get(order_id, 0)

    return {
        "order_id": order_id,
        "waypoints": waypoints,
        "current_index": current_index,
        "pickup": [order.pickup_lat, order.pickup_lng],
        "delivery": [order.delivery_lat, order.delivery_lng],
    }
