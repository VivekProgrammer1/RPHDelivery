"""
PharmaEdgeFlow - Outage Alerting & Notification Dispatcher (Task: PRJ-B0FC-0034)
Dispatches structured P1 CRITICAL alerts on link drops and P3 INFO alerts on failback recovery.
Supports Webhook dispatch, Slack/WhatsApp formatting, and local alert logging.
"""

import json
import logging
from datetime import datetime, timezone
import urllib.request

logger = logging.getLogger("outage_alerting")

class AlertDispatcher:
    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url
        self.alert_history = []

    def dispatch_alert(self, severity: str, title: str, description: str, metadata: dict = None):
        """Constructs and dispatches structured alert notification."""
        alert_payload = {
            "id": f"ALT-{int(datetime.now(timezone.utc).timestamp())}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": severity.upper(), # "CRITICAL", "WARNING", "INFO"
            "title": title,
            "description": description,
            "metadata": metadata or {},
            "source": "PharmaEdgeFlow-OutageDetector"
        }

        self.alert_history.append(alert_payload)

        # Log alert to system console
        log_prefix = f"[{alert_payload['severity']}]"
        logger.warning(f"{log_prefix} {title.replace('🚨 ', '').replace('✅ ', '')}: {description}")

        # Send to webhook if configured
        if self.webhook_url:
            self._send_webhook(alert_payload)

        return alert_payload

    def _send_webhook(self, payload: dict):
        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                self.webhook_url,
                data=data,
                headers={"Content-Type": "application/json", "User-Agent": "PharmaEdgeFlow-AlertManager"}
            )
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                pass
        except Exception as e:
            logger.error(f"Failed to post alert webhook to {self.webhook_url}: {e}")

    def get_recent_alerts(self, limit: int = 10):
        return self.alert_history[-limit:]
