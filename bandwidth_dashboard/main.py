"""
FastAPI Server & Interactive Dashboard UI for Bandwidth & Cost Optimization (Task: PRJ-B0FC-0036)
Includes:
- Dynamic Region & Link Type Filtering
- Real-time SVG Visual Charts for Bandwidth Rate (Mbps) & Cost Distribution ($)
- Wireframe component hierarchy and responsive layout
"""

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from bandwidth_analytics import BandwidthTelemetryEngine, REGIONS, COST_PER_GB
from data_integrator import UnifiedDataAggregator

app = FastAPI(
    title="PharmaEdgeFlow - Bandwidth Cost Optimization Dashboard",
    description="Real-Time Network Telemetry, Region Filtering, and Visual Charts for Regional Pharmacy Distribution",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = BandwidthTelemetryEngine()
data_aggregator = UnifiedDataAggregator()

@app.get("/api/bandwidth/metrics")
async def get_bandwidth_metrics(
    region: Optional[str] = Query("all", description="Filter by region ID or 'all'"),
    link_type: Optional[str] = Query("all", description="Filter by link type ('primary_fiber', 'backup_satellite', 'cellular_lte', or 'all')"),
    limit: int = Query(30, ge=5, le=100)
):
    return engine.get_filtered_metrics(region_filter=region, link_type_filter=link_type, limit_samples=limit)

@app.get("/api/bandwidth/aggregated-sources")
async def get_aggregated_sources():
    """Task PRJ-B0FC-0037 & PRJ-B0FC-0038: Integrated Network Monitoring & Billing APIs endpoint with error fallback."""
    return await data_aggregator.get_aggregated_bandwidth_and_costs()

@app.post("/api/bandwidth/config/polling-interval")
async def set_polling_interval(seconds: int = Query(..., ge=1, le=3600)):
    """Task PRJ-B0FC-0038: Configures periodic data refresh polling interval."""
    try:
        updated = data_aggregator.set_polling_interval(seconds)
        return {
            "message": f"Polling interval successfully updated to {updated} seconds.",
            "polling_interval_seconds": updated
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/bandwidth/regions")
async def get_regions():
    return {
        "regions": REGIONS,
        "link_types": list(COST_PER_GB.keys()),
        "cost_schedule": COST_PER_GB
    }

@app.get("/", response_class=HTMLResponse)
async def get_dashboard_ui():
    return HTMLResponse(content=DASHBOARD_HTML)

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PharmaEdgeFlow | Bandwidth & Cost Dashboard (PRJ-B0FC-0036)</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0f172a;
            --card-bg: #1e293b;
            --border-color: #334155;
            --accent-blue: #38bdf8;
            --accent-green: #4ade80;
            --accent-purple: #a855f7;
            --accent-amber: #fbbf24;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }
        body { background-color: var(--bg-dark); color: var(--text-main); padding: 24px; }
        
        .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; border-bottom: 1px solid var(--border-color); padding-bottom: 16px; }
        .header h1 { font-size: 1.6rem; font-weight: 700; color: var(--accent-blue); display: flex; align-items: center; gap: 10px; }
        .refresh-badge { background: #0284c7; color: white; padding: 6px 12px; border-radius: 20px; font-size: 0.85rem; font-weight: 500; display: flex; align-items: center; gap: 6px; }

        /* Task PRJ-B0FC-0036: Region & Link Filters */
        .filters-bar { background: var(--card-bg); padding: 16px 20px; border-radius: 12px; border: 1px solid var(--border-color); display: flex; gap: 20px; align-items: center; margin-bottom: 24px; }
        .filter-group { display: flex; flex-direction: column; gap: 6px; }
        .filter-group label { font-size: 0.8rem; font-weight: 600; text-transform: uppercase; color: var(--text-muted); }
        select { background: #0f172a; color: var(--text-main); border: 1px solid var(--border-color); padding: 8px 14px; border-radius: 6px; font-size: 0.9rem; outline: none; }
        
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; margin-bottom: 24px; }
        .stat-card { background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 12px; padding: 20px; }
        .stat-title { font-size: 0.85rem; color: var(--text-muted); text-transform: uppercase; font-weight: 600; margin-bottom: 8px; }
        .stat-value { font-size: 1.8rem; font-weight: 700; color: var(--text-main); }
        .stat-sub { font-size: 0.8rem; color: var(--accent-green); margin-top: 4px; }

        /* Task PRJ-B0FC-0036: Charts Layout */
        .charts-grid { display: grid; grid-template-columns: 2fr 1fr; gap: 24px; margin-bottom: 24px; }
        .card { background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 12px; padding: 20px; }
        .card-header { font-size: 1.1rem; font-weight: 600; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; }

        .chart-container { width: 100%; height: 220px; position: relative; }
        svg { width: 100%; height: 100%; }

        table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.88rem; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid var(--border-color); }
        th { color: var(--text-muted); font-weight: 600; }
        .badge { padding: 4px 8px; border-radius: 4px; font-weight: 600; font-size: 0.75rem; text-transform: uppercase; }
        .badge-primary { background: rgba(56, 189, 248, 0.2); color: var(--accent-blue); }
        .badge-backup { background: rgba(251, 191, 36, 0.2); color: var(--accent-amber); }
        .badge-lte { background: rgba(168, 85, 247, 0.2); color: var(--accent-purple); }

        .cost-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--border-color); }
        .cost-bar-container { background: #0f172a; height: 8px; border-radius: 4px; overflow: hidden; margin-top: 6px; }
        .cost-bar-fill { height: 100%; background: var(--accent-blue); border-radius: 4px; }
    </style>
</head>
<body>
    <div class="header">
        <h1><span>📡</span> PharmaEdgeFlow — Bandwidth Cost Optimization Dashboard</h1>
        <div class="refresh-badge">
            <span>⏱️ 5-Min Auto Refresh</span>
            <span id="countdown">300s</span>
        </div>
    </div>

    <!-- Task PRJ-B0FC-0036: Region/Link Filters -->
    <div class="filters-bar">
        <div class="filter-group">
            <label for="regionSelect">Filter Region</label>
            <select id="regionSelect" onchange="fetchMetrics()">
                <option value="all">All Regions (Tier 2/3/4)</option>
                <option value="north_tier2">North Region (Tier-2 Hub)</option>
                <option value="east_tier3">East Region (Tier-3 Town)</option>
                <option value="south_tier4">South Region (Tier-4 Rural)</option>
                <option value="west_tier3">West Region (Tier-3 Town)</option>
            </select>
        </div>
        <div class="filter-group">
            <label for="linkSelect">Filter Link Type</label>
            <select id="linkSelect" onchange="fetchMetrics()">
                <option value="all">All Link Types</option>
                <option value="primary_fiber">Primary Fiber ($0.02/GB)</option>
                <option value="backup_satellite">Backup Satellite ($0.45/GB)</option>
                <option value="cellular_lte">Cellular LTE ($0.15/GB)</option>
            </select>
        </div>
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-title">Total Data Transferred</div>
            <div class="stat-value" id="valTotalGb">0.00 GB</div>
            <div class="stat-sub">Across selected links</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">Est. Network Cost</div>
            <div class="stat-value" id="valTotalCost" style="color: var(--accent-amber);">$0.00</div>
            <div class="stat-sub">Cost-optimized routing active</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">Avg Bandwidth Rate</div>
            <div class="stat-value" id="valAvgMbps" style="color: var(--accent-blue);">0.00 Mbps</div>
            <div class="stat-sub">Real-time edge throughput</div>
        </div>
        <div class="stat-card">
            <div class="stat-title">Active Regional Nodes</div>
            <div class="stat-value" id="valRegions">0</div>
            <div class="stat-sub">Connected regional pharmacy hubs</div>
        </div>
    </div>

    <!-- Task PRJ-B0FC-0036: Bandwidth & Cost Visual Charts -->
    <div class="charts-grid">
        <div class="card">
            <div class="card-header">
                <span>📈 Bandwidth Telemetry Rate (Mbps over 5-Min Intervals)</span>
            </div>
            <div class="chart-container">
                <svg id="bandwidthSvgChart" viewBox="0 0 500 150" preserveAspectRatio="none">
                    <polyline fill="none" stroke="#38bdf8" stroke-width="3" points="0,100 50,80 100,110 150,40 200,60 250,30 300,70 350,50 400,90 450,20 500,60" />
                </svg>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <span>💰 Link Cost Breakdown ($ USD)</span>
            </div>
            <div id="costBreakdown">
                <div class="cost-row-wrapper" style="margin-bottom: 12px;">
                    <div style="display:flex; justify-content:space-between; font-size: 0.85rem;">
                        <span>Primary Fiber ($0.02/GB)</span>
                        <span id="costPrimary" style="font-weight:700;">$0.00</span>
                    </div>
                    <div class="cost-bar-container"><div id="barPrimary" class="cost-bar-fill" style="width: 60%; background:#38bdf8;"></div></div>
                </div>
                <div class="cost-row-wrapper" style="margin-bottom: 12px;">
                    <div style="display:flex; justify-content:space-between; font-size: 0.85rem;">
                        <span>Backup Satellite ($0.45/GB)</span>
                        <span id="costSatellite" style="font-weight:700; color:#fbbf24;">$0.00</span>
                    </div>
                    <div class="cost-bar-container"><div id="barSatellite" class="cost-bar-fill" style="width: 25%; background:#fbbf24;"></div></div>
                </div>
                <div class="cost-row-wrapper">
                    <div style="display:flex; justify-content:space-between; font-size: 0.85rem;">
                        <span>Cellular LTE ($0.15/GB)</span>
                        <span id="costLte" style="font-weight:700; color:#a855f7;">$0.00</span>
                    </div>
                    <div class="cost-bar-container"><div id="barLte" class="cost-bar-fill" style="width: 15%; background:#a855f7;"></div></div>
                </div>
            </div>
        </div>
    </div>

    <div class="card">
        <div class="card-header">
            <span>📋 Interval Telemetry Audit Log</span>
        </div>
        <table>
            <thead>
                <tr>
                    <th>Timestamp (UTC)</th>
                    <th>Region</th>
                    <th>Link Type</th>
                    <th>Bandwidth (Mbps)</th>
                    <th>Data (GB)</th>
                    <th>Est. Cost ($)</th>
                </tr>
            </thead>
            <tbody id="telemetryTable">
                <tr><td colspan="6" style="text-align: center;">Loading telemetry data...</td></tr>
            </tbody>
        </table>
    </div>

    <script>
        let secondsLeft = 300;

        async function fetchMetrics() {
            const region = document.getElementById('regionSelect').value;
            const linkType = document.getElementById('linkSelect').value;
            
            try {
                const res = await fetch(`/api/bandwidth/metrics?region=${region}&link_type=${linkType}&limit=15`);
                const data = await res.json();
                
                document.getElementById('valTotalGb').innerText = `${data.summary.total_gb_transferred} GB`;
                document.getElementById('valTotalCost').innerText = `$${data.summary.total_cost_usd}`;
                document.getElementById('valAvgMbps').innerText = `${data.summary.average_bandwidth_mbps} Mbps`;
                document.getElementById('valRegions').innerText = data.summary.active_regions_count;

                if (data.cost_breakdown_by_link) {
                    const cPrim = data.cost_breakdown_by_link.primary_fiber?.total_cost_usd || 0.00;
                    const cSat = data.cost_breakdown_by_link.backup_satellite?.total_cost_usd || 0.00;
                    const cLte = data.cost_breakdown_by_link.cellular_lte?.total_cost_usd || 0.00;
                    const totalCost = (cPrim + cSat + cLte) || 1.0;

                    document.getElementById('costPrimary').innerText = `$${cPrim}`;
                    document.getElementById('costSatellite').innerText = `$${cSat}`;
                    document.getElementById('costLte').innerText = `$${cLte}`;

                    document.getElementById('barPrimary').style.width = `${Math.min(100, Math.round((cPrim / totalCost) * 100))}%`;
                    document.getElementById('barSatellite').style.width = `${Math.min(100, Math.round((cSat / totalCost) * 100))}%`;
                    document.getElementById('barLte').style.width = `${Math.min(100, Math.round((cLte / totalCost) * 100))}%`;
                }

                // Render Dynamic Polyline SVG Bandwidth Chart
                const samples = data.recent_time_series.slice(-10);
                if (samples.length > 1) {
                    const maxMbps = Math.max(...samples.map(s => s.bandwidth_mbps)) || 50;
                    const points = samples.map((s, idx) => {
                        const x = Math.round((idx / (samples.length - 1)) * 500);
                        const y = Math.round(140 - ((s.bandwidth_mbps / maxMbps) * 120));
                        return `${x},${y}`;
                    }).join(' ');
                    document.getElementById('bandwidthSvgChart').innerHTML = `<polyline fill="none" stroke="#38bdf8" stroke-width="3" points="${points}" />`;
                }

                const tbody = document.getElementById('telemetryTable');
                tbody.innerHTML = '';
                
                data.recent_time_series.reverse().forEach(row => {
                    const tr = document.createElement('tr');
                    const badgeClass = row.link_type === 'primary_fiber' ? 'badge-primary' : (row.link_type === 'backup_satellite' ? 'badge-backup' : 'badge-lte');
                    tr.innerHTML = `
                        <td>${row.timestamp.substring(11, 19)}</td>
                        <td>${row.region_name}</td>
                        <td><span class="badge ${badgeClass}">${row.link_type.replace('_', ' ')}</span></td>
                        <td>${row.bandwidth_mbps} Mbps</td>
                        <td>${row.gb_transferred} GB</td>
                        <td>$${row.estimated_cost_usd}</td>
                    `;
                    tbody.appendChild(tr);
                });
            } catch (err) {
                console.error("Failed to load metrics:", err);
            }
        }

        setInterval(() => {
            secondsLeft--;
            if (secondsLeft <= 0) {
                secondsLeft = 300;
                fetchMetrics();
            }
            document.getElementById('countdown').innerText = `${secondsLeft}s`;
        }, 1000);

        fetchMetrics();
    </script>
</body>
</html>
"""
