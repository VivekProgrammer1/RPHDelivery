# PharmaEdgeFlow: Bandwidth & Cost Optimization Dashboard UI Design (Task PRJ-B0FC-0036)

## Overview
This document specifies the UI component hierarchy, visual layout wireframe, and dynamic chart specs for the Bandwidth & Cost Optimization Dashboard.

---

## 1. UI Component Architecture

```mermaid
graph TD
    A["Dashboard Header (Title & 5-Min Refresh Counter)"] --> B["Filters Bar (Region & Link Type Dropdowns)"]
    B --> C["Metric Stat Cards (Data GB, Est. Cost $, Avg Mbps, Active Regions)"]
    C --> D["Visual Telemetry Charts Grid"]
    D --> D1["Dynamic SVG Polyline Chart: Bandwidth Rate (Mbps)"]
    D --> D2["Dynamic Cost Breakdown Progress Bars ($ USD per Link Type)"]
    C --> E["Audit Log Table (5-Minute Interval Telemetry Rows)"]
```

---

## 2. Component Wireframe Layout

- **Header Bar**:
  - `Title`: PharmaEdgeFlow — Bandwidth Cost Optimization Dashboard
  - `Auto-Refresh Badge`: 5-Min Timer Countdown (`300s -> 0s`)

- **Filtering Bar**:
  - `Region Dropdown`: Filter across Tier-2 Hub, Tier-3 North/West, Tier-4 Rural.
  - `Link Type Dropdown`: Filter Primary Fiber ($0.02/GB), Backup Satellite ($0.45/GB), Cellular LTE ($0.15/GB).

- **Charts & Visualizations**:
  - **Bandwidth Telemetry Polyline SVG**: Plots Mbps rates over 5-minute interval windows.
  - **Cost Breakdown Bar Chart**: Visualizes relative expense share across active network link types.

---

## 3. API Data Contract

- **Endpoint**: `GET /api/bandwidth/metrics`
- **Parameters**: `region` (string), `link_type` (string), `limit` (integer)
- **Response Format**:
```json
{
  "last_refresh_utc": "2026-07-21T16:15:00Z",
  "auto_refresh_interval_seconds": 300,
  "summary": {
    "total_gb_transferred": 142.85,
    "total_cost_usd": 12.45,
    "average_bandwidth_mbps": 28.4,
    "active_regions_count": 4
  },
  "recent_time_series": [...]
}
```
