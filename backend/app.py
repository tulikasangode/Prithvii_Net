"""
PrithviNet — Flask Backend
Run: python app.py
Serves on http://localhost:5000
"""

from flask import Flask, jsonify, request, g
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime, timedelta
from predict import forecast_aqi, forecast_noise

app = Flask(__name__)
CORS(app)   # allow frontend JS to call the API

DB = "prithvinet.db"


# ── DB helper ────────────────────────────────────────────────────────────────
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()


def rows_to_list(rows):
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
#  HOME PAGE APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/home/metrics/<region>")
def home_metrics(region):
    """Latest AQI, water, noise for the 4 metric cards on home page."""
    db = get_db()
    # Most recent monitoring record for this region
    row = db.execute("""
        SELECT aqi, pm25, no2, so2, ph, petroleum, nitrate, noise_day, noise_night
        FROM monitoring_data
        WHERE LOWER(region) = LOWER(?)
        ORDER BY submitted_at DESC LIMIT 1
    """, (region,)).fetchone()

    if not row:
        return jsonify({"error": "No data"}), 404

    def aqi_status(v):
        if v is None: return "N/A"
        if v <= 50: return "Good"
        if v <= 100: return "Satisfactory"
        if v <= 200: return "Moderate"
        if v <= 300: return "Poor"
        return "Severe"

    return jsonify({
        "air": {
            "aqi": row["aqi"],
            "no2": row["no2"],
            "so2": row["so2"],
            "status": aqi_status(row["aqi"])
        },
        "water": {
            "ph": row["ph"],
            "petroleum": row["petroleum"],
            "nitrate": row["nitrate"],
            "status": "Good" if 6.5 <= (row["ph"] or 7) <= 8.5 else "Concern"
        },
        "noise": {
            "day": row["noise_day"],
            "night": row["noise_night"],
            "status": "Normal" if (row["noise_day"] or 0) < 55 else "Elevated"
        }
    })


@app.route("/api/home/map/<region>")
def home_map(region):
    """Latest reading per station in a region — for heatmap markers."""
    db = get_db()
    rows = db.execute("""
        SELECT m.station_id, s.name, s.lat, s.lng,
               m.aqi, m.no2, m.so2, m.pm25,
               m.submitted_at
        FROM monitoring_data m
        JOIN monitoring_stations s ON m.station_id = s.station_id
        WHERE LOWER(m.region) = LOWER(?)
        AND m.submitted_at = (
            SELECT MAX(m2.submitted_at) FROM monitoring_data m2
            WHERE m2.station_id = m.station_id
        )
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/home/predict/aqi/<region>")
def predict_aqi(region):
    """24-hour AQI forecast using scikit-learn."""
    db = get_db()
    # Last 30 days of daily averages for this region
    rows = db.execute("""
        SELECT DATE(submitted_at) as day, AVG(aqi) as avg_aqi
        FROM monitoring_data
        WHERE LOWER(region) = LOWER(?)
        GROUP BY day
        ORDER BY day DESC LIMIT 30
    """, (region,)).fetchall()

    history = [r["avg_aqi"] for r in reversed(rows)]
    if len(history) < 7:
        return jsonify({"error": "Not enough data"}), 400

    result = forecast_aqi(history)
    return jsonify(result)


@app.route("/api/home/predict/noise/<region>")
def predict_noise(region):
    """4-week noise trend forecast."""
    db = get_db()
    rows = db.execute("""
        SELECT strftime('%Y-W%W', submitted_at) as week,
               AVG(noise_day) as avg_day, AVG(noise_night) as avg_night
        FROM monitoring_data
        WHERE LOWER(region) = LOWER(?)
        GROUP BY week
        ORDER BY week DESC LIMIT 12
    """, (region,)).fetchall()

    day_hist   = [r["avg_day"] for r in reversed(rows)]
    night_hist = [r["avg_night"] for r in reversed(rows)]
    result = forecast_noise(day_hist, night_hist)
    return jsonify(result)


# ─────────────────────────────────────────────────────────────────────────────
#  MONITORING TEAM APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/monitoring/submit", methods=["POST"])
def monitoring_submit():
    """Monitoring team submits a new reading."""
    data = request.get_json()
    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.execute("""
        INSERT INTO monitoring_data
        (station_id,region,submitted_by,submitted_at,
         aqi,pm25,no2,so2,co,o3,
         ph,turbidity,petroleum,nitrate,do_level,
         noise_day,noise_night,notes,status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        data.get("station_id"), data.get("region"), data.get("user_id"), now,
        data.get("aqi"), data.get("pm25"), data.get("no2"),
        data.get("so2"), data.get("co"), data.get("o3"),
        data.get("ph"), data.get("turbidity"),
        data.get("petroleum"), data.get("nitrate"), data.get("do_level"),
        data.get("noise_day"), data.get("noise_night"),
        data.get("notes", ""), "pending"
    ))
    db.commit()
    record_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

    # Check limits and fire alerts
    _check_monitoring_limits(db, data, record_id, now)

    return jsonify({"success": True, "id": record_id})


