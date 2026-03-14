"""
PrithviNet — Database Initialisation & Seed Script
Run once: python init_db.py
Creates prithvinet.db with all tables + realistic historical data.
"""

import sqlite3
import random
from datetime import datetime, timedelta

DB = "prithvinet.db"

# ── Prescribed limits ────────────────────────────────────────────────────────
LIMITS = {
    "AQI":         {"warn": 100, "danger": 150},
    "PM25":        {"warn": 60,  "danger": 90},   # μg/m³
    "NO2":         {"warn": 80,  "danger": 150},  # μg/m³
    "SO2":         {"warn": 80,  "danger": 120},  # μg/m³
    "CO":          {"warn": 4,   "danger": 8},    # ppm
    "O3":          {"warn": 100, "danger": 150},  # μg/m³
    "pH":          {"warn_low": 6.5, "warn_high": 8.5},
    "petroleum":   {"warn": 0.1, "danger": 1.0},  # mg/l
    "nitrate":     {"warn": 10,  "danger": 50},   # mg/l
    "noise_day":   {"warn": 55,  "danger": 75},   # dB
    "noise_night": {"warn": 45,  "danger": 65},   # dB
    "SO2_ind":     {"warn": 100, "danger": 200},  # industrial emission
    "NOx_ind":     {"warn": 150, "danger": 300},
    "PM25_ind":    {"warn": 60,  "danger": 120},
    "BOD":         {"warn": 30,  "danger": 100},  # mg/l
}

REGIONS = ["Raipur", "Bhilai", "Korba", "Bilaspur", "Raigarh", "Durg"]

MONITORING_STATIONS = [
    ("MS-RYP-01", "Raipur Central",    "Raipur",   21.2514,  81.6296),
    ("MS-RYP-02", "Telibandha",        "Raipur",   21.2600,  81.6400),
    ("MS-RYP-03", "Pandri",            "Raipur",   21.2350,  81.6150),
    ("MS-BHL-01", "BSP Gate",          "Bhilai",   21.2090,  81.4285),
    ("MS-BHL-02", "Sector 6",          "Bhilai",   21.2200,  81.4400),
    ("MS-KRB-01", "NTPC Zone",         "Korba",    22.3595,  82.7501),
    ("MS-KRB-02", "Korba Town",        "Korba",    22.3450,  82.7350),
    ("MS-BLS-01", "Bilaspur Central",  "Bilaspur", 22.0796,  82.1391),
    ("MS-RGH-01", "Raigarh Industrial","Raigarh",  21.8974,  83.3960),
    ("MS-DRG-01", "Durg Central",      "Durg",     21.1904,  81.2849),
]

USERS = [
    # (id, name, role, region, password_hash_placeholder)
    ("SA-001",  "Rajesh Kumar",   "super_admin",    None,       "hashed_pw"),
    ("RO-RYP",  "Priya Sharma",   "regional_office","Raipur",   "hashed_pw"),
    ("RO-BHL",  "Amit Singh",     "regional_office","Bhilai",   "hashed_pw"),
    ("RO-KRB",  "Sunita Verma",   "regional_office","Korba",    "hashed_pw"),
    ("MT-001",  "Team Alpha",     "monitoring",     "Raipur",   "hashed_pw"),
    ("MT-002",  "Team Beta",      "monitoring",     "Bhilai",   "hashed_pw"),
    ("MT-003",  "Team Gamma",     "monitoring",     "Korba",    "hashed_pw"),
    ("IND-001", "Apex Pharma",    "industry",       "Raipur",   "hashed_pw"),
    ("IND-002", "BSP Unit A",     "industry",       "Bhilai",   "hashed_pw"),
    ("IND-003", "NTPC Korba",     "industry",       "Korba",    "hashed_pw"),
    ("IND-004", "Jindal Steel",   "industry",       "Raigarh",  "hashed_pw"),
    ("IND-005", "Bilaspur Tex",   "industry",       "Bilaspur", "hashed_pw"),
]

INDUSTRIES = [
    ("IND-001", "Apex Pharma",         "Raipur",   "Pharma",   21.2514, 81.6296),
    ("IND-002", "BSP Unit A",          "Bhilai",   "Steel",    21.2090, 81.4285),
    ("IND-003", "NTPC Korba",          "Korba",    "Power",    22.3595, 82.7501),
    ("IND-004", "Jindal Steel",        "Raigarh",  "Steel",    21.8974, 83.3960),
    ("IND-005", "Bilaspur Textiles",   "Bilaspur", "Textile",  22.0796, 82.1391),
    ("IND-006", "Balco Aluminium",     "Korba",    "Metal",    22.3700, 82.7600),
    ("IND-007", "Raipur Cement",       "Raipur",   "Cement",   21.2600, 81.6500),
    ("IND-008", "Durg Ceramics",       "Durg",     "Ceramic",  21.1904, 81.2849),
]


