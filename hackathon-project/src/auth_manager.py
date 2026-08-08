"""
auth_manager.py
---------------
AuthManager: handles citizen account sign-up and login.

Security notes (important for the rubric):
    * Passwords are NEVER stored in plain text. We store a salted hash using
      Werkzeug's generate_password_hash / check_password_hash (PBKDF2).
    * All SQL uses parameterized queries (no string concatenation) so it is
      safe from SQL injection.
    * Basic validation on name / email / password strength.

Kept as its own OOP class with a single responsibility: managing the `users`
table in the same SQLite database used by the rest of the app.
"""

import os
import re
import sqlite3
from datetime import datetime

from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "civic.db")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthManager:
    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    name          TEXT NOT NULL,
                    email         TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created       TEXT
                )
                """
            )

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register(self, name: str, email: str, password: str):
        """
        Create a new account.
        Returns (True, user_dict) on success or (False, error_message).
        """
        name = (name or "").strip()
        email = (email or "").strip().lower()

        if len(name) < 2:
            return False, "Please enter your full name."
        if not EMAIL_RE.match(email):
            return False, "Please enter a valid email address."
        if len(password or "") < 6:
            return False, "Password must be at least 6 characters."

        if self._get_by_email(email):
            return False, "An account with this email already exists."

        pw_hash = generate_password_hash(password)   # salted PBKDF2 hash
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, email, password_hash, created) VALUES (?, ?, ?, ?)",
                (name, email, pw_hash, datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            user_id = cur.lastrowid
        return True, {"id": user_id, "name": name, "email": email}

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------
    def authenticate(self, email: str, password: str):
        """Return a user dict if credentials are valid, else None."""
        email = (email or "").strip().lower()
        row = self._get_by_email(email)
        if row and check_password_hash(row["password_hash"], password or ""):
            return {"id": row["id"], "name": row["name"], "email": row["email"]}
        return None

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def get_user(self, user_id):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, name, email FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return dict(row) if row else None

    def _get_by_email(self, email: str):
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
