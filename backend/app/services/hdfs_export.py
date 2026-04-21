"""Export completed/delayed orders from SQLite to CSV, then upload to HDFS."""
import csv
import io
import subprocess
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import Order


def export_to_hdfs() -> dict:
    """Query completed/delayed orders, write CSV, upload to HDFS via docker exec.

    Returns dict with status, file path, and row count.
    """
    db: Session = SessionLocal()
    try:
        orders = (
            db.query(Order)
            .filter(Order.status.in_(["delivered", "delayed"]))
            .all()
        )

        if not orders:
            return {"status": "empty", "rows": 0, "message": "No completed/delayed orders found"}

        # Build CSV in memory
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Timestamp", "DriverID", "Zone", "Lat", "Lng", "Status", "DelayTime"])

        for o in orders:
            timestamp = (o.delivered_at or o.created_at).isoformat() if o.delivered_at else o.created_at.isoformat()
            writer.writerow([
                timestamp,
                o.driver_id,
                o.zone_name,
                o.delivery_lat,
                o.delivery_lng,
                o.status,
                o.delay_minutes,
            ])

        csv_content = buf.getvalue()
        row_count = len(orders)

        # Generate filename with today's date
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        hdfs_path = f"/logistics/raw/delivery_logs_{date_str}.csv"

        # Write CSV to a temp file inside the namenode container, then put to HDFS
        # Step 1: pipe CSV content into the container
        write_result = subprocess.run(
            ["docker", "exec", "-i", "namenode", "bash", "-c",
             f"cat > /tmp/delivery_export.csv"],
            input=csv_content,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if write_result.returncode != 0:
            return {"status": "error", "message": f"Failed to write CSV to container: {write_result.stderr}"}

        # Step 2: upload from container tmp to HDFS
        put_result = subprocess.run(
            ["docker", "exec", "namenode", "hdfs", "dfs", "-put", "-f",
             "/tmp/delivery_export.csv", hdfs_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if put_result.returncode != 0:
            return {"status": "error", "message": f"HDFS put failed: {put_result.stderr}"}

        return {
            "status": "success",
            "file": hdfs_path,
            "rows": row_count,
        }

    finally:
        db.close()
