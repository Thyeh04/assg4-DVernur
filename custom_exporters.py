#!/usr/bin/env python3
# exporters.py
import os
import time
import threading
import logging
from typing import Any, Dict, List

import psycopg2
from psycopg2.extras import RealDictCursor
from prometheus_client import start_http_server, Gauge, Counter, Summary

import requests  # added for Exchange Rate API

# ---------- Logging ----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("custom_exporter")

# ---------- Environment / Defaults ----------
DB_USER = os.getenv("DB_USER", "ti_user")
DB_PASS = os.getenv("DB_PASS", "MyStrongPass123")
DB_NAME = os.getenv("DB_NAME", "ti_db")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
EXPORTER_PORT = int(os.getenv("EXPORTER_PORT", "8000"))
LOOP_INTERVAL = int(os.getenv("LOOP_INTERVAL", "20"))  # seconds
TOPN_TEAMS = int(os.getenv("TOPN_TEAMS", "50"))  # limit for team-labelled metrics
LABEL_MAX_LEN = int(os.getenv("LABEL_MAX_LEN", "64"))

CONN_INFO = {
    "host": DB_HOST,
    "dbname": DB_NAME,
    "user": DB_USER,
    "password": DB_PASS,
    "port": DB_PORT,
    "connect_timeout": 5,
}

# ---------- Prometheus metrics ----------
g_teams_count = Gauge("ti_teams_count_total", "Number of teams per country (limited)", ["country"])
g_group_a_points = Gauge("ti_group_a_points", "Points per team in Group A (limited)", ["team"])
g_group_b_points = Gauge("ti_group_b_points", "Points per team in Group B (limited)", ["team"])
g_total_points = Gauge("ti_total_points", "Total points (all groups) (limited)", ["team"])
g_top_team_prize_usd = Gauge("ti_top_team_prize_usd", "Prize USD for top teams (limited)", ["team"])
g_db_size_bytes = Gauge("ti_db_size_bytes", "Database size for current database in bytes")

c_query_errors = Counter("ti_exporter_query_errors_total", "Total number of DB query errors")
s_update_loop = Summary("ti_exporter_update_loop_seconds", "Time spent in exporter update loop")

g_custom_random = Gauge("ti_custom_random_value", "Synthetic random metric for demo/testing")

# ---------- Exchange rate metrics ----------
g_fx_usd_kzt = Gauge("fx_usd_kzt_rate", "USD/KZT exchange rate (Open ER API)")
g_fx_eur_kzt = Gauge("fx_eur_kzt_rate", "EUR/KZT exchange rate (derived via USD base)")
g_fx_rub_kzt = Gauge("fx_rub_kzt_rate", "RUB/KZT exchange rate (derived via USD base)")
g_fx_last_update_unix = Gauge("fx_last_update_unix", "Last successful FX update time (unix seconds)")
g_fx_status = Gauge("fx_status", "FX fetch status (1=ok,0=error)")

# ---------- Helpers ----------
def get_conn():
    return psycopg2.connect(cursor_factory=RealDictCursor, **CONN_INFO)

def safe_query(sql: str) -> List[Dict]:
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        log.exception("DB query failed for SQL: %s", sql.splitlines()[0] if sql else "<empty>")
        c_query_errors.inc()
        return []

def label_safe(value: Any, max_len: int = LABEL_MAX_LEN) -> str:
    if value is None:
        return "unknown"
    s = str(value).strip()
    if s == "":
        return "unknown"
    if len(s) > max_len:
        return s[:max_len]
    return s

# ---------- SQL (adapted to schema) ----------
SQL_TEAMS_PER_COUNTRY = """
SELECT country,
       COALESCE(players_list_count, num_from_country, total_players, 0) AS teams_count
FROM country_rep;
"""

SQL_GROUP_A = """
SELECT team, (COALESCE(wins,0) * 2 + COALESCE(draws,0))::INTEGER AS points
FROM group_a;
"""

SQL_GROUP_B = """
SELECT team, (COALESCE(wins,0) * 2 + COALESCE(draws,0))::INTEGER AS points
FROM group_b;
"""

SQL_TOTAL_POINTS = """
SELECT COALESCE(team, '') AS team, (COALESCE(wins,0)*2 + COALESCE(draws,0))::INTEGER AS points_num
FROM group_a
UNION ALL
SELECT COALESCE(team, '') AS team, (COALESCE(wins,0)*2 + COALESCE(draws,0))::INTEGER AS points_num
FROM group_b;
"""

SQL_TOP_TEAMS_PRIZE = f"""
SELECT t.team_name,
       COALESCE(a.points_num, b.points_num, 0) AS total_points,
       COALESCE(p.prize_amount, 0)::DOUBLE PRECISION AS prize_usd
FROM teams t
LEFT JOIN (
    SELECT team_id, (COALESCE(wins,0)*2 + COALESCE(draws,0)) AS points_num FROM group_a
) a ON t.team_id = a.team_id
LEFT JOIN (
    SELECT team_id, (COALESCE(wins,0)*2 + COALESCE(draws,0)) AS points_num FROM group_b
) b ON t.team_id = b.team_id
LEFT JOIN prize_pool p ON t.team_id = p.team_id
WHERE p.prize_amount IS NOT NULL
ORDER BY total_points DESC NULLS LAST, prize_usd DESC NULLS LAST
LIMIT {TOPN_TEAMS};
"""

