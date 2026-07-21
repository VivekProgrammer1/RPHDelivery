# PharmaEdgeFlow: Regional Pharmacy DNS Setup & Administration Guide

## Overview
This document outlines the DNS zone layout, record configurations, failover routing policies, and manual record update procedures for the PharmaEdgeFlow Regional Pharmacy Distribution Platform (**Task PRJ-B0FC-0033**).

---

## 1. Domain & DNS Zone Architecture

- **Root Domain**: `pharmaedgeflow.com` (Public) / `pharmaedgeflow.internal` (Hybrid VPN / Edge)
- **Primary Endpoint**: `dist-primary.pharmaedgeflow.com` (`203.0.113.10`)
  - *Location*: Tier-2 Central Warehouse Hub
  - *Connection*: High-speed primary fiber link
- **Backup Endpoint**: `dist-backup.pharmaedgeflow.com` (`198.51.100.20`)
  - *Location*: Disaster Recovery / Regional Edge Data Center
  - *Connection*: Backup Satellite / Cellular LTE link
- **Failover FQDN**: `dist.pharmaedgeflow.com` (Configured with Route53 / BIND dynamic failover)

---

## 2. DNS Record Schema & Routing Policy

| Record Name | Type | TTL | Target IP | Policy | Health Check |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dist.pharmaedgeflow.com` | `A` | `10s` | `203.0.113.10` | `PRIMARY` | `Primary-Pharmacy-Warehouse-HealthCheck` |
| `dist.pharmaedgeflow.com` | `A` | `10s` | `198.51.100.20` | `SECONDARY` | `Backup-Pharmacy-Warehouse-HealthCheck` |

> **Note on Low TTL**: Set to `10s` to prevent local browser or regional ISP resolver caching delays during link drop events, ensuring rapid client shift to backup within < 60 seconds.

---

## 3. IaC Provisioning with Terraform

The DNS records and health checks are provisioned using Terraform:

```bash
cd terraform/modules/dns_failover
terraform init
terraform plan
terraform apply
```

---

## 4. Manual Record Update Procedure & Verification

In addition to automated health-check failover, administrators can manually update or override DNS targets using the provided CLI tool:

### 4.1 Check Current DNS Target & Status
```bash
python dns_failover/manual_update_cli.py status
```

### 4.2 Manually Force DNS Update to Backup Link
```bash
python dns_failover/manual_update_cli.py update --target BACKUP --reason "Scheduled primary link maintenance"
```

### 4.3 Manually Restore DNS Update to Primary Link
```bash
python dns_failover/manual_update_cli.py update --target PRIMARY --reason "Primary link maintenance complete"
```

---

## 5. Audit Logging & Verification

All manual and automatic record changes are recorded in JSON format and written to stdout as well as the audit log API (`/api/dns/logs`).
