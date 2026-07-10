"""
SQLite persistence layer. Doubles as the system's 'memory':
  - resources / needs tables: the live retrievable state of the world.
  - session_memory table: short-term memory of what each user session has
    already submitted, so the reflection agent can flag likely duplicates.
  - logs table: append-only audit trail (feeds the evaluation sheet).
"""
import sqlite3
import time
from contextlib import contextmanager
from typing import List, Optional

from src import config
from src.models.schemas import Resource, Need


SCHEMA = """
CREATE TABLE IF NOT EXISTS resources (
    resource_id TEXT PRIMARY KEY,
    type TEXT, quantity INTEGER, location TEXT,
    lat REAL, lon REAL, status TEXT
);
CREATE TABLE IF NOT EXISTS needs (
    need_id TEXT PRIMARY KEY,
    need_type TEXT, quantity INTEGER, location TEXT,
    lat REAL, lon REAL, urgency TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS session_memory (
    session_id TEXT,
    need_type TEXT,
    location TEXT,
    summary TEXT,
    created_at REAL
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp REAL,
    input_text TEXT,
    need_type TEXT,
    urgency TEXT,
    matched INTEGER,
    confidence REAL,
    success INTEGER,
    used_fallback INTEGER,
    latency_ms REAL,
    error TEXT
);
"""


class DisasterDB:
    def __init__(self, db_path: str = config.DB_PATH):
        self.db_path = db_path
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self):
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    # --- resources ---------------------------------------------------
    def upsert_resource(self, r: Resource):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO resources VALUES (?,?,?,?,?,?,?)",
                (r.resource_id, r.type, r.quantity, r.location, r.lat, r.lon, r.status),
            )

    def get_resources(self, status: Optional[str] = None, resource_type: Optional[str] = None) -> List[Resource]:
        query = "SELECT * FROM resources WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if resource_type:
            query += " AND type = ?"
            params.append(resource_type)
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [Resource(**dict(row)) for row in rows]

    def count_resources(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) c FROM resources").fetchone()["c"]

    def mark_resource_status(self, resource_id: str, status: str):
        with self._conn() as conn:
            conn.execute("UPDATE resources SET status=? WHERE resource_id=?", (status, resource_id))

    # --- needs ---------------------------------------------------------
    def upsert_need(self, n: Need):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO needs VALUES (?,?,?,?,?,?,?,?)",
                (n.need_id, n.need_type, n.quantity, n.location, n.lat, n.lon, n.urgency, n.status),
            )

    def get_needs(self) -> List[Need]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM needs").fetchall()
        return [Need(**dict(row)) for row in rows]

    # --- session memory --------------------------------------------------
    def remember(self, session_id: str, need_type: str, location: str, summary: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO session_memory VALUES (?,?,?,?,?)",
                (session_id, need_type, location, summary, time.time()),
            )

    def recall_similar(self, session_id: str, need_type: str, location: str) -> List[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM session_memory WHERE session_id=? AND need_type=? AND location=?",
                (session_id, need_type, location),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- logs ------------------------------------------------------------
    def insert_log(self, **kwargs):
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO logs
                (session_id, timestamp, input_text, need_type, urgency, matched,
                 confidence, success, used_fallback, latency_ms, error)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    kwargs.get("session_id"), time.time(), kwargs.get("input_text"),
                    kwargs.get("need_type"), kwargs.get("urgency"),
                    int(bool(kwargs.get("matched"))), kwargs.get("confidence"),
                    int(bool(kwargs.get("success"))), int(bool(kwargs.get("used_fallback"))),
                    kwargs.get("latency_ms"), kwargs.get("error"),
                ),
            )

    def get_logs(self, limit: int = 200) -> List[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