def create_tables(conn):
    c = conn.cursor()

    # Users
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        region TEXT,
        password_hash TEXT
    )""")

    # Monitoring stations
    c.execute("""CREATE TABLE IF NOT EXISTS monitoring_stations (
        station_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        region TEXT NOT NULL,
        lat REAL,
        lng REAL
    )""")

    # Industries
    c.execute("""CREATE TABLE IF NOT EXISTS industries (
        industry_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        region TEXT NOT NULL,
        industry_type TEXT,
        lat REAL,
        lng REAL
    )""")

    # ── MONITORING TEAM submissions ───────────────────────────────────────────
    # Air + water + noise data submitted by field teams
    c.execute("""CREATE TABLE IF NOT EXISTS monitoring_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        station_id TEXT NOT NULL,
        region TEXT NOT NULL,
        submitted_by TEXT NOT NULL,        -- user id
        submitted_at DATETIME NOT NULL,
        -- Air
        aqi REAL,
        pm25 REAL,
        no2 REAL,
        so2 REAL,
        co REAL,
        o3 REAL,
        -- Water
        ph REAL,
        turbidity TEXT,
        petroleum REAL,
        nitrate REAL,
        do_level REAL,
        -- Noise
        noise_day REAL,
        noise_night REAL,
        -- Meta
        notes TEXT,
        status TEXT DEFAULT 'pending',     -- pending / verified
        FOREIGN KEY(station_id) REFERENCES monitoring_stations(station_id)
    )""")

    # ── INDUSTRY submissions ──────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS industry_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        industry_id TEXT NOT NULL,
        region TEXT NOT NULL,
        submitted_by TEXT NOT NULL,
        submitted_at DATETIME NOT NULL,
        reporting_period TEXT NOT NULL,     -- e.g. "2026-W10"
        -- Emissions
        so2_emission REAL,
        nox_emission REAL,
        pm25_emission REAL,
        co_emission REAL,
        -- Effluent
        effluent_ph REAL,
        bod REAL,
        -- Noise
        noise_day REAL,
        noise_night REAL,
        notes TEXT,
        compliance_status TEXT DEFAULT 'pending',  -- pending / approved / violation
        FOREIGN KEY(industry_id) REFERENCES industries(industry_id)
    )""")

    # ── Alerts ───────────────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at DATETIME NOT NULL,
        alert_type TEXT NOT NULL,    -- 'limit_exceeded' | 'missing_report' | 'violation_notice' | 'campaign'
        severity TEXT NOT NULL,      -- 'info' | 'warning' | 'critical'
        region TEXT,
        source_id TEXT,              -- station_id or industry_id
        source_type TEXT,            -- 'monitoring' | 'industry'
        parameter TEXT,              -- which param triggered
        measured_value REAL,
        limit_value REAL,
        message TEXT NOT NULL,
        target_role TEXT NOT NULL,   -- who should see it: 'industry' | 'regional_office' | 'super_admin' | 'monitoring'
        target_id TEXT,              -- specific user id or NULL for role-wide
        is_read INTEGER DEFAULT 0,
        resolved INTEGER DEFAULT 0
    )""")

    # ── Complaints ────────────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        submitted_at DATETIME NOT NULL,
        region TEXT,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'open',    -- open / in_review / closed
        assigned_to TEXT               -- regional_office user id
    )""")

    # ── Campaigns ────────────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at DATETIME NOT NULL,
        created_by TEXT NOT NULL,      -- regional officer id
        region TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'active'   -- active / closed
    )""")

    # ── Prescribed limits ─────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS prescribed_limits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        parameter TEXT NOT NULL,
        warn_level REAL,
        danger_level REAL,
        unit TEXT
    )""")

    conn.commit()
    print("✅ Tables created.")


def seed_users(conn):
    c = conn.cursor()
    for u in USERS:
        c.execute("INSERT OR IGNORE INTO users VALUES (?,?,?,?,?)", u)
    conn.commit()
    print("✅ Users seeded.")


def seed_stations(conn):
    c = conn.cursor()
    for s in MONITORING_STATIONS:
        c.execute("INSERT OR IGNORE INTO monitoring_stations VALUES (?,?,?,?,?)", s)
    conn.commit()
    print("✅ Stations seeded.")


def seed_industries(conn):
    c = conn.cursor()
    for i in INDUSTRIES:
        c.execute("INSERT OR IGNORE INTO industries VALUES (?,?,?,?,?,?)", i)
    conn.commit()
    print("✅ Industries seeded.")


