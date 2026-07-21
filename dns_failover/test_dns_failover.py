"""
Automated Integration Test Suite for Task PRJ-B0FC-0035 & Full Story 1 Verification.
Validates:
1. Automated DNS record updates triggered by failover and failback.
2. Cloud Provider API interaction (AWS Route53 / Cloudflare payload format).
3. Persistent change logging to `logs/dns_changes.log`.
"""

import os
import asyncio
from health_checker import DNSFailoverEngine
from dns_provider_api import AutomatedDNSUpdater, CHANGELOG_PATH

async def test_automated_dns_record_updates():
    # Remove previous log file if exists to test clean write
    if os.path.exists(CHANGELOG_PATH):
        try:
            os.remove(CHANGELOG_PATH)
        except Exception:
            pass

    primary_online = True
    backup_online = True

    async def mock_probe(url: str, timeout: float = 3.0):
        if "primary" in url:
            return (primary_online, 12.0 if primary_online else 0.0)
        if "backup" in url:
            return (backup_online, 85.0 if backup_online else 0.0)
        return (False, 0.0)

    engine = DNSFailoverEngine(
        domain_name="pharmacy-dist.internal",
        primary_endpoint="http://mock-primary/health",
        backup_endpoint="http://mock-backup/health",
        check_interval=1.0,
        consecutive_failures_threshold=3,
        consecutive_successes_threshold=2
    )
    engine.probe_endpoint_with_latency = mock_probe

    # Initial check
    await engine.evaluate_health_cycle()
    assert engine.current_active_target == "PRIMARY"

    # Trigger Primary Link Drop -> Failover
    primary_online = False
    await engine.evaluate_health_cycle()
    await engine.evaluate_health_cycle()
    await engine.evaluate_health_cycle() # Failover triggered

    assert engine.current_active_target == "BACKUP"

    # Restore Primary Link -> Failback
    primary_online = True
    await engine.evaluate_health_cycle()
    await engine.evaluate_health_cycle() # Failback triggered

    assert engine.current_active_target == "PRIMARY"

    # Verify Persistent File Logs
    logs = AutomatedDNSUpdater.get_persistent_change_logs(10)
    assert len(logs) >= 2, f"Expected at least 2 persistent change logs, found {len(logs)}"

    failover_log = logs[0]
    assert failover_log["target_link"] == "BACKUP"
    assert failover_log["target_ip"] == "198.51.100.20"
    assert failover_log["provider"] == "AWS Route53"

    failback_log = logs[1]
    assert failback_log["target_link"] == "PRIMARY"
    assert failback_log["target_ip"] == "203.0.113.10"

    print("\n[SUCCESS] Task PRJ-B0FC-0035 Test Passed!")
    print(f"  - Persistent log file created: {CHANGELOG_PATH}")
    print(f"  - Automated Provider API failover: {failover_log['change_id']}")
    print(f"  - Automated Provider API failback: {failback_log['change_id']}")

if __name__ == "__main__":
    asyncio.run(test_automated_dns_record_updates())
