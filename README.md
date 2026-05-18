# 🔐 Secure Virtualized Infrastructure for Big Data

A complete virtualized infrastructure combining network security, Big Data processing, and real-time monitoring — deployed on a single laptop using VirtualBox.

![Architecture](docs/screenshots/01_architecture_globale.png)

## 🏗️ Architecture

| VM | Role | IP | VLAN | Services |
|----|------|----|------|----------|
| VM1 | App Server | 192.168.10.10 | 10 | Nginx, Flask, Spark Master+Worker |
| VM2 | Database | 192.168.20.10 | 20 | PostgreSQL 15 |
| VM3 | Management | 192.168.30.10 | 30 | Vault, Grafana, Loki, NFS |
| pfSense | Firewall | 192.168.100.1 | — | Routing, NAT, Firewall Rules |

**Host:** Lenovo ThinkPad E15 Gen 2 (i5-1135G7, 16GB RAM, Ubuntu 24.04 LTS)
**Hypervisor:** VirtualBox 7.0.16

## 🐳 Container Stack

**VM1 — Application Layer:**
- `nginx:alpine` — Reverse proxy (port 80)
- `flask` — Security Log Analysis Dashboard (port 5000)
- `apache/spark:3.5.0` — Master (port 8080) + Worker
- `promtail` — Log shipper → Loki

**VM2 — Data Layer:**
- `postgres:15` — Event storage (port 5432)
- `promtail` — Log shipper → Loki

**VM3 — Security Layer:**
- `hashicorp/vault:1.15` — Secrets management (port 8200)
- `grafana/grafana:10.2.0` — Monitoring dashboards (port 3000)
- `grafana/loki:2.9.0` — Log aggregation (port 3100)

## 🔐 Security Features

- **Network Segmentation:** 3 VLANs with pfSense firewall rules per segment
- **Secrets Management:** HashiCorp Vault — zero credentials in config files. Flask fetches DB password from Vault at runtime
- **SIEM Pipeline:** Promtail → Loki → Grafana → Webhook → Flask → PostgreSQL
- **Attack Detection:** SSH brute force, port scans (nmap), HTTP vulnerability probes, HTTP floods
- **Defense in Depth:** pfSense rules + iptables OS-level filtering + Vault access policies
- **Port Scan Detection:** iptables logging on VM2 detects nmap scans via kern.log

## 📊 Security Dashboard

The Security Log Analysis Dashboard provides:
- **Overview tab:** Real-time event counters, event type breakdown, Spark cluster status
- **Live Events tab:** All security events with source/target IP, severity badges
- **Spark Analysis tab:** Risk analysis results with threat assessments per event type
- **Simulation tab:** Attack simulation controls + infrastructure map

![Dashboard](docs/screenshots/10_dashboard_live.png)

## 📈 Grafana Monitoring

4 panels detecting attacks in real time:
- **SSH Event Stream** — live SSH authentication logs
- **HTTP Request Rate** — requests per minute timeline
- **Failed SSH Counter** — brute force indicator
- **HTTP Probe Detection** — vulnerability scan detection

Alert rules automatically fire webhooks to Flask when thresholds are exceeded.

## 🔑 Vault Integration

Flask retrieves PostgreSQL credentials from Vault at startup — no passwords in configuration files:

```python
def load_db_config():
    secret = get_vault_secret(vault_url, vault_token,
        "secret/data/database/postgres")
    return {
        "host": secret["host"],
        "password": secret["password"]  # from Vault, not config
    }
```

Vault policies enforce least-privilege: `flask-read-only` policy allows reading database credentials only.

## 🚀 Quick Start

### 1. Boot VMs
```bash
./startup.sh
# Or manually:
vboxmanage startvm "VM-pfSense" --type headless && sleep 30
vboxmanage startvm "VM3-Management" --type headless && sleep 20
vboxmanage startvm "VM2-Database" --type headless && sleep 20
vboxmanage startvm "VM1-AppServer"
```

