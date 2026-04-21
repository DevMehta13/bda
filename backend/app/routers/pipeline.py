"""FastAPI endpoints for the HDFS/MapReduce pipeline."""
import subprocess
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from ..services.hdfs_export import export_to_hdfs

router = APIRouter(prefix="/api", tags=["pipeline"])


@router.post("/export-to-hdfs")
def trigger_hdfs_export():
    """Export completed/delayed orders from SQLite to HDFS."""
    result = export_to_hdfs()
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result


@router.post("/run-mapreduce")
def trigger_mapreduce():
    """Run Hadoop Streaming MapReduce on raw delivery logs in HDFS.

    Executes the canonical MapReduce streaming pattern:
      hdfs dfs -cat input | python mapper.py | sort | python reducer.py

    The mapper validates/filters rows and emits Zone-keyed records.
    The sort simulates the Hadoop shuffle (group by key).
    The reducer aggregates per zone and outputs cleaned CSV.
    Output is written back to HDFS at /logistics/cleaned/run_YYYYMMDD/.
    """
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    input_path = f"/logistics/raw/delivery_logs_{date_str}.csv"
    output_dir = f"/logistics/cleaned/run_{date_str}"

    # Check input exists in HDFS
    check = subprocess.run(
        ["docker", "exec", "namenode", "hdfs", "dfs", "-test", "-e", input_path],
        capture_output=True,
        timeout=15,
    )
    if check.returncode != 0:
        raise HTTPException(
            status_code=400,
            detail=f"Input file {input_path} not found in HDFS. Run /api/export-to-hdfs first.",
        )

    # Clean previous output
    subprocess.run(
        ["docker", "exec", "namenode", "hdfs", "dfs", "-rm", "-r", "-f", output_dir],
        capture_output=True,
        timeout=15,
    )

    # Run MapReduce streaming pipeline inside namenode container:
    #   hdfs dfs -cat <input> | python mapper.py | sort | python reducer.py > output
    # Then upload the output back to HDFS
    mr_script = (
        f"hdfs dfs -cat {input_path} "
        f"| python /mapreduce/mapper.py "
        f"| sort "
        f"| python /mapreduce/reducer.py "
        f"> /tmp/mr_output.csv "
        f"2> /tmp/mr_stderr.log"
    )

    mr_result = subprocess.run(
        ["docker", "exec", "namenode", "bash", "-c", mr_script],
        capture_output=True,
        text=True,
        timeout=120,
    )

    if mr_result.returncode != 0:
        # Get stderr from the container
        stderr_fetch = subprocess.run(
            ["docker", "exec", "namenode", "cat", "/tmp/mr_stderr.log"],
            capture_output=True, text=True, timeout=10,
        )
        stderr_content = stderr_fetch.stdout if stderr_fetch.returncode == 0 else mr_result.stderr
        raise HTTPException(
            status_code=500,
            detail=f"MapReduce pipeline failed:\n{stderr_content[-500:]}",
        )

    # Get row count of output
    wc_result = subprocess.run(
        ["docker", "exec", "namenode", "bash", "-c", "wc -l < /tmp/mr_output.csv"],
        capture_output=True, text=True, timeout=10,
    )
    output_rows = int(wc_result.stdout.strip()) if wc_result.returncode == 0 else -1

    # Create HDFS output directory and upload result
    subprocess.run(
        ["docker", "exec", "namenode", "hdfs", "dfs", "-mkdir", "-p", output_dir],
        capture_output=True, timeout=15,
    )
    put_result = subprocess.run(
        ["docker", "exec", "namenode", "hdfs", "dfs", "-put", "-f",
         "/tmp/mr_output.csv", f"{output_dir}/part-00000"],
        capture_output=True, text=True, timeout=30,
    )
    if put_result.returncode != 0:
        raise HTTPException(status_code=500, detail=f"HDFS put failed: {put_result.stderr}")

    # Create _SUCCESS marker
    subprocess.run(
        ["docker", "exec", "namenode", "hdfs", "dfs", "-touchz", f"{output_dir}/_SUCCESS"],
        capture_output=True, timeout=15,
    )

    # Fetch zone summaries from stderr log
    summary_result = subprocess.run(
        ["docker", "exec", "namenode", "bash", "-c", "grep '#SUMMARY' /tmp/mr_stderr.log"],
        capture_output=True, text=True, timeout=10,
    )
    summaries = summary_result.stdout.strip() if summary_result.returncode == 0 else ""

    return {
        "status": "success",
        "input": input_path,
        "output": output_dir,
        "output_rows": output_rows,
        "zone_summaries": summaries.split("\n") if summaries else [],
    }
