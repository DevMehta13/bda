from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from .database import Base


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)  # A, B, C
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    radius_km = Column(Float, nullable=False)

    drivers = relationship("Driver", back_populates="zone")
    orders = relationship("Order", back_populates="zone_rel")


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    current_lat = Column(Float, nullable=False)
    current_lng = Column(Float, nullable=False)
    status = Column(String, default="idle")  # idle, en_route, delivering
    assigned_zone_id = Column(Integer, ForeignKey("zones.id"))

    zone = relationship("Zone", back_populates="drivers")
    orders = relationship("Order", back_populates="driver")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    tracking_number = Column(String, unique=True, nullable=False)
    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    delivery_lat = Column(Float, nullable=False)
    delivery_lng = Column(Float, nullable=False)
    zone_name = Column(String, ForeignKey("zones.name"), nullable=False)
    status = Column(String, default="pending")  # pending, in_transit, delivered, delayed
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    delivered_at = Column(DateTime, nullable=True)
    sla_deadline = Column(DateTime, nullable=False)
    delay_minutes = Column(Integer, default=0)

    driver = relationship("Driver", back_populates="orders")
    zone_rel = relationship("Zone", back_populates="orders")


class DailySnapshot(Base):
    __tablename__ = "daily_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    snapshot_date = Column(Date, nullable=False)
    zone_name = Column(String, nullable=False)
    total_deliveries = Column(Integer, nullable=False, default=0)
    total_delayed = Column(Integer, nullable=False, default=0)
    avg_delay_minutes = Column(Float, nullable=False, default=0.0)
    on_time_pct = Column(Float, nullable=False, default=0.0)