def seed_limits(conn):
    c = conn.cursor()
    rows = [
        ("AQI",         100,  150,  "index"),
        ("PM2.5",       60,   90,   "μg/m³"),
        ("NO2",         80,   150,  "μg/m³"),
        ("SO2",         80,   120,  "μg/m³"),
        ("CO",          4,    8,    "ppm"),
        ("O3",          100,  150,  "μg/m³"),
        ("pH_low",      6.5,  None, ""),
        ("pH_high",     8.5,  None, ""),
        ("Petroleum",   0.1,  1.0,  "mg/l"),
        ("Nitrate",     10,   50,   "mg/l"),
        ("Noise_day",   55,   75,   "dB"),
        ("Noise_night", 45,   65,   "dB"),
        ("SO2_ind",     100,  200,  "μg/m³"),
        ("NOx_ind",     150,  300,  "μg/m³"),
        ("PM25_ind",    60,   120,  "μg/m³"),
        ("BOD",         30,   100,  "mg/l"),
    ]
    for r in rows:
        c.execute("INSERT OR IGNORE INTO prescribed_limits(parameter,warn_level,danger_level,unit) VALUES (?,?,?,?)", r)
    conn.commit()
    print("✅ Limits seeded.")


def seed_monitoring_history(conn):
    """
    Generate 90 days of daily monitoring data for each station.
    Realistic values with some that breach limits to trigger alerts.
    """
    c = conn.cursor()
    base = datetime.now() - timedelta(days=90)
    count = 0

    # Base AQI by region
    region_base_aqi = {
        "Raipur": 130, "Bhilai": 168, "Korba": 195,
        "Bilaspur": 112, "Raigarh": 158, "Durg": 102
    }

    for station in MONITORING_STATIONS:
        sid, sname, region, lat, lng = station
        base_aqi = region_base_aqi[region]

        for day in range(90):
            dt = base + timedelta(days=day)
            # Daily variation
            aqi = round(max(30, base_aqi + random.gauss(0, 18)), 1)
            pm25 = round(aqi * 0.42 + random.gauss(0, 5), 1)
            no2 = round(random.uniform(20, 90), 1)
            so2 = round(random.uniform(15, 100), 1)
            co = round(random.uniform(0.5, 7), 2)
            o3 = round(random.uniform(40, 130), 1)
            ph = round(random.uniform(6.2, 8.8), 2)
            petroleum = round(random.uniform(0.01, 1.2), 3)
            nitrate = round(random.uniform(2, 55), 1)
            do_lvl = round(random.uniform(4, 9), 1)
            turb = random.choice(["Low", "Medium", "High"])
            noise_day = round(random.uniform(40, 80), 1)
            noise_night = round(random.uniform(28, 70), 1)

            # Pick a monitoring team user for the region
            user_map = {"Raipur": "MT-001", "Bhilai": "MT-002", "Korba": "MT-003"}
            user = user_map.get(region, "MT-001")
            status = "verified" if day < 85 else "pending"

            c.execute("""INSERT INTO monitoring_data
                (station_id,region,submitted_by,submitted_at,
                 aqi,pm25,no2,so2,co,o3,
                 ph,turbidity,petroleum,nitrate,do_level,
                 noise_day,noise_night,notes,status)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (sid, region, user, dt.strftime("%Y-%m-%d %H:%M:%S"),
                 aqi, pm25, no2, so2, co, o3,
                 ph, turb, petroleum, nitrate, do_lvl,
                 noise_day, noise_night, "", status))
            count += 1

    conn.commit()
    print(f"✅ Monitoring history seeded: {count} records.")


def seed_industry_history(conn):
    """90 days of weekly industry reports (every 7 days)."""
    c = conn.cursor()
    base = datetime.now() - timedelta(days=90)
    count = 0

    industry_base = {
        "IND-001": {"so2": 60,  "nox": 90,  "pm25": 40},
        "IND-002": {"so2": 140, "nox": 220, "pm25": 90},
        "IND-003": {"so2": 180, "nox": 280, "pm25": 110},
        "IND-004": {"so2": 155, "nox": 240, "pm25": 100},
        "IND-005": {"so2": 50,  "nox": 80,  "pm25": 35},
        "IND-006": {"so2": 160, "nox": 260, "pm25": 105},
        "IND-007": {"so2": 75,  "nox": 120, "pm25": 55},
        "IND-008": {"so2": 45,  "nox": 70,  "pm25": 30},
    }

    ind_user_map = {
        "IND-001": "IND-001", "IND-002": "IND-002",
        "IND-003": "IND-003", "IND-004": "IND-004",
        "IND-005": "IND-005",
    }

    for ind in INDUSTRIES:
        iid, iname, region, itype, lat, lng = ind
        base_vals = industry_base.get(iid, {"so2": 80, "nox": 120, "pm25": 50})
        user = ind_user_map.get(iid, "IND-001")

        week = 0
        for day in range(0, 90, 7):
            week += 1
            dt = base + timedelta(days=day)
            year, iso_week, _ = dt.isocalendar()
            period = f"{year}-W{iso_week:02d}"

            # Skip ~15% submissions to simulate non-compliance
            if random.random() < 0.15:
                continue

            so2  = round(max(10, base_vals["so2"]  + random.gauss(0, 20)), 1)
            nox  = round(max(10, base_vals["nox"]  + random.gauss(0, 30)), 1)
            pm25 = round(max(5,  base_vals["pm25"] + random.gauss(0, 15)), 1)
            co   = round(random.uniform(0.5, 8), 2)
            ph   = round(random.uniform(6.0, 9.0), 2)
            bod  = round(random.uniform(10, 120), 1)
            nd   = round(random.uniform(45, 85), 1)
            nn   = round(random.uniform(35, 70), 1)

            # Determine compliance
            is_violation = (so2 > 200 or nox > 300 or pm25 > 120 or bod > 100)
            comp_status = "violation" if is_violation else (
                "approved" if random.random() > 0.3 else "pending")

            c.execute("""INSERT INTO industry_data
                (industry_id,region,submitted_by,submitted_at,reporting_period,
                 so2_emission,nox_emission,pm25_emission,co_emission,
                 effluent_ph,bod,noise_day,noise_night,notes,compliance_status)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (iid, region, user, dt.strftime("%Y-%m-%d %H:%M:%S"), period,
                 so2, nox, pm25, co, ph, bod, nd, nn, "", comp_status))
            count += 1

    conn.commit()
    print(f"✅ Industry history seeded: {count} records.")


