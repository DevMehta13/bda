# Implementation Phases (N2E Verified)

## Architecture Overview

```
Data Flow (End-to-End):

SQLite (Live Ops) --> Python Export --> HDFS /logistics/raw/
    --> MapReduce (clean/normalize) --> HDFS /logistics/cleaned/
    --> PySpark on Spark Cluster (analytics) --> HDFS /logistics/results/
    --> FastAPI reads results --> Next.js Analytics Dashboard
```

### Docker Services (docker-compose.yml)

| Service          | Image              | Purpose               | Ports                    |
|------------------|--------------------|-----------------------|--------------------------|
| namenode         | apache/hadoop:3    | HDFS NameNode         | 9870 (UI), 8020 (IPC)   |
| datanode         | apache/hadoop:3    | HDFS DataNode         | 9864 (UI)                |
| resourcemanager  | apache/hadoop:3    | YARN ResourceManager  | 8088 (UI)                |
| nodemanager      | apache/hadoop:3    | YARN NodeManager      | 8042                     |
| spark-master     | bitnami/spark:3.5  | Spark Master          | 8080 (UI), 7077 (cluster)|
| spark-worker     | bitnami/spark:3.5  | Spark Worker          | 8081                     |
| historyserver    | apache/hadoop:3    | MR History Server     | 19888                    |

> FastAPI and Next.js run on the **host machine** (not in Docker) for fast dev iteration.

### HDFS Directory Convention

```
/logistics/
├── raw/                    # CSV exports from SQLite
│   └── delivery_logs_YYYYMMDD.csv
├── cleaned/                # MapReduce output
│   └── run_YYYYMMDD/
│       ├── part-00000
│       └── _SUCCESS
└── results/                # Spark analytics output (JSON)
    ├── zone_analytics/
    ├── driver_utilization/
    ├── route_efficiency/
    └── delay_prediction/
```

### Project File Structure

```
bdashit/
├── CLAUDE.md
├── docker/
│   ├── docker-compose.yml
│   ├── hadoop/
│   │   ├── core-site.xml
│   │   ├── hdfs-site.xml
│   │   ├── mapred-site.xml
│   │   └── yarn-site.xml
│   └── spark/
│       └── spark-defaults.conf
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── database.py          # SQLite connection
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── routers/
│   │   │   ├── orders.py
│   │   │   ├── drivers.py
│   │   │   ├── analytics.py     # Serves Spark results from HDFS
│   │   │   └── websocket.py
│   │   ├── services/
│   │   │   ├── simulation.py    # Driver movement simulation
│   │   │   ├── hdfs_export.py   # SQLite -> CSV -> HDFS
│   │   │   └── spark_results.py # Read results from HDFS
│   │   └── seed.py              # Generate 500 mock orders
│   ├── mapreduce/
│   │   ├── mapper.py            # Hadoop Streaming mapper
│   │   └── reducer.py           # Hadoop Streaming reducer
│   ├── spark_jobs/
│   │   ├── zone_analytics.py
│   │   ├── driver_utilization.py
│   │   ├── route_efficiency.py
│   │   └── delay_prediction.py
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_hdfs_export.py
│   │   ├── test_mapreduce.py
│   │   └── test_spark_jobs.py
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── package.json
│   ├── tailwind.config.js
│   ├── next.config.js
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx             # Control Tower (map-first)
│   │   ├── analytics/
│   │   │   └── page.tsx         # Analytics Dashboard
│   │   └── components/
│   │       ├── MapView.tsx
│   │       ├── DriverMarker.tsx
│   │       ├── OrderSidebar.tsx
│   │       ├── AlertPanel.tsx
│   │       ├── AnalyticsCards.tsx
│   │       └── HeatmapLayer.tsx
│   └── lib/
│       ├── websocket.ts
│       └── api.ts
└── docs/
    └── PLAN.md
```

---

## Phase 1: Docker Infrastructure — Hadoop/HDFS/Spark Cluster

**Objective:** Stand up a fully functional pseudo-distributed Hadoop + Spark cluster locally via docker-compose. Verify HDFS read/write and Spark job submission BEFORE any application code.

### Deliverables
1. `docker/docker-compose.yml` with all 7 services (namenode, datanode, resourcemanager, nodemanager, spark-master, spark-worker, historyserver).
2. Hadoop XML configs (`core-site.xml`, `hdfs-site.xml`, `mapred-site.xml`, `yarn-site.xml`) mounted into containers.
   - `fs.defaultFS = hdfs://namenode:8020`
   - `dfs.replication = 1` (single datanode)
   - `mapreduce.framework.name = yarn`
3. `docker/spark/spark-defaults.conf` pointing to `spark://spark-master:7077`.
4. HDFS directories created: `/logistics/raw/`, `/logistics/cleaned/`, `/logistics/results/`.

### Technical Notes
- **Hadoop images:** `apache/hadoop:3`. Fallback: `bde2020/hadoop-namenode:2.0.0-hadoop3.2.1-java8` if configuration issues arise.
- **Spark images:** `bitnami/spark:3.5` with `SPARK_MODE=master|worker`.
- **Networking:** All services on a single Docker bridge network (`logistics-net`).