### 2. Access Services
| Service | URL | Credentials |
|---------|-----|-------------|
| Dashboard | http://localhost:8888 | — |
| Grafana | http://localhost:3000 | admin / admin123 |
| Vault | http://localhost:8200 | Token: myroot |
| Spark UI | http://localhost:8080 | — |
| pfSense | http://192.168.100.1 | admin / pfsense |

### 3. Initialize Vault (auto-runs on boot)
```bash
ssh management@192.168.30.10
~/vault-init.sh
```

## 🧪 Attack Simulation

```bash
# SSH brute force (from VM3)
for i in $(seq 1 5); do
    ssh -o StrictHostKeyChecking=no -o ConnectTimeout=2 \
    hacker$i@192.168.20.10 2>/dev/null || true
done

# HTTP vulnerability probe (from VM3)
for path in /admin /wp-admin /.env /passwd; do
    curl -s http://192.168.10.10$path
done

# Port scan (from host)
sudo nmap -sS -p 1-1000 192.168.20.10

# Full automated simulation
ssh management@192.168.30.10
~/scripts/simulate_attacks.sh
```

## 🛠️ Tech Stack

| Tool | Version | Role |
|------|---------|------|
| VirtualBox | 7.0.16 | Type 2 Hypervisor |
| Ubuntu Server | 24.04 LTS | VM Operating System |
| pfSense | 2.7.2 | Virtual Firewall + Router |
| Docker | 29.4.1 | Containerization |
| Flask | latest | Web Framework (Python) |
| Nginx | alpine | Reverse Proxy |
| Apache Spark | 3.5.0 | Big Data Engine |
| PostgreSQL | 15 | Relational Database |
| HashiCorp Vault | 1.15 | Secrets Management |
| Grafana | 10.2.0 | Dashboards + Alerting |
| Loki | 2.9.0 | Log Aggregation |
| Promtail | 2.9.0 | Log Shipping |

## 📁 Repository Structure

```
├── vm1-appserver/
│   ├── docker-compose.yml          # Flask + Nginx + Spark
│   ├── flask_app/
│   │   ├── Dockerfile
│   │   ├── app.py                  # Main application + Vault integration
│   │   ├── templates/index.html    # Dashboard UI (4 tabs)
│   │   └── static/app.js           # Frontend JavaScript
│   ├── nginx/default.conf          # Reverse proxy config
│   ├── promtail-config.yml         # Log shipping to Loki
│   ├── promtail.service            # Systemd service
│   └── netplan.yml                 # Static IP configuration
├── vm2-database/
│   ├── docker-compose.yml          # PostgreSQL 15
│   ├── schema.sql                  # Database tables
│   ├── promtail-config.yml         # SSH + kernel log shipping
│   ├── promtail.service
│   ├── iptables-rules.sh           # OS-level firewall rules
│   └── netplan.yml
├── vm3-management/
│   ├── security/docker-compose.yml # Vault + Grafana + Loki
│   ├── scripts/
│   │   ├── vault-init.sh           # Auto-initialize Vault on boot
│   │   └── simulate_attacks.sh     # Attack simulation script
│   ├── nfs-exports                 # NFS shared storage config
│   └── netplan.yml
├── docs/
│   ├── screenshots/                # All project screenshots
│   └── architecture_finale.drawio  # Architecture diagram (draw.io)
├── startup.sh                      # Boot all VMs in correct order
├── shutdown.sh                     # Graceful shutdown
└── README.md
```

## ⚠️ Known Limitations

- **pfSense routing:** VirtualBox host-only networks allow VM-to-VM traffic to bypass pfSense. In production with managed switches and 802.1Q VLANs, all traffic routes through the firewall.
- **Spark:** Due to 16GB RAM shared across 4 VMs, analysis runs via optimized SQL. PySpark code is production-ready for dedicated clusters.
- **Vault dev mode:** Tokens reset on container restart. Auto-init script compensates. Production deployment would use persistent storage + auto-unseal.

## 📝 License

MIT
