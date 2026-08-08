"""
db.py
-----
SQLite-backed storage for user accounts and per-tool usage history.

Kept deliberately simple: plain SQLite (stdlib sqlite3), password hashing via
hashlib.pbkdf2_hmac (no external auth library needed). Good enough for a
portfolio project; a production app would use a managed auth provider instead.
"""

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "app.db"


@contextmanager
def _get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they don't exist yet. Safe to call on every app startup."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                input_summary TEXT NOT NULL,
                output_summary TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


# --------------------------------------------------------------------------
# Password hashing
# --------------------------------------------------------------------------

def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


# --------------------------------------------------------------------------
# Users
# --------------------------------------------------------------------------

@dataclass
class User:
    id: int
    username: str


def create_user(username: str, password: str) -> User:
    """
    Register a new user.

    Raises:
        ValueError: if the username is already taken or inputs are invalid.
    """
    username = username.strip()
    if not username or not password:
        raise ValueError("Username and password are required.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")

    salt = secrets.token_hex(16)
    password_hash = _hash_password(password, salt)

    with _get_connection() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
                (username, password_hash, salt, datetime.utcnow().isoformat()),
            )
        except sqlite3.IntegrityError:
            raise ValueError(f"Username '{username}' is already taken.")

    return User(id=cursor.lastrowid, username=username)


def verify_user(username: str, password: str) -> Optional[User]:
    """Returns the User if credentials are valid, otherwise None."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, salt FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if row is None:
        return None

    computed_hash = _hash_password(password, row["salt"])
    if computed_hash != row["password_hash"]:
        return None

    return User(id=row["id"], username=row["username"])


# --------------------------------------------------------------------------
# History
# --------------------------------------------------------------------------

def save_history_entry(username: str, tool_name: str, input_summary: str, output_summary: str) -> None:
    """Record one tool usage entry, truncated to keep the table lightweight."""
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO history (username, tool_name, input_summary, output_summary, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (username, tool_name, input_summary[:500], output_summary[:2000], datetime.utcnow().isoformat()),
        )


@dataclass
class HistoryEntry:
    id: int
    tool_name: str
    input_summary: str
    output_summary: str
    created_at: str


def get_history(username: str, tool_name: Optional[str] = None, search: Optional[str] = None) -> list[HistoryEntry]:
    """
    Retrieve a user's history, optionally filtered by tool and/or a search term
    (matched against both input and output summaries).
    """
    query = "SELECT id, tool_name, input_summary, output_summary, created_at FROM history WHERE username = ?"
    params: list = [username]

    if tool_name:
        query += " AND tool_name = ?"
        params.append(tool_name)

    if search:
        query += " AND (input_summary LIKE ? OR output_summary LIKE ?)"
        like_term = f"%{search}%"
        params.extend([like_term, like_term])

    query += " ORDER BY created_at DESC"

    with _get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [
        HistoryEntry(
            id=r["id"],
            tool_name=r["tool_name"],
            input_summary=r["input_summary"],
            output_summary=r["output_summary"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


def delete_history_entry(entry_id: int, username: str) -> None:
    """Delete one history entry -- scoped to username so users can only delete their own."""
    with _get_connection() as conn:
        conn.execute("DELETE FROM history WHERE id = ? AND username = ?", (entry_id, username))