# Logistics Intelligence Platform - Core Directives

## 1. Project Overview
- A Last-Mile Logistics Control Tower combining live operations (FastAPI/Next.js) with Big Data Analytics (PySpark).
- **Tone for Demo:** Enterprise SaaS (Uber + Datadog style), dark/light hybrid UI, map-first.

## 2. Tech Stack & Execution Rules
- **Frontend:** Next.js (App Router), Tailwind CSS, React-Leaflet.
- **Backend:** FastAPI, SQLite, SQLAlchemy, WebSockets for live updates.
- **Analytics:** PySpark (Local Mode) for historical data processing.
- **Rule:** Never use paid APIs. Use OpenStreetMap for maps and mock realistic coordinate data for routes.

## 3. Context & Workflow Management (shanraisshan rules)
- **Explore -> Plan -> Execute -> Verify.** Never write code without explicit plan approval.
- Keep context lean. Do not load UI libraries when working on PySpark backend.
- Use `/compact` every 10-15 prompts to avoid the "agent dumb zone".
- Use the `ultrathink` keyword in your prompts if you are solving complex routing logic.

## 4. N2E Verification & Blast Radius
- Before committing any feature, you MUST write and run tests verifying the End-to-End flow.
- Blast Radius check: If modifying the Database schema, you must explicitly list which frontend components will break and update them in the same workflow.
- Visual verification: For the Control Tower map, generate dummy WebSocket data and confirm terminal logs show successful data parsing before building the UI.

## 5. Commands
- `npm run dev` (Frontend)
- `uvicorn app.main:app --reload` (Backend)
- `pytest` (Backend N2E Tests)