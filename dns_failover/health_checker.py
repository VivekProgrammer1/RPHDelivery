"""
PharmaEdgeFlow - DNS Failover Engine & Outage Detection Daemon
Task: PRJ-B0FC-0034
Monitors primary and backup regional pharmacy links, measures latencies,
generates Prometheus metrics, and dispatches P1 CRITICAL alerts on failover.
"""

import asyncio
import logging
import sys
import time
from typing import Dict, Any, Tuple
from datetime import datetime, timezone
import urllib.request
import urllib.error
from alerting import AlertDispatcher
from dns_provider_api import AutomatedDNSUpdater

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [OUTAGE-DETECTOR] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("outage_detector")

class DNSLogRecord:
    def __init__(self, event_type: str, message: str, primary_status: str, backup_status: str, active_target: str):
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.event_type = event_type
        self.message = message
        self.primary_status = primary_status
        self.backup_status = backup_status
        self.active_target = active_target

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "message": self.message,
            "primary_status": self.primary_status,
            "backup_status": self.backup_status,
            "active_target": self.active_target
        }

class DNSFailoverEngine:
    def __init__(
        self,
        domain_name: str = "dist.pharmaedgeflow.internal",
        primary_endpoint: str = "http://127.0.0.1:8000/mock/primary/health",
        backup_endpoint: str = "http://127.0.0.1:8000/mock/backup/health",
        check_interval: float = 5.0,
        consecutive_failures_threshold: int = 3,
        consecutive_successes_threshold: int = 2,
        webhook_alert_url: str = None
    ):
        self.domain_name = domain_name
        self.primary_endpoint = primary_endpoint
        self.backup_endpoint = backup_endpoint
        self.check_interval = check_interval
        self.consecutive_failures_threshold = consecutive_failures_threshold
        self.consecutive_successes_threshold = consecutive_successes_threshold

        self.current_active_target = "PRIMARY"
        self.primary_failures = 0
        self.primary_successes = 0
        self.backup_failures = 0
        
        self.primary_last_status = "UNKNOWN"
        self.backup_last_status = "UNKNOWN"
        self.primary_latency_ms = 0.0
        self.backup_latency_ms = 0.0

        self.failover_count = 0
        self.logs: list[DNSLogRecord] = []
        self.alert_dispatcher = AlertDispatcher(webhook_url=webhook_alert_url)
        self.dns_updater = AutomatedDNSUpdater()
        self._is_running = False

        self._record_log(
            "INITIALIZATION",
            f"DNS Outage Detector initialized for '{self.domain_name}'. Active link: PRIMARY.",
            self.primary_last_status,
            self.backup_last_status,
            self.current_active_target
        )

    def _record_log(self, event_type: str, message: str, primary_status: str, backup_status: str, active_target: str):
        record = DNSLogRecord(event_type, message, primary_status, backup_status, active_target)
        self.logs.append(record)
        logger.info(f"[{event_type}] {message} | Active: {active_target} | Primary: {primary_status} | Backup: {backup_status}")

    async def probe_endpoint_with_latency(self, url: str, timeout: float = 3.0) -> Tuple[bool, float]:
        """Probes link health and returns (is_healthy, latency_ms)."""
        def _probe():
            start_time = time.perf_counter()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "PharmaEdgeFlow-OutageDetector/1.0"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    latency = (time.perf_counter() - start_time) * 1000.0
                    return (resp.status == 200, round(latency, 2))
            except Exception:
                latency = (time.perf_counter() - start_time) * 1000.0
                return (False, round(latency, 2))

        return await asyncio.to_thread(_probe)

    async def update_dns_record(self, new_target: str, reason: str):
        """Updates active target, logs transition, and fires high-priority alert."""
        previous_target = self.current_active_target
        self.current_active_target = new_target
        
        if new_target == "BACKUP":
            self.failover_count += 1
            event_type = "FAILOVER_ACTIVATED"
            severity = "CRITICAL"
            alert_title = "🚨 OUTAGE DETECTED - DNS FAILOVER ACTIVATED"
            log_msg = f"DNS record updated: {previous_target} -> {new_target}. Reason: {reason}"
        else:
            event_type = "FAILBACK_RESTORED"
            severity = "INFO"
            alert_title = "✅ LINK RESTORED - DNS FAILBACK TO PRIMARY"
            log_msg = f"DNS record restored: {previous_target} -> {new_target}. Reason: {reason}"
        
        self._record_log(event_type, log_msg, self.primary_last_status, self.backup_last_status, self.current_active_target)
        
        # Task PRJ-B0FC-0035: Execute Automated Cloud Provider DNS API Update & Persistent Logging
        target_ip = "198.51.100.20" if new_target == "BACKUP" else "203.0.113.10"
        self.dns_updater.execute_automated_switch(
            domain_name=self.domain_name,
            target_name=new_target,
            target_ip=target_ip,
            reason=reason
        )

        # Trigger Alerting
        self.alert_dispatcher.dispatch_alert(
            severity=severity,
            title=alert_title,
            description=log_msg,
            metadata={
                "domain": self.domain_name,
                "previous_target": previous_target,
                "new_target": new_target,
                "primary_status": self.primary_last_status,
                "backup_status": self.backup_last_status
            }
        )

    async def evaluate_health_cycle(self):
        """Monitors link health, measures latencies, and evaluates failover/failback criteria."""
        is_primary_healthy, p_latency = await self.probe_endpoint_with_latency(self.primary_endpoint)
        is_backup_healthy, b_latency = await self.probe_endpoint_with_latency(self.backup_endpoint)

        self.primary_last_status = "HEALTHY" if is_primary_healthy else "DOWN"
        self.backup_last_status = "HEALTHY" if is_backup_healthy else "DOWN"
        self.primary_latency_ms = p_latency
        self.backup_latency_ms = b_latency

        if not is_primary_healthy:
            self.primary_failures += 1
            self.primary_successes = 0
        else:
            self.primary_successes += 1
            self.primary_failures = 0

        # FAILOVER CONDITION (<60 seconds)
        if self.current_active_target == "PRIMARY":
            if self.primary_failures >= self.consecutive_failures_threshold:
                reason = f"Primary regional link unreachable after {self.primary_failures} checks ({round(self.primary_failures * self.check_interval, 1)}s)"
                await self.update_dns_record("BACKUP", reason)

        # FAILBACK CONDITION
        elif self.current_active_target == "BACKUP":
            if self.primary_successes >= self.consecutive_successes_threshold:
                reason = f"Primary regional link restored healthy for {self.primary_successes} checks"
                await self.update_dns_record("PRIMARY", reason)

    def generate_prometheus_metrics(self) -> str:
        """Task PRJ-B0FC-0034: Generates Prometheus exporter metrics format."""
        primary_up = 1 if self.primary_last_status == "HEALTHY" else 0
        backup_up = 1 if self.backup_last_status == "HEALTHY" else 0
        target_code = 1 if self.current_active_target == "PRIMARY" else 2

        lines = [
            "# HELP pharma_link_up Status of regional network link (1=UP, 0=DOWN)",
            "# TYPE pharma_link_up gauge",
            f'pharma_link_up{{link="primary"}} {primary_up}',
            f'pharma_link_up{{link="backup"}} {backup_up}',
            "",
            "# HELP pharma_dns_active_target Current DNS active route (1=PRIMARY, 2=BACKUP)",
            "# TYPE pharma_dns_active_target gauge",
            f'pharma_dns_active_target{{domain="{self.domain_name}"}} {target_code}',
            "",
            "# HELP pharma_link_latency_ms Latency in milliseconds to link health endpoints",
            "# TYPE pharma_link_latency_ms gauge",
            f'pharma_link_latency_ms{{link="primary"}} {self.primary_latency_ms}',
            f'pharma_link_latency_ms{{link="backup"}} {self.backup_latency_ms}',
            "",
            "# HELP pharma_dns_failover_total Total count of DNS failover activations",
            "# TYPE pharma_dns_failover_total counter",
            f'pharma_dns_failover_total {self.failover_count}'
        ]
        return "\n".join(lines) + "\n"

    def get_status(self) -> Dict[str, Any]:
        return {
            "domain_name": self.domain_name,
            "active_target": self.current_active_target,
            "primary": {
                "endpoint": self.primary_endpoint,
                "status": self.primary_last_status,
                "latency_ms": self.primary_latency_ms,
                "consecutive_failures": self.primary_failures,
                "consecutive_successes": self.primary_successes
            },
            "backup": {
                "endpoint": self.backup_endpoint,
                "status": self.backup_last_status,
                "latency_ms": self.backup_latency_ms
            },
            "failover_count": self.failover_count,
            "recent_alerts": self.alert_dispatcher.get_recent_alerts(5),
            "recent_logs": [log.to_dict() for log in self.logs[-15:]]
        }
