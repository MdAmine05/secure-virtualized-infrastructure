from flask import Flask, jsonify, request, render_template
import psycopg2
import os
import random
import urllib.request
import json

app = Flask(__name__)

# ── Vault Integration ─────────────────────────────────────────────
def get_vault_secret(vault_url, token, path):
    req = urllib.request.Request(
        f"{vault_url}/v1/{path}",
        headers={"X-Vault-Token": token}
    )
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())
        return data["data"]["data"]

def load_db_config():
    vault_url = os.getenv("VAULT_ADDR", "http://192.168.30.10:8200")
    vault_token = os.getenv("VAULT_TOKEN", "myroot")
    try:
        secret = get_vault_secret(vault_url, vault_token,
            "secret/data/database/postgres")
        print("[Vault] Successfully loaded DB credentials")
        return {
            "host": secret["host"],
            "database": secret["database"],
            "user": secret["username"],
            "password": secret["password"]
        }
    except Exception as e:
        print(f"[Vault] Failed to load credentials: {e}")
        print("[Vault] Falling back to environment variables")
        return {
            "host": os.getenv("DB_HOST", "192.168.20.10"),
            "database": os.getenv("DB_NAME", "appdb"),
            "user": os.getenv("DB_USER", "appuser"),
            "password": os.getenv("DB_PASS", "CHANGE_ME")
        }

DB_CONFIG = load_db_config()

def get_db():
    return psycopg2.connect(**DB_CONFIG)

def get_stats():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT event_type, COUNT(*), MAX(severity)
        FROM events GROUP BY event_type ORDER BY COUNT(*) DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [{"event_type": r[0], "count": r[1], "severity": r[2]} for r in rows]

def get_counts():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            COUNT(*) FILTER (WHERE severity='HIGH'
                AND created_at > NOW() - INTERVAL '1 hour'),
            COUNT(*) FILTER (WHERE severity='MEDIUM'
                AND created_at > NOW() - INTERVAL '1 hour'),
            COUNT(*) FILTER (WHERE severity='LOW'
                AND created_at > NOW() - INTERVAL '1 hour'),
            COUNT(*)
        FROM events
    """)
    r = cur.fetchone()
    conn.close()
    return r[0], r[1], r[2], r[3]

# ── Routes ────────────────────────────────────────────────────────
@app.route("/")
def index():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, event_type, source_ip, target_ip,
               message, severity, created_at
        FROM events ORDER BY created_at DESC LIMIT 50
    """)
    all_events = [{"id": r[0], "event_type": r[1], "source_ip": r[2],
                   "target_ip": r[3], "message": r[4],
                   "severity": r[5], "created_at": r[6]}
                  for r in cur.fetchall()]

    cur.execute("""
        SELECT id, event_type, source_ip, target_ip,
               message, severity, created_at
        FROM events WHERE severity='HIGH'
        ORDER BY created_at DESC LIMIT 10
    """)
    recent_critical = [{"id": r[0], "event_type": r[1], "source_ip": r[2],
                        "target_ip": r[3], "message": r[4],
                        "severity": r[5], "created_at": r[6]}
                       for r in cur.fetchall()]

    cur.execute("""
        SELECT event_type, count, risk_level, last_seen, analyzed_at
        FROM analysis_results ORDER BY count DESC
    """)
    results = [{"event_type": r[0], "count": r[1], "risk_level": r[2],
                "last_seen": r[3], "analyzed_at": r[4]}
               for r in cur.fetchall()]

    cur.execute("""
        SELECT
            COUNT(*) FILTER (WHERE risk_level='HIGH'),
            COUNT(*) FILTER (WHERE risk_level='MEDIUM'),
            SUM(count), MAX(analyzed_at)
        FROM analysis_results
    """)
    sr = cur.fetchone()
    cur.execute("SELECT COUNT(*) FROM analysis_results")
    analysis_count = cur.fetchone()[0]
    conn.close()

    high_count, med_count, low_count, total_events = get_counts()

    return render_template("index.html",
        all_events=all_events,
        recent_critical=recent_critical,
        results=results,
        stats=get_stats(),
        high_count=high_count,
        med_count=med_count,
        low_count=low_count,
        total_events=total_events,
        spark_high=sr[0] or 0,
        spark_med=sr[1] or 0,
        spark_total=sr[2] or 0,
        last_analysis=sr[3],
        analysis_count=analysis_count
    )

