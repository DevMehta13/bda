import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import engine, Base, SessionLocal
from app.seed import seed


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    seed()
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_orders():
    r = client.get("/api/orders?limit=5")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 5
    assert "tracking_number" in data[0]
    assert "zone_name" in data[0]


def test_list_orders_pagination():
    r1 = client.get("/api/orders?limit=10&offset=0")
    r2 = client.get("/api/orders?limit=10&offset=10")
    assert r1.json()[0]["id"] != r2.json()[0]["id"]


def test_get_order():
    r = client.get("/api/orders/1")
    assert r.status_code == 200
    assert r.json()["id"] == 1


def test_get_order_not_found():
    r = client.get("/api/orders/99999")
    assert r.status_code == 404


def test_list_drivers():
    r = client.get("/api/drivers")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 15
    assert "current_lat" in data[0]


def test_list_zones():
    r = client.get("/api/zones")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 3
    zone_names = {z["name"] for z in data}
    assert zone_names == {"A", "B", "C"}


def test_websocket_connects():
    """WebSocket endpoint accepts connections."""
    with client.websocket_connect("/ws/tracking"):
        # Connection accepted without error
        pass


def test_simulation_step_produces_payloads():
    """Simulation _step_drivers produces correct payloads."""
    from app.services.simulation import _step_drivers
    db = SessionLocal()
    try:
        payloads = _step_drivers(db)
        assert isinstance(payloads, list)
        assert len(payloads) > 0
        entry = payloads[0]
        assert "driver_id" in entry
        assert "lat" in entry
        assert "lng" in entry
        assert "risk" in entry
        assert entry["risk"] in ("green", "yellow", "red")
        assert "tracking_number" in entry
        assert "zone" in entry
    finally:
        db.close()


def test_simulation_positions_change():
    """Consecutive simulation steps move driver positions."""
    from app.services.simulation import _step_drivers
    db = SessionLocal()
    try:
        p1 = _step_drivers(db)
        positions1 = {d["driver_id"]: (d["lat"], d["lng"]) for d in p1}
        p2 = _step_drivers(db)
        moved = any(
            positions1.get(d["driver_id"]) != (d["lat"], d["lng"])
            for d in p2
            if d["driver_id"] in positions1
        )
        assert moved, "No driver positions changed between steps"
    finally:
        db.close()
