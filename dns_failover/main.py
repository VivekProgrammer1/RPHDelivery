"""
FastAPI Server & Prometheus Exporter for DNS Outage Detection & Monitoring (Task PRJ-B0FC-0034)
Exposes:
- GET /metrics (Prometheus metric format)
- GET /api/dns/status (Full engine state & health metrics)
- GET /api/alerts (Active alert history)
- POST /simulate/link-state (Outage injection for testing)
"""

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
from typing import Dict, Any
from health_checker import DNSFailoverEngine

app = FastAPI(
    title="PharmaEdgeFlow - Outage Detection & Prometheus Exporter Service",
    description="Monitors Regional Pharmacy Link Health, Exports Prometheus Metrics, and Dispatches Outage Alerts",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

node_states = {
    "primary": True,
    "backup": True
}

engine = DNSFailoverEngine(
    domain_name="dist.pharmaedgeflow.internal",
    primary_endpoint="http://127.0.0.1:8000/mock/primary/health",
    backup_endpoint="http://127.0.0.1:8000/mock/backup/health",
    check_interval=2.0,
    consecutive_failures_threshold=3,
    consecutive_successes_threshold=2
)

async def run_loop():
    while engine._is_running:
        try:
            await engine.evaluate_health_cycle()
        except Exception as e:
            print(f"Error in outage detection loop: {e}")
        await asyncio.sleep(engine.check_interval)

@app.on_event("startup")
async def startup_event():
    engine._is_running = True
    asyncio.create_task(run_loop())

@app.on_event("shutdown")
async def shutdown_event():
    engine._is_running = False

# --- MOCK LINK ENDPOINTS ---
@app.get("/mock/primary/health")
async def mock_primary_health():
    if not node_states["primary"]:
        raise HTTPException(status_code=503, detail="Primary Regional Fiber Outage")
    return {"status": "OK", "link": "Primary Regional Fiber Gateway", "latency_ms": 12.4}

@app.get("/mock/backup/health")
async def mock_backup_health():
    if not node_states["backup"]:
        raise HTTPException(status_code=503, detail="Backup Satellite Link Outage")
    return {"status": "OK", "link": "Backup Satellite Link Gateway", "latency_ms": 105.8}

# --- SIMULATION CONTROL ---
class LinkSimRequest(BaseModel):
    link: str
    online: bool

@app.post("/simulate/link-state")
async def set_link_state(req: LinkSimRequest):
    if req.link not in node_states:
        raise HTTPException(status_code=400, detail="Invalid link. Use 'primary' or 'backup'.")
    node_states[req.link] = req.online
    return {
        "message": f"Link '{req.link}' status set to {'ONLINE' if req.online else 'OFFLINE'}",
        "link_states": node_states
    }

# --- PROMETHEUS METRICS SCRAPE ENDPOINT (Task PRJ-B0FC-0034) ---
@app.get("/metrics")
async def prometheus_metrics():
    """Prometheus Scrape Target returning plain-text metrics."""
    content = engine.generate_prometheus_metrics()
    return Response(content=content, media_type="text/plain; version=0.0.4; charset=utf-8")

# --- ENGINE STATUS & ALERTING ENDPOINTS ---
@app.get("/api/dns/status")
async def get_dns_status():
    return engine.get_status()

@app.get("/api/dns/changelogs")
async def get_dns_changelogs():
    """Task PRJ-B0FC-0035: Returns persistent DNS record change log from disk."""
    from dns_provider_api import AutomatedDNSUpdater
    logs = AutomatedDNSUpdater.get_persistent_change_logs(50)
    return {
        "total_changes": len(logs),
        "log_file": "logs/dns_changes.log",
        "changes": logs
    }

@app.get("/api/alerts")
async def get_alerts():
    return {
        "total_alerts": len(engine.alert_dispatcher.alert_history),
        "alerts": engine.alert_dispatcher.get_recent_alerts(20)
    }
