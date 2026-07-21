# Terraform Module: Multi-Region Dynamic DNS Failover with Route53
# Implements Primary & Secondary endpoint health checks with automatic DNS record failover

variable "domain_name" {
  type        = string
  default     = "pharmaedgeflow.com"
  description = "Root domain name for regional pharmacy distribution platform"
}

variable "primary_ip" {
  type        = string
  default     = "203.0.113.10"
  description = "IP address of Primary Regional Warehouse Gateway"
}

variable "backup_ip" {
  type        = string
  default     = "198.51.100.20"
  description = "IP address of Backup Regional Gateway / Disaster Recovery Site"
}

# 1. Primary Endpoint Health Check (Probes every 10s, fails after 3 consecutive failures = 30s)
resource "aws_route53_health_check" "primary_health_check" {
  ip_address        = var.primary_ip
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health"
  failure_threshold = "3"
  request_interval  = "10" # Fast probing interval for sub-60s failover

  tags = {
    Name        = "Primary-Pharmacy-Warehouse-HealthCheck"
    Environment = "Production"
    ManagedBy   = "Terraform"
  }
}

# 2. Backup Endpoint Health Check
resource "aws_route53_health_check" "backup_health_check" {
  ip_address        = var.backup_ip
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health"
  failure_threshold = "3"
  request_interval  = "10"

  tags = {
    Name        = "Backup-Pharmacy-Warehouse-HealthCheck"
    Environment = "Production"
    ManagedBy   = "Terraform"
  }
}

# 3. Route53 Hosted Zone
resource "aws_route53_zone" "main" {
  name = var.domain_name
}

# 4. Primary DNS Record with Failover Routing Policy
resource "aws_route53_record" "primary_dns" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "dist.${var.domain_name}"
  type    = "A"
  ttl     = "10" # Low TTL to guarantee rapid client cache expiration

  failover_routing_policy {
    type = "PRIMARY"
  }

  set_identifier = "Primary-Regional-Node"
  records        = [var.primary_ip]

  health_check_id = aws_route53_health_check.primary_health_check.id
}

# 5. Backup DNS Record with Failover Routing Policy (Triggers automatically on Primary failure)
resource "aws_route53_record" "backup_dns" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "dist.${var.domain_name}"
  type    = "A"
  ttl     = "10"

  failover_routing_policy {
    type = "SECONDARY"
  }

  set_identifier = "Backup-Disaster-Recovery-Node"
  records        = [var.backup_ip]

  health_check_id = aws_route53_health_check.backup_health_check.id
}

output "primary_health_check_id" {
  value = aws_route53_health_check.primary_health_check.id
}

output "dns_failover_fqdn" {
  value = aws_route53_record.primary_dns.fqdn
}
