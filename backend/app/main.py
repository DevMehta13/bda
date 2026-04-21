import asyncio

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base
from .routers import orders, drivers, zones, websocket, pipeline, analytics
from .services.simulation import simulation_loop, clear_route_cache, prefetch_all_routes
from .seed import seed as seed_db
from .cities import CITIES

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(simulation_loop())
    yield
    task.cancel()


app = FastAPI(
    title="Logistics Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(orders.router)
app.include_router(drivers.router)
app.include_router(zones.router)
app.include_router(websocket.router)
app.include_router(pipeline.router)
app.include_router(analytics.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/cities")
def list_cities():
    """List all available cities."""
    return [
        {"key": k, "name": v["name"], "center": v["center"], "zoom": v["zoom"]}
        for k, v in CITIES.items()
    ]


def _build_city_response(key: str, city: dict) -> dict:
    zone_labels = {z["name"]: z["label"] for z in city["zones"]}
    return {
        "key": key,
        "name": city["name"],
        "center": city["center"],
        "zoom": city["zoom"],
        "zone_labels": zone_labels,
    }


@app.get("/api/cities/current")
def get_current_city():
    """Detect which city is active by matching zone coordinates in the DB."""
    from .database import SessionLocal
    from .models import Zone
    db = SessionLocal()
    try:
        zone_a = db.query(Zone).filter(Zone.name == "A").first()
        if not zone_a:
            return _build_city_response("delhi", CITIES["delhi"])

        for key, city in CITIES.items():
            zone_cfg = city["zones"][0]
            if abs(zone_cfg["center_lat"] - zone_a.center_lat) < 0.01:
                return _build_city_response(key, city)

        return _build_city_response("delhi", CITIES["delhi"])
    finally:
        db.close()


@app.post("/api/cities/{city_key}")
def switch_city(city_key: str):
    """Re-seed the database for the selected city and reset simulation."""
    if city_key not in CITIES:
        raise HTTPException(status_code=400, detail=f"Unknown city. Available: {', '.join(CITIES.keys())}")

    clear_route_cache()
    seed_db(city_key)
    # Pre-fetch all routes concurrently (10 threads) so drivers appear instantly
    count = prefetch_all_routes()
    city = CITIES[city_key]
    resp = _build_city_response(city_key, city)
    resp["status"] = "success"
    resp["routes_prefetched"] = count
    return resp
