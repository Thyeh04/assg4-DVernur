# Assignment #4 — Prometheus & Grafana Monitoring

## Student
**Name:** Ернур  
**Repository:** [https://github.com/Thyeh04/assg4-DVernur](https://github.com/Thyeh04/assg4-DVernur)

---

## Important Information
- **Deadline:** Week 9 (submission allowed within 2 weeks after topic explanation)  
- **Online defense:** Only allowed after approval in Teams. Without approval, online defense not permitted.  
- **Submission:** All assignments must be uploaded to Moodle. GitHub link must be provided in Moodle or via Teams.  
- **Defense:** Scripts must be run live. All scripts are pre-written and saved.  
- **Late penalties:** 1–2 days late — 5%, 3–7 days late — 15%, up to 2 weeks — 30%, more than 2 weeks — 50%.

---

## Goal
The goal of this assignment is to practice **system monitoring and metrics collection** using Prometheus and Grafana. Unlike previous assignments where data was analyzed in databases, here the focus is on real-time system metrics collection and visualization.

---

## Dashboards Created

### 1. Database Exporter (PostgreSQL/MySQL)
- **Purpose:** Monitor SQL server performance and internal statistics  
- **Metrics implemented (≥10 PromQL queries):**
  - Number of active connections  
  - Database size (bytes/GB)  
  - Uptime  
  - Read/write operations rate  
  - Query processing speed (QPS)  
  - Number of users and privileges  
  - Total number of tables and rows  
- **Visualizations:** ≥10 panels, multiple types  
- **Alerts:** At least one alert rule configured  

### 2. Node Exporter (System Metrics)
- **Purpose:** Monitor system metrics on host machine in real-time  
- **Metrics implemented (≥10 PromQL queries):**
  - CPU usage per core  
  - Load average (1, 5, 15 min)  
  - Total, available, used memory (GB)  
  - RAM usage (%)  
  - Free disk space (GB)  
  - Disk I/O (read/write bytes/sec)  
  - Network traffic (incoming/outgoing Mbit/sec)  
  - CPU temperature  
  - Optional: battery, uptime, active processes  
- **Global filters:** `$instance` and `$cpu` for dashboards  
- **Visualizations:** ≥10 panels, ≥4 different types  
- **Alerts:** At least one alert configured  

### 3. Custom Exporter (External APIs)
- **Purpose:** Collect metrics from an external API using Python exporter  
- **Custom Exporter:** `custom_exporter.py`  
  - Publishes metrics every 20 seconds  
  - Implements ≥10 custom metrics (temperature, currency rate, API-specific data)  
- **Metrics implemented (≥10 PromQL queries):** includes mathematical functions, filters, grouping  
- **Visualizations:** ≥10 panels in Grafana  
- **Alerts:** At least one alert configured  

---

## Project Files

- `docker-compose.yml` — container setup for Prometheus, Grafana, exporters  
- `prometheus.yml` — Prometheus configuration  
- `custom_exporter.py` — Python script for custom metrics  
- Grafana JSON dashboards: exported for each dashboard  
- `README.md` — this file  

---

## Checklist / General Conditions

| # | Requirement | Done |
|---|-------------|------|
| 1 | Prometheus & Grafana running and connected | +/- |
| 2 | Exporters running & available on localhost | +/- |
| 3 | ≥10 PromQL queries per dashboard | +/- |
| 4 | ≥60% queries use functions or time filters | +/- |
| 5 | Queries verified in Prometheus | +/- |
| 6 | Metrics collected for 1–5 hours | +/- |
| 7 | ≥10 visualizations per dashboard, ≥4 types | +/- |
| 8 | Global filters configured and working | +/- |
| 9 | At least one alert per dashboard | +/- |
| 10 | Real-time data displays correctly | +/- |
| 11 | JSON dashboards exported & uploaded; repo includes all files | +/- |
| 12 | Live defense demonstrated container status, PromQL results, Grafana visualizations | +/- |

---

## Notes
- Ensure all scripts are pre-written and tested before defense  
- Screenshots not uploaded to GitHub  
- Defense conducted live with running dashboards  
- Follow late submission penalties strictly
