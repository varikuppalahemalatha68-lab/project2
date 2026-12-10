# SurakshaGrid — AI-Powered Global Disaster Intelligence & Supply Chain Platform

> **[PROTOTYPE / DEMONSTRATION]** — Starting with an India-focused flood emergency scenario (Chennai, Tamil Nadu). All simulated weather, road, supply, and vehicle data is explicitly tagged `SIMULATED DEMO DATA`.

## Completed Modules (Phases 1–10)
- **Phase 1**: Responsive React + Tailwind CSS Command Dashboard & FastAPI backend.
- **Phase 2**: SQLite ORM database (PostgreSQL/PostGIS-ready), JWT + bcrypt auth, 6-role RBAC, location-sharing consent, and immutable Audit Logs.
- **Phase 3**: Early Warning Alerts (`Informational`, `Advisory`, `Warning`, `Critical`) + weather risk snapshot (with offline fallback).
- **Phase 4**: Two-Channel Live Feed (`Official Updates` with verified badges vs `Community Updates` with AI duplicate/consistency/urgency moderation).
- **Phase 5**: Interactive OpenStreetMap (`react-leaflet`) SafeRoute navigation (`CONFIRMED_SAFE`, `HAZARD_REPORTED`, `UNKNOWN` — never assumes unknown roads are safe).
- **Phase 6**: Emergency Assistance requests with location consent, urgency scoring, and relief centre matching.
- **Phase 7**: Regional Suppliers, Inventory tracking, and Shortage Alerts.
- **Phase 8**: Simulated GPS Vehicle Tracking + **Human-in-the-Loop (HITL) Approval Queue** for dispatches.
- **Phase 9**: **10-Agent LangGraph Multi-Agent Orchestrator** + Central AI Orchestrator.
- **Phase 10**: Seeded **Chennai Flood Emergency Demo** & automated `pytest` end-to-end suite.

## Demo Accounts (Password: `Demo@1234`)
- `citizen@demo.in` (General Public)
- `authority@demo.in` (Verified Government Authority)
- `responder@demo.in` (Emergency Response Team)
- `supplier@demo.in` (Supplier)
- `delivery@demo.in` (Delivery Team)
- `admin@demo.in` (Administrator)

## Running Locally

### 1. Backend (FastAPI + LangGraph)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### 2. Frontend (React + Vite + Leaflet)
```powershell
cd frontend
npm.cmd run dev
```
Open: `http://localhost:5173`

### 3. Run Automated Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
R