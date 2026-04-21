"""OSRM routing service - fetches real road routes between two points."""
import httpx
from concurrent.futures import ThreadPoolExecutor, as_completed

OSRM_URL = "http://router.project-osrm.org/route/v1/driving"

# Reusable client with connection pooling
_client = httpx.Client(timeout=3.0, limits=httpx.Limits(max_connections=20))


def get_route(start_lat: float, start_lng: float, end_lat: float, end_lng: float) -> list[list[float]]:
    """Fetch a road route from OSRM. Returns list of [lat, lng] waypoints.

    Falls back to a straight line if OSRM is unavailable.
    """
    try:
        url = f"{OSRM_URL}/{start_lng},{start_lat};{end_lng},{end_lat}"
        resp = _client.get(
            url,
            params={"overview": "simplified", "geometries": "geojson"},
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == "Ok" and data.get("routes"):
                coords = data["routes"][0]["geometry"]["coordinates"]
                return [[c[1], c[0]] for c in coords]
    except Exception:
        pass

    # Fallback: straight line with 10 interpolated points
    steps = 10
    return [
        [
            round(start_lat + (end_lat - start_lat) * i / steps, 6),
            round(start_lng + (end_lng - start_lng) * i / steps, 6),
        ]
        for i in range(steps + 1)
    ]


def prefetch_routes(orders: list[dict]) -> dict[int, list[list[float]]]:
    """Fetch OSRM routes for multiple orders concurrently.

    Args:
        orders: list of dicts with keys: id, pickup_lat, pickup_lng, delivery_lat, delivery_lng

    Returns:
        dict mapping order_id to route waypoints
    """
    results = {}

    def fetch_one(order):
        route = get_route(
            order["pickup_lat"], order["pickup_lng"],
            order["delivery_lat"], order["delivery_lng"],
        )
        return order["id"], route

    # Use 20 threads to fetch concurrently
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = [pool.submit(fetch_one, o) for o in orders]
        for f in as_completed(futures):
            try:
                order_id, route = f.result()
                results[order_id] = route
            except Exception:
                pass

    return results