### N2E Verification Gate 1 — Cluster Health

```bash
# 1. Start cluster
docker-compose -f docker/docker-compose.yml up -d

# 2. Verify NameNode is active
curl -s http://localhost:9870/jmx?qry=Hadoop:service=NameNode,name=NameNodeStatus

# 3. Verify HDFS is writable
docker exec namenode hdfs dfs -mkdir -p /logistics/raw /logistics/cleaned /logistics/results
docker exec namenode hdfs dfs -ls /logistics/

# 4. Round-trip test: upload and read a file
echo "test,data,row" > /tmp/test_hdfs.csv
docker cp /tmp/test_hdfs.csv namenode:/tmp/test_hdfs.csv
docker exec namenode hdfs dfs -put /tmp/test_hdfs.csv /logistics/raw/
docker exec namenode hdfs dfs -cat /logistics/raw/test_hdfs.csv

# 5. Verify Spark cluster (at least 1 alive worker)
curl -s http://localhost:8080 | grep "Alive Workers"

# 6. Submit trivial Spark job
docker exec spark-master spark-submit --master spark://spark-master:7077 \
  --class org.apache.spark.examples.SparkPi \
  /opt/bitnami/spark/examples/jars/spark-examples*.jar 10

# 7. Verify YARN ResourceManager
curl -s http://localhost:8088/ws/v1/cluster/info
```

**Pass Criteria:** All 7 checks succeed. Cluster stable for 60 seconds post-startup.

---

## Phase 2: Foundation & Mock Data (FastAPI + Next.js + SQLite)

**Objective:** Build the application skeleton with seeded data. Runs entirely on the host, independent of Docker.

### Deliverables
1. **SQLite Schema** (SQLAlchemy):
   - `orders`: id, tracking_number, pickup_lat/lng, delivery_lat/lng, zone (A/B/C), status (pending/in_transit/delivered/delayed), driver_id, created_at, delivered_at, sla_deadline, delay_minutes
   - `drivers`: id, name, current_lat/lng, status (idle/en_route/delivering), assigned_zone
   - `zones`: id, name, center_lat/lng, radius_km
2. **Seed Script:** 500 orders across 3 zones (realistic city coordinates), 15 drivers, ~30% with delay.
3. **FastAPI Endpoints:** `GET /api/orders`, `GET /api/orders/{id}`, `GET /api/drivers`, `GET /api/zones`.
4. **Next.js Skeleton:** App Router + Tailwind dark theme, home page showing order count from API.

### N2E Verification Gate 2 — API and Data

```bash
cd backend && python -m app.seed
uvicorn app.main:app --reload &
curl http://localhost:8000/api/orders?limit=5 | python -m json.tool
curl http://localhost:8000/api/drivers | python -m json.tool
cd frontend && npm run dev &
cd backend && pytest tests/test_api.py -v
```

**Pass Criteria:** API returns valid JSON, frontend renders, all tests green.

---

## Phase 3: Control Tower Live Ops (WebSockets + Map)

**Objective:** Real-time driver tracking on a map with simulated movement.

### Deliverables
1. **WebSocket endpoint** `WS /ws/tracking` — broadcasts driver positions every 3 seconds.
2. **Simulation service** — drivers move along pickup-to-delivery paths with GPS jitter.
3. **Map UI** — react-leaflet with OpenStreetMap, color-coded markers (Green/Yellow/Red), smooth transitions.
4. **Order Sidebar** — active orders with real-time status updates.

### N2E Verification Gate 3 — Live Tracking

```bash
uvicorn app.main:app --reload
npx wscat -c ws://localhost:8000/ws/tracking
# Verify: JSON messages every 3 seconds with driver positions
# Visual: markers move on map at localhost:3000 without page refresh
cd backend && pytest tests/test_api.py -v -k "websocket"
```

**Pass Criteria:** Markers move on map. WebSocket delivers valid JSON every 3s. Green/Yellow/Red colors appear based on SLA logic.

---

## Phase 4: HDFS Integration & MapReduce Pipeline

**Objective:** Bridge live ops data into the big data layer. Export completed orders to HDFS, clean with MapReduce.

### Deliverables
1. **HDFS Export Service** (`hdfs_export.py`):
   - Queries completed/delayed orders from SQLite → CSV
   - Uploads to `/logistics/raw/delivery_logs_YYYYMMDD.csv` via WebHDFS or `docker exec`
   - Exposed as `POST /api/export-to-hdfs`
2. **MapReduce Job** (Hadoop Streaming, Python):
   - **Mapper:** Validates CSV rows (drop nulls, invalid coords, negative delay). Emits `Zone\tDriverID,Lat,Lng,Status,DelayTime,Timestamp`.
   - **Reducer:** Aggregates per zone, counts deliveries, sums delay, flags anomalies (DelayTime > 60min). Outputs cleaned CSV to `/logistics/cleaned/`.
3. **FastAPI trigger:** `POST /api/run-mapreduce` — executes MapReduce job via subprocess.

### N2E Verification Gate 4 — Data Pipeline

