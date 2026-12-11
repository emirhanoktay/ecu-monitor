"""SQLite storage for readings and faults."""
import sqlite3
from datetime import datetime, timedelta, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id     TEXT NOT NULL,
    ts             TEXT NOT NULL,
    rpm            INTEGER NOT NULL,
    coolant_temp_c REAL NOT NULL,
    speed_kmh      REAL NOT NULL,
    battery_v      REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS faults (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id  TEXT NOT NULL,
    name        TEXT NOT NULL,
    code        TEXT,             -- NULL = fault has no diagnostic code
    severity    TEXT NOT NULL,
    value       REAL NOT NULL,
    threshold   REAL NOT NULL,
    started_at  TEXT NOT NULL,
    cleared_at  TEXT,             -- NULL = fault is still active
    email_sent  INTEGER NOT NULL DEFAULT 0
);
"""


def connect(path: str | None = None, init: bool = True) -> sqlite3.Connection:
    """Open the database. init=True creates the tables if missing."""
    conn = sqlite3.connect(path or config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    if init:
        conn.execute("PRAGMA journal_mode=WAL")  # lets the dashboard read while the backend writes
        conn.executescript(SCHEMA)
        conn.commit()
    return conn


# ---------- writes (backend) ----------

def insert_reading(conn: sqlite3.Connection, r: dict) -> None:
    conn.execute(
        "INSERT INTO readings (vehicle_id, ts, rpm, coolant_temp_c, speed_kmh, battery_v) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (r["vehicle_id"], r["ts"], r["rpm"], r["coolant_temp_c"], r["speed_kmh"], r["battery_v"]),
    )
    conn.commit()


def open_fault(conn: sqlite3.Connection, vehicle_id: str, fault, started_at: str) -> int:
    cur = conn.execute(
        "INSERT INTO faults (vehicle_id, name, code, severity, value, threshold, started_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (vehicle_id, fault.name, fault.code, fault.severity,
         fault.value, fault.threshold, started_at),
    )
    conn.commit()
    return cur.lastrowid


def clear_fault(conn: sqlite3.Connection, fault_id: int, cleared_at: str) -> None:
    conn.execute("UPDATE faults SET cleared_at = ? WHERE id = ?", (cleared_at, fault_id))
    conn.commit()


def mark_email_sent(conn: sqlite3.Connection, fault_id: int) -> None:
    conn.execute("UPDATE faults SET email_sent = 1 WHERE id = ?", (fault_id,))
    conn.commit()


# ---------- reads ----------

def get_active_faults(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM faults WHERE cleared_at IS NULL ORDER BY id").fetchall()


def get_latest_reading(conn: sqlite3.Connection) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1").fetchone()


def get_recent_readings(conn: sqlite3.Connection, minutes: int = 5) -> list[sqlite3.Row]:
    """Readings from the last `minutes` minutes, oldest first."""
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat(timespec="milliseconds")
    return conn.execute(
        "SELECT * FROM readings WHERE ts >= ? ORDER BY id", (cutoff,)
    ).fetchall()


def get_faults(conn: sqlite3.Connection, limit: int = 200) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM faults ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
