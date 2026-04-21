"""FastAPI Analytics Router - serves Spark results from HDFS + historical snapshots."""
import json
import subprocess
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import DailySnapshot

router = APIRouter(prefix="/api", tags=["analytics"])

VALID_JOBS = {
    "zone_analytics",
    "driver_utilization",
    "route_efficiency",
    "delay_prediction",
}


def _read_hdfs_json(hdfs_dir: str) -> list[dict]:
    """Read JSON result files from an HDFS directory.

    Spark writes part-00000 files containing one JSON object per line.
    """
    try:
        # Single command: cat the part file directly (skip ls step)
        cat_result = subprocess.run(
            ["docker", "exec", "namenode", "bash", "-c",
             f"hdfs dfs -cat {hdfs_dir}/part-*.json 2>/dev/null"],
            capture_output=True, text=True, timeout=45,
        )
        if cat_result.returncode != 0 or not cat_result.stdout.strip():
            return []

        # Parse line-delimited JSON
        results = []
        for line in cat_result.stdout.strip().split("\n"):
            line = line.strip()
            if line:
                results.append(json.loads(line))
        return results
    except subprocess.TimeoutExpired:
        return []
    except Exception:
        return []


@router.post("/run-spark/{job_name}")
def run_spark_job(job_name: str):
    """Submit a PySpark job to the Spark cluster.

    Valid job names: zone_analytics, driver_utilization, route_efficiency, delay_prediction
    """
    if job_name not in VALID_JOBS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown job: {job_name}. Valid: {', '.join(sorted(VALID_JOBS))}",
        )

    script_path = f"/spark_jobs/{job_name}.py"

    result = subprocess.run(
        ["docker", "exec", "spark-master",
         "/opt/spark/bin/spark-submit",
         "--master", "local[*]",
         "--conf", "spark.hadoop.fs.defaultFS=hdfs://namenode:8020",
         "--conf", "spark.driver.memory=512m",
         script_path],
        capture_output=True,
        text=True,
        timeout=300,
    )

    if result.returncode != 0:
        stderr_tail = result.stderr[-800:] if result.stderr else "No stderr"
        raise HTTPException(
            status_code=500,
            detail=f"Spark job '{job_name}' failed:\n{stderr_tail}",
        )

    return {
        "status": "success",
        "job": job_name,
        "output": f"/logistics/results/{job_name}",
    }


@router.get("/analytics/zones")
def get_zone_analytics():
    """Serve latest zone analytics results from HDFS."""
    data = _read_hdfs_json("/logistics/results/zone_analytics")
    if not data:
        raise HTTPException(status_code=404, detail="Zone analytics not found. Run the Spark job first.")
    return data


@router.get("/analytics/drivers")
def get_driver_utilization():
    """Serve latest driver utilization results from HDFS."""
    data = _read_hdfs_json("/logistics/results/driver_utilization")
    if not data:
        raise HTTPException(status_code=404, detail="Driver utilization not found. Run the Spark job first.")
    return data


@router.get("/analytics/routes")
def get_route_efficiency():
    """Serve latest route efficiency results from HDFS."""
    data = _read_hdfs_json("/logistics/results/route_efficiency")
    if not data:
        raise HTTPException(status_code=404, detail="Route efficiency not found. Run the Spark job first.")
    return data


@router.get("/analytics/delay-risk")
def get_delay_risk():
    """Serve latest delay prediction results from HDFS."""
    data = _read_hdfs_json("/logistics/results/delay_prediction")
    if not data:
        raise HTTPException(status_code=404, detail="Delay predictions not found. Run the Spark job first.")
    return data


@router.get("/analytics/historical")
def get_historical(
    days: int = Query(7, ge=1, le=30),
    zone: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Return daily snapshots for current period (last N days) and previous period (N days before that).

    Returns two arrays: current_period and previous_period, each with daily aggregated data.
    """
    today = date.today()
    current_start = today - timedelta(days=days - 1)
    previous_start = current_start - timedelta(days=days)
    previous_end = current_start - timedelta(days=1)

    query = db.query(DailySnapshot).filter(
        DailySnapshot.snapshot_date >= previous_start,
        DailySnapshot.snapshot_date <= today,
    )
    if zone:
        query = query.filter(DailySnapshot.zone_name == zone)

    snapshots = query.order_by(DailySnapshot.snapshot_date).all()

    current_period = []
    previous_period = []

    for s in snapshots:
        entry = {
            "date": s.snapshot_date.isoformat(),
            "zone_name": s.zone_name,
            "total_deliveries": s.total_deliveries,
            "total_delayed": s.total_delayed,
            "avg_delay_minutes": s.avg_delay_minutes,
            "on_time_pct": s.on_time_pct,
        }
        if s.snapshot_date >= current_start:
            current_period.append(entry)
        else:
            previous_period.append(entry)

    # Aggregate by date (sum across zones if no zone filter)
    def aggregate_by_date(entries: list[dict]) -> list[dict]:
        by_date: dict[str, dict] = {}
        for e in entries:
            d = e["date"]
            if d not in by_date:
                by_date[d] = {"date": d, "total_deliveries": 0, "total_delayed": 0, "avg_delay_sum": 0.0, "count": 0}
            by_date[d]["total_deliveries"] += e["total_deliveries"]
            by_date[d]["total_delayed"] += e["total_delayed"]
            by_date[d]["avg_delay_sum"] += e["avg_delay_minutes"]
            by_date[d]["count"] += 1
        result = []
        for d in sorted(by_date.keys()):
            row = by_date[d]
            avg_delay = round(row["avg_delay_sum"] / max(row["count"], 1), 1)
            on_time = round(((row["total_deliveries"] - row["total_delayed"]) / max(row["total_deliveries"], 1)) * 100, 1)
            result.append({
                "date": d,
                "total_deliveries": row["total_deliveries"],
                "avg_delay_minutes": avg_delay,
                "on_time_pct": on_time,
            })
        return result

    return {
        "current_period": aggregate_by_date(current_period),
        "previous_period": aggregate_by_date(previous_period),
    }