@app.route("/add_event", methods=["POST"])
def add_event():
    data = request.json
    event_type = data.get("event_type", "API_CALL")
    message = data.get("message", "Manual event")
    source_ip = data.get("source_ip") or \
        f"10.0.{random.randint(0,5)}.{random.randint(1,254)}"
    target_ip = data.get("target_ip") or None
    severity = "HIGH" if event_type in [
        "LOGIN_FAILED", "INTRUSION_ATTEMPT",
        "BRUTE_FORCE_DETECTED", "PORT_SCAN"] else \
               "MEDIUM" if event_type in [
        "ERROR", "HTTP_ANOMALY", "ALERT"] else "LOW"
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO events
        (event_type, source_ip, target_ip, message, severity)
        VALUES (%s,%s,%s,%s,%s)
    """, (event_type, source_ip, target_ip, message, severity))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/alert", methods=["POST"])
def receive_alert():
    try:
        data = request.json
        title = data.get("title", "Unknown Alert")
        message = str(data.get("message", ""))
        event_type = "ALERT"
        severity = "MEDIUM"
        source_ip = "192.168.30.10"
        target_ip = None
        t = title.lower()
        if any(x in t for x in ["brute", "failed password"]):
            event_type = "BRUTE_FORCE_DETECTED"
            severity = "HIGH"
            target_ip = "192.168.20.10"
        elif any(x in t for x in ["invalid user", "intrusion"]):
            event_type = "INTRUSION_ATTEMPT"
            severity = "HIGH"
            target_ip = "192.168.20.10"
        elif any(x in t for x in ["probe", "admin", "env"]):
            event_type = "INTRUSION_ATTEMPT"
            severity = "HIGH"
            target_ip = "192.168.10.10"
        elif any(x in t for x in ["http rate", "flood"]):
            event_type = "HTTP_ANOMALY"
            severity = "MEDIUM"
            target_ip = "192.168.10.10"
        elif any(x in t for x in ["nmap", "port scan", "iptables"]):
            event_type = "PORT_SCAN"
            severity = "HIGH"
            target_ip = "192.168.20.10"
        elif any(x in t for x in ["accepted", "success"]):
            event_type = "LOGIN_SUCCESS"
            severity = "LOW"
            target_ip = "192.168.20.10"
        clean_msg = f"[GRAFANA] {title}"
        if "Value:" in message:
            val = message.split("Value:")[1].split("\n")[0].strip()
            clean_msg += f" | {val}"
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO events
            (event_type, source_ip, target_ip, message, severity)
            VALUES (%s,%s,%s,%s,%s)
        """, (event_type, source_ip, target_ip, clean_msg, severity))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "event_type": event_type})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/simulate/<sim_type>", methods=["POST"])
def simulate(sim_type):
    events = []
    attacker = f"10.{random.randint(0,255)}." \
               f"{random.randint(0,255)}.{random.randint(1,254)}"
    if sim_type in ["brute", "all"]:
        for i in range(8):
            events.append(("LOGIN_FAILED",
                f"10.0.{random.randint(0,5)}.{random.randint(1,254)}",
                "192.168.20.10",
                f"SSH brute force attempt #{i+1}", "HIGH"))
        events.append(("BRUTE_FORCE_DETECTED", attacker,
            "192.168.20.10",
            "Brute force threshold exceeded — 8 attempts", "HIGH"))
    if sim_type in ["probe", "all"]:
        for path in ["/admin", "/.env", "/config", "/backup", "/passwd"]:
            events.append(("INTRUSION_ATTEMPT", attacker,
                "192.168.10.10",
                f"HTTP probe: GET {path} 404", "HIGH"))
    if sim_type in ["portscan", "all"]:
        events.append(("PORT_SCAN", attacker, "192.168.20.10",
            "Nmap SYN scan: ports 1-1000", "HIGH"))
        events.append(("PORT_SCAN", attacker, "192.168.10.10",
            "Nmap -sV service scan", "HIGH"))
    if sim_type in ["flood", "all"]:
        events.append(("HTTP_ANOMALY", attacker, "192.168.10.10",
            "HTTP flood: 50+ req/min", "MEDIUM"))
    if sim_type == "normal":
        events = [
            ("API_CALL", "192.168.10.10", "192.168.20.10",
             "Normal API request", "LOW"),
            ("LOGIN_SUCCESS", "192.168.1.5", "192.168.20.10",
             "Successful SSH login", "LOW"),
        ]
    conn = get_db()
    cur = conn.cursor()
    for e in events:
        cur.execute("""
            INSERT INTO events
            (event_type, source_ip, target_ip, message, severity)
            VALUES (%s,%s,%s,%s,%s)
        """, e)
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "count": len(events),
                    "message": f"{sim_type} complete"})

@app.route("/run_spark", methods=["POST"])
def run_spark():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT event_type, COUNT(*), MAX(created_at),
                CASE
                    WHEN event_type IN ('LOGIN_FAILED', 'INTRUSION_ATTEMPT',
                        'BRUTE_FORCE_DETECTED', 'PORT_SCAN') THEN 'HIGH'
                    WHEN event_type IN ('HTTP_ANOMALY', 'ERROR', 'ALERT')
                        THEN 'MEDIUM'
                    ELSE 'LOW'
                END
            FROM events GROUP BY event_type
        """)
        rows = cur.fetchall()
        cur.execute("DELETE FROM analysis_results")
        for r in rows:
            cur.execute("""
                INSERT INTO analysis_results
                (event_type, count, last_seen, risk_level)
                VALUES (%s,%s,%s,%s)
            """, (r[0], r[1], r[2], r[3]))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "analyzed": len(rows)})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/db")
def db_test():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT version();")
    v = cur.fetchone()
    conn.close()
    return jsonify({"status": "ok", "postgres": v[0]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
