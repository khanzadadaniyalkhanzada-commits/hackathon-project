"""
database_manager.py
-------------------
DatabaseManager: the only class allowed to touch SQLite.

Single Responsibility: every other class works with Complaint objects and
never writes raw SQL. This keeps persistence isolated and swappable.
"""

import os
import sqlite3

from .models import Complaint

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "civic.db")


class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row  # rows behave like dicts
        return conn

    def _init_schema(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS complaints (
                    id                  TEXT PRIMARY KEY,
                    description         TEXT NOT NULL,
                    location            TEXT,
                    citizen_name        TEXT,
                    citizen_contact     TEXT,
                    date                TEXT,
                    category            TEXT,
                    priority            TEXT,
                    summary             TEXT,
                    assigned_department TEXT,
                    confidence          REAL,
                    status              TEXT,
                    image               TEXT
                )
                """
            )
            # Migrate older databases that were created before the image column.
            cols = [r[1] for r in conn.execute(
                "PRAGMA table_info(complaints)").fetchall()]
            if "image" not in cols:
                conn.execute("ALTER TABLE complaints ADD COLUMN image TEXT")

    # ------------------------------------------------------------------
    # Create / Update
    # ------------------------------------------------------------------
    def save(self, complaint: Complaint):
        """Insert or replace a complaint (works with the Complaint object)."""
        d = complaint.to_dict()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO complaints
                (id, description, location, citizen_name, citizen_contact, date,
                 category, priority, summary, assigned_department, confidence, status, image)
                VALUES (:id, :description, :location, :citizen_name, :citizen_contact,
                        :date, :category, :priority, :summary, :assigned_department,
                        :confidence, :status, :image)
                """,
                d,
            )

    def update_status(self, complaint_id: str, status: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE complaints SET status = ? WHERE id = ?",
                (status, complaint_id),
            )
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def get(self, complaint_id: str):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE id = ?", (complaint_id,)
            ).fetchone()
        return Complaint.from_dict(dict(row)) if row else None

    def all(self):
        """Return every complaint as a list of Complaint objects (newest first)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM complaints ORDER BY date DESC"
            ).fetchall()
        return [Complaint.from_dict(dict(r)) for r in rows]

    def query(self, category=None, priority=None, status=None,
              search=None, department=None):
        """Flexible filtered read used by the admin dashboard."""
        sql = "SELECT * FROM complaints WHERE 1=1"
        params = []
        if category and category != "All":
            sql += " AND category = ?"; params.append(category)
        if priority and priority != "All":
            sql += " AND priority = ?"; params.append(priority)
        if status and status != "All":
            sql += " AND status = ?"; params.append(status)
        if department and department != "All":
            sql += " AND assigned_department = ?"; params.append(department)
        if search:
            sql += " AND (description LIKE ? OR location LIKE ? OR id LIKE ?)"
            like = f"%{search}%"
            params += [like, like, like]
        sql += " ORDER BY date DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [Complaint.from_dict(dict(r)) for r in rows]

    def count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