```bash
docker-compose -f docker/docker-compose.yml ps
curl -X POST http://localhost:8000/api/export-to-hdfs
docker exec namenode hdfs dfs -ls /logistics/raw/
docker exec namenode hdfs dfs -head /logistics/raw/delivery_logs_20260320.csv
# Run MapReduce via Hadoop Streaming
docker exec namenode hdfs dfs -cat /logistics/cleaned/run_20260320/part-00000 | head -5
cd backend && pytest tests/test_hdfs_export.py tests/test_mapreduce.py -v
```

**Pass Criteria:** Data flows SQLite → HDFS raw → MapReduce → HDFS cleaned. No data loss (cleaned + error rows = raw input).

---

## Phase 5: PySpark Analytics on Spark Cluster

**Objective:** Run PySpark jobs on the Spark cluster reading cleaned data from HDFS.

### Deliverables
1. **zone_analytics.py** — avg delay/zone, total deliveries/zone, peak hour, overload score.
2. **driver_utilization.py** — active/idle ratio, deliveries/hour, avg distance/delivery.
3. **route_efficiency.py** — straight-line vs actual time ratio, slowest routes.
4. **delay_prediction.py** — heuristic risk scoring (zone overload + peak hour + distance > 5km → HIGH risk).
5. **FastAPI Analytics Router:**
   - `POST /api/run-spark/{job_name}` — submit Spark job to cluster
   - `GET /api/analytics/zones` — latest zone analytics from HDFS
   - `GET /api/analytics/drivers` — latest driver utilization
   - `GET /api/analytics/routes` — latest route efficiency
   - `GET /api/analytics/delay-risk` — latest delay predictions

### N2E Verification Gate 5 — Spark Analytics

```bash
docker exec spark-master spark-submit \
  --master spark://spark-master:7077 \
  --conf spark.hadoop.fs.defaultFS=hdfs://namenode:8020 \
  /spark_jobs/zone_analytics.py
docker exec namenode hdfs dfs -cat /logistics/results/zone_analytics/part-00000
curl http://localhost:8000/api/analytics/zones | python -m json.tool
curl http://localhost:8000/api/analytics/delay-risk | python -m json.tool
cd backend && pytest tests/test_spark_jobs.py -v
```

**Pass Criteria:** All 4 Spark jobs produce valid JSON in HDFS. FastAPI serves results correctly. Unit tests pass (mocked DataFrames per SKILL.md). Jobs complete < 30 seconds.

---

## Phase 6: Analytics Dashboard & Smart Features

**Objective:** Full integration — Next.js dashboard consuming Spark results + delay alerts on Control Tower.

### Deliverables
1. **Analytics Dashboard** (`/analytics`):
   - Cards: total deliveries, avg delay, best/worst zone, top driver
   - Bar chart: deliveries/zone (color-coded by overload)
   - Heatmap overlay: zone overload intensity on map
   - Table: driver utilization rankings
2. **Alert Panel:**
   - Reads delay-risk predictions from `/api/analytics/delay-risk`
   - RED alert: driver > 2km from destination AND SLA < 10min
   - YELLOW alert: delay prediction HIGH for current zone-hour
   - Slide-in animation from right
3. **Pipeline Orchestration Button:** "Run Analytics Pipeline" triggers export → MapReduce → Spark → refresh sequentially with progress indicator.

### N2E Verification Gate 6 — Full System

```bash
# Start everything
docker-compose -f docker/docker-compose.yml up -d
cd backend && uvicorn app.main:app --reload &
cd frontend && npm run dev &

# Run full pipeline
curl -X POST http://localhost:8000/api/export-to-hdfs
curl -X POST http://localhost:8000/api/run-mapreduce
curl -X POST http://localhost:8000/api/run-spark/zone_analytics
curl -X POST http://localhost:8000/api/run-spark/driver_utilization
curl -X POST http://localhost:8000/api/run-spark/route_efficiency
curl -X POST http://localhost:8000/api/run-spark/delay_prediction

# Verify all analytics endpoints
curl http://localhost:8000/api/analytics/zones | python -m json.tool
curl http://localhost:8000/api/analytics/drivers | python -m json.tool
curl http://localhost:8000/api/analytics/routes | python -m json.tool
curl http://localhost:8000/api/analytics/delay-risk | python -m json.tool

# Visual verification at localhost:3000 and localhost:3000/analytics
cd backend && pytest -v
```

**Pass Criteria:** Full data flow works end-to-end. Map shows live color-coded markers. Dashboard shows Spark-computed metrics. All tests pass. Cluster remains stable.

---

## Phase Dependency Graph

```
Phase 1 (Docker/Hadoop/Spark)
    │
    v
Phase 2 (FastAPI/Next.js/SQLite) ───────> Phase 3 (WebSocket/Map/Live Ops)
    │                                              │
    v                                              │
Phase 4 (HDFS Export + MapReduce) <────────────────┘
    │
    v
Phase 5 (PySpark on Spark Cluster)
    │
    v
Phase 6 (Dashboard + Alerts + Full Integration)
```

> Phases 1 & 2 can run in parallel. Phase 1 MUST pass its N2E gate before Phase 4 begins. Phase 3 can proceed in parallel with Phase 4.