SQL_DB_SIZE = "SELECT pg_database_size(current_database()) AS size_bytes;"

# ---------- FX fetch ----------
def fetch_exchange_rates():
    """
    Fetch USD-based rates from open.er-api.com and export KZT, EUR->KZT, RUB->KZT.
    """
    try:
        resp = requests.get("https://open.er-api.com/v6/latest/USD", timeout=8)
        resp.raise_for_status()
        data = resp.json()
        rates = data.get("rates", {})
        usd_kzt = float(rates.get("KZT", 0.0))
        eur = float(rates.get("EUR", 0.0) or 0.0)
        rub = float(rates.get("RUB", 0.0) or 0.0)

        # Derive cross rates to KZT
        eur_kzt = usd_kzt / eur if eur > 0 else 0.0
        rub_kzt = usd_kzt / rub if rub > 0 else 0.0

        g_fx_usd_kzt.set(usd_kzt)
        g_fx_eur_kzt.set(eur_kzt)
        g_fx_rub_kzt.set(rub_kzt)

        g_fx_status.set(1)
        g_fx_last_update_unix.set(time.time())
    except Exception as e:
        log.error("FX fetch failed: %s", e)
        g_fx_status.set(0)

# ---------- Update logic ----------
@s_update_loop.time()
def update_metrics():
    # Teams per country
    country_rows = safe_query(SQL_TEAMS_PER_COUNTRY)
    if country_rows:
        log.info("Exporting %d countries", len(country_rows))
    for r in country_rows:
        country = label_safe(r.get("country"))
        try:
            count = int(r.get("teams_count") or 0)
        except Exception:
            count = 0
        g_teams_count.labels(country=country).set(count)

    # Group A
    a_rows = safe_query(SQL_GROUP_A)
    for r in a_rows:
        team_raw = r.get("team")
        team = label_safe(team_raw)
        if team == "unknown":
            continue   # не экспортируем неизвестные команды
        try:
            pts = float(r.get("points") or 0.0)
        except Exception:
            pts = 0.0
        g_group_a_points.labels(team=team).set(pts)

    # Group B
    b_rows = safe_query(SQL_GROUP_B)
    for r in b_rows:
        team_raw = r.get("team")
        team = label_safe(team_raw)
        if team == "unknown":
            continue
        try:
            pts = float(r.get("points") or 0.0)
        except Exception:
            pts = 0.0
        g_group_b_points.labels(team=team).set(pts)

    # Total points: aggregate and skip unknown / empty team names to avoid giant unknown
    total_rows = safe_query(SQL_TOTAL_POINTS)
    agg: Dict[str, float] = {}
    for r in total_rows:
        raw_team = r.get("team", "")
        team = label_safe(raw_team)
        if team == "unknown":
            continue
        try:
            v = float(r.get("points_num") or 0.0)
        except Exception:
            v = 0.0
        agg[team] = agg.get(team, 0.0) + v
    sorted_teams = sorted(agg.items(), key=lambda x: x[1], reverse=True)[:TOPN_TEAMS]
    log.info("Exporting %d teams for total_points (topN=%d)", len(sorted_teams), TOPN_TEAMS)
    for team, val in sorted_teams:
        g_total_points.labels(team=team).set(val)

    # Top teams prizes (SQL limits TOPN_TEAMS)
    prize_rows = safe_query(SQL_TOP_TEAMS_PRIZE)
    for r in prize_rows:
        team = label_safe(r.get("team_name"))
        try:
            prize = float(r.get("prize_usd") or 0.0)
        except Exception:
            prize = 0.0
        g_top_team_prize_usd.labels(team=team).set(prize)

    # DB size
    size_rows = safe_query(SQL_DB_SIZE)
    if size_rows:
        try:
            size = float(size_rows[0].get("size_bytes") or 0.0)
            g_db_size_bytes.set(size)
        except Exception:
            pass

    # Synthetic metric
    import random
    g_custom_random.set(random.random() * 100.0)

    # Exchange rates
    fetch_exchange_rates()

def loop():
    log.info("Exporter loop started, interval=%s seconds", LOOP_INTERVAL)
    while True:
        try:
            update_metrics()
        except Exception:
            log.exception("Unhandled error in update_metrics")
            c_query_errors.inc()
        time.sleep(LOOP_INTERVAL)

# ---------- Entrypoint ----------
def main():
    log.info("Starting custom exporter on port %s", EXPORTER_PORT)
    start_http_server(EXPORTER_PORT)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        log.info("Exporter interrupted, exiting.")

if __name__ == "__main__":
    main()
