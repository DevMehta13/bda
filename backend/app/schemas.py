from pydantic import BaseModel
from datetime import datetime


class ZoneOut(BaseModel):
    id: int
    name: str
    center_lat: float
    center_lng: float
    radius_km: float

    model_config = {"from_attributes": True}


class DriverOut(BaseModel):
    id: int
    name: str
    current_lat: float
    current_lng: float
    status: str
    assigned_zone_id: int | None

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    tracking_number: str
    pickup_lat: float
    pickup_lng: float
    delivery_lat: float
    delivery_lng: float
    zone_name: str
    status: str
    driver_id: int | None
    created_at: datetime
    delivered_at: datetime | None
    sla_deadline: datetime
    delay_minutes: int

    model_config = {"from_attributes": True}
