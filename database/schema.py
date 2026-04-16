"""
ALOS — Database Schema
Defines and initialises all SQLite tables.

Tables:
  sessions       — one row per ALOS launch
  conversations  — every message exchanged in every session
  memory         — long-term facts Sandy tells ALOS ("remember that...")
  preferences    — user settings that persist across restarts
  health_log     — health entries (Week 5)
  schedule       — calendar events (Week 5)
"""

import sqlite3
import os


# ── Table definitions ─────────────────────────────────────────────────────────

SCHEMA = """
-- One row per ALOS launch session
CREATE TABLE IF NOT EXISTS sessions (
    id           TEXT    PRIMARY KEY,          -- UUID e.g. "2026-04-04-001"
    started_at   TEXT    NOT NULL,             -- ISO datetime
    ended_at     TEXT,                         -- NULL while session is running
    message_count INTEGER DEFAULT 0,
    label        TEXT                          -- optional user label
);

-- Every message in every session
CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT    NOT NULL,
    timestamp  TEXT    NOT NULL,               -- ISO datetime
    role       TEXT    NOT NULL,               -- 'user' | 'assistant'
    content    TEXT    NOT NULL,
    intent     TEXT,                           -- Week 2 intent label
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

-- Long-term memory: facts Sandy tells ALOS
CREATE TABLE IF NOT EXISTS memory (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    key        TEXT    UNIQUE NOT NULL,        -- e.g. "sandy_birthday"
    value      TEXT    NOT NULL,               -- e.g. "April 5"
    category   TEXT    DEFAULT 'general',      -- general | health | work | personal
    updated_at TEXT    NOT NULL
);

-- User preferences (model, theme, voice, etc.)
CREATE TABLE IF NOT EXISTS preferences (
    key        TEXT    PRIMARY KEY,
    value      TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);

-- Health log (Week 5)
CREATE TABLE IF NOT EXISTS health_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp  TEXT    NOT NULL,
    type       TEXT    NOT NULL,               -- water | meal | mood | sleep | exercise
    value      TEXT    NOT NULL,
    note       TEXT
);

-- Daily tasks / to-do list (Week 5)
CREATE TABLE IF NOT EXISTS tasks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    priority   TEXT    DEFAULT 'medium',          -- high | medium | low
    due_date   TEXT,                              -- YYYY-MM-DD
    done       INTEGER DEFAULT 0,
    created_at TEXT    NOT NULL,
    done_at    TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due_date);

-- Schedule / calendar (Week 5)
CREATE TABLE IF NOT EXISTS schedule (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT    NOT NULL,
    event_datetime TEXT    NOT NULL,           -- ISO datetime
    reminder_mins  INTEGER DEFAULT 30,
    done           INTEGER DEFAULT 0,          -- 0 = pending, 1 = done
    created_at     TEXT    NOT NULL
);

-- Indexes for fast lookups
CREATE INDEX IF NOT EXISTS idx_conv_session   ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conv_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_memory_key     ON memory(key);
CREATE INDEX IF NOT EXISTS idx_schedule_dt    ON schedule(event_datetime);
"""


def get_db_path() -> str:
    """Return absolute path to the SQLite database file."""
    base = os.path.join(os.path.dirname(__file__), '..', 'alos_memory.db')
    return os.path.abspath(base)


def init_db(db_path: str = None) -> sqlite3.Connection:
    """
    Create (or open) the SQLite database and apply the schema.
    Returns an open connection with row_factory set to Row.
    """
    path = db_path or get_db_path()
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")   # better concurrent write performance
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(SCHEMA)
    conn.commit()
    return conn