def seed_sample_alerts(conn):
    c = conn.cursor()
    now = datetime.now()
    alerts = [
        (now - timedelta(hours=2), "limit_exceeded", "critical", "Korba",
         "MS-KRB-01", "monitoring", "AQI", 218, 150,
         "AQI of 218 recorded at NTPC Zone — exceeds danger limit of 150",
         "regional_office", "RO-KRB"),
        (now - timedelta(hours=5), "missing_report", "warning", "Bhilai",
         "IND-002", "industry", None, None, None,
         "BSP Unit A has not submitted weekly report for Week 10",
         "industry", "IND-002"),
        (now - timedelta(days=1), "violation_notice", "critical", "Raipur",
         "IND-001", "industry", "SO2_emission", 215, 200,
         "Apex Pharma SO2 emission 215 μg/m³ exceeds limit. Report overdue 2 weeks.",
         "super_admin", "SA-001"),
        (now - timedelta(hours=8), "limit_exceeded", "warning", "Raipur",
         "MS-RYP-03", "monitoring", "NO2", 162, 150,
         "NO2 level 162 μg/m³ at Pandri — exceeds danger limit",
         "regional_office", "RO-RYP"),
        (now - timedelta(days=2), "campaign", "info", "Raipur",
         None, None, None, None, None,
         "Special Monitoring Campaign: Diwali Air Quality — all teams report hourly",
         "monitoring", "MT-001"),
    ]
    for a in alerts:
        c.execute("""INSERT INTO alerts
            (created_at,alert_type,severity,region,source_id,source_type,
             parameter,measured_value,limit_value,message,target_role,target_id)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", a)
    conn.commit()
    print("✅ Sample alerts seeded.")


def seed_complaints(conn):
    c = conn.cursor()
    samples = [
        ("2026-03-10 10:30:00", "Raipur", "Strong chemical smell near Pandri locality since last week", "open", "RO-RYP"),
        ("2026-03-11 14:00:00", "Korba", "Black smoke from NTPC area visible every morning", "in_review", "RO-KRB"),
        ("2026-03-12 09:00:00", "Bhilai", "Noise from plant exceeds limits at night", "open", "RO-BHL"),
    ]
    for s in samples:
        c.execute("INSERT INTO complaints(submitted_at,region,message,status,assigned_to) VALUES (?,?,?,?,?)", s)
    conn.commit()
    print("✅ Complaints seeded.")


if __name__ == "__main__":
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    create_tables(conn)
    seed_users(conn)
    seed_stations(conn)
    seed_industries(conn)
    seed_limits(conn)
    seed_monitoring_history(conn)
    seed_industry_history(conn)
    seed_sample_alerts(conn)
    seed_complaints(conn)
    conn.close()
    print(f"\n🎉 Database '{DB}' ready!")
