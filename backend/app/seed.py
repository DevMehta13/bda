"""Seed the database with 500 mock orders, 15 drivers, 3 zones, and 14 days of snapshots."""
import random
import uuid
from datetime import datetime, date, timedelta, timezone

from .database import engine, SessionLocal, Base
from .models import Zone, Driver, Order, DailySnapshot
from .cities import CITIES, DRIVER_NAMES

STATUSES = ["pending", "in_transit", "delivered", "delayed"]
STATUS_WEIGHTS = [0.15, 0.20, 0.35, 0.30]


def _random_coord_in_zone(center_lat: float, center_lng: float, radius_km: float):
    lat_offset = random.uniform(-radius_km, radius_km) * 0.009
    lng_offset = random.uniform(-radius_km, radius_km) * 0.011
    return round(center_lat + lat_offset, 6), round(center_lng + lng_offset, 6)


def seed(city_key: str = "delhi"):
    city = CITIES.get(city_key)
    if not city:
        raise ValueError(f"Unknown city: {city_key}. Available: {', '.join(CITIES.keys())}")

    zones_config = city["zones"]

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        zone_objs = []
        for z in zones_config:
            zone = Zone(
                name=z["name"],
                center_lat=z["center_lat"],
                center_lng=z["center_lng"],
                radius_km=z["radius_km"],
            )
            db.add(zone)
            zone_objs.append(zone)
        db.flush()

        driver_objs = []
        for i, name in enumerate(DRIVER_NAMES):
            zone = zone_objs[i % 3]
            lat, lng = _random_coord_in_zone(zone.center_lat, zone.center_lng, zone.radius_km)
            driver = Driver(
                name=name,
                current_lat=lat,
                current_lng=lng,
                status=random.choice(["idle", "en_route", "delivering"]),
                assigned_zone_id=zone.id,
            )
            db.add(driver)
            driver_objs.append(driver)
        db.flush()

        now = datetime.now(timezone.utc)
        for i in range(500):
            zone = random.choice(zone_objs)
            zc = zones_config[zone_objs.index(zone)]
            pickup_lat, pickup_lng = _random_coord_in_zone(
                zc["center_lat"], zc["center_lng"], zc["radius_km"]
            )
            delivery_lat, delivery_lng = _random_coord_in_zone(
                zc["center_lat"], zc["center_lng"], zc["radius_km"]
            )
            status = random.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]

            created_at = now - timedelta(hours=random.randint(1, 72))
            sla_deadline = created_at + timedelta(minutes=random.randint(30, 120))

            delay_minutes = 0
            delivered_at = None
            if status == "delivered":
                delivered_at = sla_deadline - timedelta(minutes=random.randint(0, 20))
            elif status == "delayed":
                delay_minutes = random.randint(5, 60)
                delivered_at = sla_deadline + timedelta(minutes=delay_minutes)

            zone_drivers = [d for d in driver_objs if d.assigned_zone_id == zone.id]
            driver = random.choice(zone_drivers)

            order = Order(
                tracking_number=f"LM-{uuid.uuid4().hex[:8].upper()}",
                pickup_lat=pickup_lat,
                pickup_lng=pickup_lng,
                delivery_lat=delivery_lat,
                delivery_lng=delivery_lng,
                zone_name=zone.name,
                status=status,
                driver_id=driver.id,
                created_at=created_at,
                delivered_at=delivered_at,
                sla_deadline=sla_deadline,
                delay_minutes=delay_minutes,
            )
            db.add(order)

        # Generate 14 days of daily snapshots with weekday/weekend variation
        today = date.today()
        zone_names = [z["name"] for z in zones_config]
        for day_offset in range(14):
            snap_date = today - timedelta(days=13 - day_offset)
            is_weekend = snap_date.weekday() >= 5

            for zn in zone_names:
                # Base deliveries: lower on weekends
                base_deliveries = random.randint(20, 50) if not is_weekend else random.randint(10, 30)
                # Delayed subset
                total_delayed = random.randint(0, int(base_deliveries * 0.35))
                avg_delay = round(random.uniform(3.0, 18.0), 1) if total_delayed > 0 else 0.0
                on_time = round(((base_deliveries - total_delayed) / max(base_deliveries, 1)) * 100, 1)

                db.add(DailySnapshot(
                    snapshot_date=snap_date,
                    zone_name=zn,
                    total_deliveries=base_deliveries,
                    total_delayed=total_delayed,
                    avg_delay_minutes=avg_delay,
                    on_time_pct=on_time,
                ))

        db.commit()
        print(f"Seeded {city['name']}: 500 orders, {len(DRIVER_NAMES)} drivers, {len(zones_config)} zones, 14 days snapshots")
        return city_key
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    city = sys.argv[1] if len(sys.argv) > 1 else "delhi"
    seed(city)