@app.route("/api/monitoring/log/<region>")
def monitoring_log(region):
    """Recent submission log for a region (shown in monitoring portal)."""
    db = get_db()
    rows = db.execute("""
        SELECT m.id, DATE(m.submitted_at) as date,
               s.name as station_name, m.region,
               m.aqi, m.noise_day, m.status, m.submitted_at
        FROM monitoring_data m
        JOIN monitoring_stations s ON m.station_id = s.station_id
        WHERE LOWER(m.region) = LOWER(?)
        ORDER BY m.submitted_at DESC LIMIT 20
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/monitoring/stations/<region>")
def monitoring_stations(region):
    db = get_db()
    rows = db.execute("""
        SELECT * FROM monitoring_stations WHERE LOWER(region) = LOWER(?)
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


# ─────────────────────────────────────────────────────────────────────────────
#  INDUSTRY USER APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/industry/submit", methods=["POST"])
def industry_submit():
    """Industry submits weekly emission report."""
    data = request.get_json()
    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    year, week, _ = datetime.now().isocalendar()
    period = data.get("reporting_period", f"{year}-W{week:02d}")

    db.execute("""
        INSERT INTO industry_data
        (industry_id,region,submitted_by,submitted_at,reporting_period,
         so2_emission,nox_emission,pm25_emission,co_emission,
         effluent_ph,bod,noise_day,noise_night,notes,compliance_status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        data.get("industry_id"), data.get("region"), data.get("user_id"), now, period,
        data.get("so2_emission"), data.get("nox_emission"),
        data.get("pm25_emission"), data.get("co_emission"),
        data.get("effluent_ph"), data.get("bod"),
        data.get("noise_day"), data.get("noise_night"),
        data.get("notes", ""), "pending"
    ))
    db.commit()
    record_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

    _check_industry_limits(db, data, record_id, now)

    return jsonify({"success": True, "id": record_id})


@app.route("/api/industry/log/<industry_id>")
def industry_log(industry_id):
    """Submission history for one industry."""
    db = get_db()
    rows = db.execute("""
        SELECT id, DATE(submitted_at) as date,
               reporting_period, so2_emission, nox_emission,
               pm25_emission, compliance_status, submitted_at
        FROM industry_data
        WHERE industry_id = ?
        ORDER BY submitted_at DESC LIMIT 20
    """, (industry_id,)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/industry/compliance-status/<industry_id>")
def industry_compliance_status(industry_id):
    """Check if industry has submitted reports on time."""
    db = get_db()
    # Check last 2 weeks
    two_weeks_ago = (datetime.now() - timedelta(weeks=2)).strftime("%Y-%m-%d")
    missing = []
    for i in range(1, 3):
        dt = datetime.now() - timedelta(weeks=i)
        year, week, _ = dt.isocalendar()
        period = f"{year}-W{week:02d}"
        row = db.execute("""
            SELECT id FROM industry_data
            WHERE industry_id = ? AND reporting_period = ?
        """, (industry_id, period)).fetchone()
        if not row:
            missing.append(period)
    return jsonify({"industry_id": industry_id, "missing_periods": missing})


# ─────────────────────────────────────────────────────────────────────────────
#  REGIONAL OFFICE APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/regional/industry-list/<region>")
def regional_industry_list(region):
    """All industries in a region with latest compliance status."""
    db = get_db()
    rows = db.execute("""
        SELECT i.industry_id, i.name, i.industry_type,
               d.reporting_period, d.compliance_status, d.submitted_at
        FROM industries i
        LEFT JOIN industry_data d ON i.industry_id = d.industry_id
        AND d.submitted_at = (
            SELECT MAX(d2.submitted_at) FROM industry_data d2
            WHERE d2.industry_id = i.industry_id
        )
        WHERE LOWER(i.region) = LOWER(?)
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/regional/complaints/<region>")
def regional_complaints(region):
    """Complaints assigned to this region."""
    db = get_db()
    rows = db.execute("""
        SELECT * FROM complaints
        WHERE LOWER(region) = LOWER(?)
        ORDER BY submitted_at DESC
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/regional/complaint/update", methods=["POST"])
def update_complaint():
    data = request.get_json()
    db = get_db()
    db.execute("UPDATE complaints SET status=? WHERE id=?",
               (data["status"], data["id"]))
    db.commit()
    return jsonify({"success": True})


@app.route("/api/regional/campaign", methods=["POST"])
def raise_campaign():
    """Regional officer raises a monitoring campaign — alert sent to monitoring teams."""
    data = request.get_json()
    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.execute("""
        INSERT INTO campaigns(created_at,created_by,region,title,description)
        VALUES (?,?,?,?,?)
    """, (now, data.get("created_by"), data.get("region"),
          data.get("title"), data.get("description", "")))
    db.commit()

    # Alert to all monitoring teams in this region
    db.execute("""
        INSERT INTO alerts
        (created_at,alert_type,severity,region,message,target_role,target_id)
        VALUES (?,?,?,?,?,?,?)
    """, (now, "campaign", "info", data.get("region"),
          f"Campaign: {data.get('title')} — {data.get('description','')}",
          "monitoring", None))
    db.commit()
    return jsonify({"success": True})


@app.route("/api/regional/weekly-chart/<region>")
def regional_weekly_chart(region):
    """7-day AQI data for regional office chart."""
    db = get_db()
    rows = db.execute("""
        SELECT DATE(submitted_at) as day,
               AVG(aqi) as avg_aqi, AVG(pm25) as avg_pm25, AVG(no2) as avg_no2
        FROM monitoring_data
        WHERE LOWER(region) = LOWER(?)
        AND submitted_at >= DATE('now', '-7 days')
        GROUP BY day ORDER BY day
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


# ─────────────────────────────────────────────────────────────────────────────
#  SUPER ADMIN APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/admin/region-stats")
def admin_region_stats():
    """Summary stats for all regions for the super admin."""
    db = get_db()
    regions = ["Raipur", "Bhilai", "Korba", "Bilaspur", "Raigarh", "Durg"]
    result = {}
    for region in regions:
        row = db.execute("""
            SELECT AVG(aqi) as avg_aqi FROM monitoring_data
            WHERE LOWER(region) = LOWER(?)
            AND submitted_at >= DATE('now', '-7 days')
        """, (region,)).fetchone()
        violations = db.execute("""
            SELECT COUNT(*) as cnt FROM alerts
            WHERE LOWER(region) = LOWER(?) AND severity='critical' AND resolved=0
        """, (region,)).fetchone()
        result[region] = {
            "avg_aqi": round(row["avg_aqi"] or 0, 1),
            "violations": violations["cnt"]
        }
    return jsonify(result)


@app.route("/api/admin/compare/<region_a>/<region_b>")
def admin_compare(region_a, region_b):
    """Weekly AQI comparison between two regions."""
    db = get_db()
    def get_weekly(region):
        rows = db.execute("""
            SELECT DATE(submitted_at) as day, AVG(aqi) as avg_aqi
            FROM monitoring_data
            WHERE LOWER(region) = LOWER(?)
            AND submitted_at >= DATE('now', '-7 days')
            GROUP BY day ORDER BY day
        """, (region,)).fetchall()
        return rows_to_list(rows)

    return jsonify({
        region_a: get_weekly(region_a),
        region_b: get_weekly(region_b)
    })


@app.route("/api/admin/violations")
def admin_violations():
    db = get_db()
    rows = db.execute("""
        SELECT * FROM alerts
        WHERE severity IN ('critical','warning') AND resolved=0
        ORDER BY created_at DESC LIMIT 30
    """).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/admin/industries/<region>")
def admin_industries(region):
    db = get_db()
    rows = db.execute("""
        SELECT i.industry_id, i.name, i.industry_type,
               d.compliance_status, d.submitted_at
        FROM industries i
        LEFT JOIN industry_data d ON i.industry_id = d.industry_id
        AND d.submitted_at = (
            SELECT MAX(d2.submitted_at) FROM industry_data d2
            WHERE d2.industry_id = i.industry_id
        )
        WHERE LOWER(i.region) = LOWER(?)
    """, (region,)).fetchall()
    return jsonify(rows_to_list(rows))


# ─────────────────────────────────────────────────────────────────────────────
#  ALERTS APIs
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/alerts/<role>/<user_id>")
def get_alerts(role, user_id):
    db = get_db()
    rows = db.execute("""
        SELECT * FROM alerts
        WHERE (target_role = ? OR target_id = ?)
        AND resolved = 0
        ORDER BY created_at DESC LIMIT 50
    """, (role, user_id)).fetchall()
    return jsonify(rows_to_list(rows))


@app.route("/api/alerts/resolve", methods=["POST"])
def resolve_alert():
    data = request.get_json()
    db = get_db()
    db.execute("UPDATE alerts SET resolved=1 WHERE id=?", (data["id"],))
    db.commit()
    return jsonify({"success": True})


# ─────────────────────────────────────────────────────────────────────────────
#  COMPLAINT (from home page)
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/complaint", methods=["POST"])
def submit_complaint():
    data = request.get_json()
    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    region = data.get("region", "Raipur")

    # Assign to regional officer
    officer_map = {
        "raipur": "RO-RYP", "bhilai": "RO-BHL",
        "korba": "RO-KRB"
    }
    assigned = officer_map.get(region.lower(), "RO-RYP")

    db.execute("""
        INSERT INTO complaints(submitted_at,region,message,status,assigned_to)
        VALUES (?,?,?,?,?)
    """, (now, region, data.get("message"), "open", assigned))
    db.commit()
    return jsonify({"success": True})


# ─────────────────────────────────────────────────────────────────────────────
#  INTERNAL — Limit checking & alert generation
# ─────────────────────────────────────────────────────────────────────────────

def _check_monitoring_limits(db, data, record_id, now):
    """Fire alerts when monitoring readings exceed prescribed limits."""
    checks = [
        ("AQI",         data.get("aqi"),        150, "regional_office"),
        ("NO2",         data.get("no2"),         150, "regional_office"),
        ("SO2",         data.get("so2"),         120, "regional_office"),
        ("PM2.5",       data.get("pm25"),        90,  "regional_office"),
        ("CO",          data.get("co"),          8,   "regional_office"),
        ("Noise_day",   data.get("noise_day"),   75,  "regional_office"),
        ("Noise_night", data.get("noise_night"), 65,  "regional_office"),
        ("Petroleum",   data.get("petroleum"),   1.0, "regional_office"),
        ("Nitrate",     data.get("nitrate"),     50,  "regional_office"),
    ]
    region = data.get("region", "")
    source = data.get("station_id", "")

    for param, val, limit, role in checks:
        if val is not None and float(val) > limit:
            severity = "critical" if float(val) > limit * 1.3 else "warning"
            msg = (f"{param} reading of {val} at {source} "
                   f"exceeds prescribed limit of {limit}. Region: {region}")
            db.execute("""
                INSERT INTO alerts
                (created_at,alert_type,severity,region,source_id,source_type,
                 parameter,measured_value,limit_value,message,target_role)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (now, "limit_exceeded", severity, region, source,
                  "monitoring", param, val, limit, msg, role))

    # Also alert super admin for critical
    db.commit()


def _check_industry_limits(db, data, record_id, now):
    """Fire alerts when industry emissions exceed limits."""
    checks = [
        ("SO2_emission",  data.get("so2_emission"),  200),
        ("NOx_emission",  data.get("nox_emission"),  300),
        ("PM2.5_emission",data.get("pm25_emission"), 120),
        ("BOD",           data.get("bod"),            100),
        ("Noise_day",     data.get("noise_day"),      75),
        ("Noise_night",   data.get("noise_night"),    65),
    ]
    region = data.get("region", "")
    iid = data.get("industry_id", "")

    violated = False
    for param, val, limit in checks:
        if val is not None and float(val) > limit:
            violated = True
            severity = "critical"
            msg = (f"Industry {iid} — {param} = {val} exceeds limit {limit}. "
                   f"Region: {region}")
            # Alert regional office
            db.execute("""
                INSERT INTO alerts
                (created_at,alert_type,severity,region,source_id,source_type,
                 parameter,measured_value,limit_value,message,target_role)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (now, "limit_exceeded", "critical", region, iid,
                  "industry", param, val, limit, msg, "regional_office"))
            # Alert super admin too
            db.execute("""
                INSERT INTO alerts
                (created_at,alert_type,severity,region,source_id,source_type,
                 parameter,measured_value,limit_value,message,target_role,target_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (now, "limit_exceeded", "critical", region, iid,
                  "industry", param, val, limit, msg, "super_admin", "SA-001"))

    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
#  WEEKLY COMPLIANCE CHECKER (run this via cron or scheduler)
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/admin/run-compliance-check", methods=["POST"])
def run_compliance_check():
    """
    Call weekly (e.g. via cron: curl -X POST localhost:5000/api/admin/run-compliance-check)
    Checks every industry for missing weekly reports.
    1 week overdue → alert to industry
    2 weeks overdue → violation notice to super admin
    """
    db = get_db()
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    fired = 0

    industries = db.execute("SELECT * FROM industries").fetchall()
    for ind in industries:
        iid = ind["industry_id"]
        for weeks_back in [1, 2]:
            dt = now - timedelta(weeks=weeks_back)
            year, week, _ = dt.isocalendar()
            period = f"{year}-W{week:02d}"

            row = db.execute("""
                SELECT id FROM industry_data
                WHERE industry_id = ? AND reporting_period = ?
            """, (iid, period)).fetchone()

            if not row:
                # Already alerted?
                existing = db.execute("""
                    SELECT id FROM alerts
                    WHERE source_id=? AND message LIKE ? AND resolved=0
                """, (iid, f"%{period}%")).fetchone()
                if existing:
                    continue

                if weeks_back == 1:
                    msg = (f"{ind['name']} has not submitted weekly report "
                           f"for {period}. Deadline passed.")
                    db.execute("""
                        INSERT INTO alerts
                        (created_at,alert_type,severity,region,source_id,source_type,
                         message,target_role,target_id)
                        VALUES (?,?,?,?,?,?,?,?,?)
                    """, (now_str, "missing_report", "warning",
                          ind["region"], iid, "industry", msg,
                          "industry", iid))
                else:
                    msg = (f"VIOLATION NOTICE: {ind['name']} report for {period} "
                           f"overdue by 2 weeks. Action required.")
                    db.execute("""
                        INSERT INTO alerts
                        (created_at,alert_type,severity,region,source_id,source_type,
                         message,target_role,target_id)
                        VALUES (?,?,?,?,?,?,?,?,?)
                    """, (now_str, "violation_notice", "critical",
                          ind["region"], iid, "industry", msg,
                          "super_admin", "SA-001"))
                fired += 1

    db.commit()
    return jsonify({"success": True, "alerts_fired": fired})


if __name__ == "__main__":
    print("🌿 PrithviNet backend starting on http://localhost:5000")
    app.run(debug=True, port=5000)
