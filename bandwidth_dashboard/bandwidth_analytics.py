"""
PharmaEdgeFlow - Bandwidth Cost & Telemetry Analytics Service
Story: Bandwidth Cost Optimization Dashboard
Tracks real-time bandwidth usage (Mbps, GB transferred), link cost models ($/GB),
regional distributions, and routing cost optimizations across regional pharmacy networks.
"""

import time
import random
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

# Link Cost Coefficients ($ per GB transferred)
COST_PER_GB = {
    "primary_fiber": 0.02,     # Low cost high bandwidth
    "backup_satellite": 0.45,  # High cost satellite link
    "cellular_lte": 0.15,      # Medium cost cellular link
}

REGIONS = [
    {"id": "north_tier2", "name": "North Region (Tier-2 Hub)", "active_link": "primary_fiber"},
    {"id": "east_tier3", "name": "East Region (Tier-3 Town)", "active_link": "primary_fiber"},
    {"id": "south_tier4", "name": "South Region (Tier-4 Rural)", "active_link": "backup_satellite"},
    {"id": "west_tier3", "name": "West Region (Tier-3 Town)", "active_link": "cellular_lte"},
]

class BandwidthTelemetryEngine:
    def __init__(self):
        self.last_update = time.time()
        self.historical_samples: List[Dict[str, Any]] = []
        self._generate_initial_history()

    def _generate_initial_history(self):
        """Generates past 24 hours of 5-minute telemetry intervals."""
        now = time.time()
        # 24 hours * 12 (5-min intervals) = 288 data points
        for i in range(288, 0, -1):
            ts = now - (i * 300)
            iso_time = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
            
            for reg in REGIONS:
                # Randomize realistic bandwidth (Mbps) and throughput
                base_mbps = 45.0 if "tier2" in reg["id"] else 12.0
                mbps = max(1.5, base_mbps + random.uniform(-5.0, 10.0))
                gb_transferred = round((mbps * 300 / 8) / 1024, 3) # Megabits over 5 mins -> Gigabytes
                link_type = reg["active_link"]
                unit_cost = COST_PER_GB.get(link_type, 0.05)
                est_cost = round(gb_transferred * unit_cost, 4)

                self.historical_samples.append({
                    "timestamp": iso_time,
                    "epoch_ts": ts,
                    "region_id": reg["id"],
                    "region_name": reg["name"],
                    "link_type": link_type,
                    "bandwidth_mbps": round(mbps, 2),
                    "gb_transferred": gb_transferred,
                    "unit_cost_per_gb": unit_cost,
                    "estimated_cost_usd": est_cost
                })

    def get_filtered_metrics(
        self,
        region_filter: Optional[str] = None,
        link_type_filter: Optional[str] = None,
        limit_samples: int = 50
    ) -> Dict[str, Any]:
        """Acceptance Criteria: Displays real-time bandwidth & cost metrics with region & link filtering."""
        filtered = self.historical_samples

        if region_filter and region_filter != "all":
            filtered = [s for s in filtered if s["region_id"] == region_filter]

        if link_type_filter and link_type_filter != "all":
            filtered = [s for s in filtered if s["link_type"] == link_type_filter]

        # Calculate Aggregates
        total_gb = sum(s["gb_transferred"] for s in filtered)
        total_cost = sum(s["estimated_cost_usd"] for s in filtered)
        avg_mbps = (sum(s["bandwidth_mbps"] for s in filtered) / len(filtered)) if filtered else 0.0

        # Group by Link Type for breakdown
        by_link_type = {}
        for link in COST_PER_GB.keys():
            link_samples = [s for s in filtered if s["link_type"] == link]
            link_gb = sum(s["gb_transferred"] for s in link_samples)
            link_cost = sum(s["estimated_cost_usd"] for s in link_samples)
            by_link_type[link] = {
                "total_gb": round(link_gb, 2),
                "total_cost_usd": round(link_cost, 2),
                "unit_cost_per_gb": COST_PER_GB[link]
            }

        # Time series data for 5-minute interval charts
        recent_samples = filtered[-limit_samples:]

        return {
            "last_refresh_utc": datetime.now(timezone.utc).isoformat(),
            "auto_refresh_interval_seconds": 300, # 5 minutes auto refresh requirement
            "applied_filters": {
                "region": region_filter or "all",
                "link_type": link_type_filter or "all"
            },
            "summary": {
                "total_gb_transferred": round(total_gb, 2),
                "total_cost_usd": round(total_cost, 2),
                "average_bandwidth_mbps": round(avg_mbps, 2),
                "active_regions_count": len(set(s["region_id"] for s in filtered))
            },
            "cost_breakdown_by_link": by_link_type,
            "recent_time_series": recent_samples
        }
