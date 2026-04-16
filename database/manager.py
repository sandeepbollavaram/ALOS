"""
ALOS — Memory Manager
Persistent storage for conversations, facts, and preferences.

Every ALOS session is saved to SQLite.
On next launch, ALOS loads the last session and continues from where it left off.

Usage:
    mem = MemoryManager()
    mem.new_session()

    mem.save_message("user", "hello ALOS")
    mem.save_message("assistant", "Hello Sandy!")

    history = mem.get_last_session_history()
    sessions = mem.list_sessions()

    mem.remember("sandy_birthday", "April 5", category="personal")
    print(mem.recall("sandy_birthday"))  # "April 5"
"""

import sqlite3
import uuid
import threading
from datetime import datetime
from typing import Optional
from database.schema import init_db, get_db_path
from utils.logger import get_logger

logger = get_logger(__name__)


def _now() -> str:
    return datetime.now().isoformat(sep=' ', timespec='seconds')


class MemoryManager:
    """
    Manages all persistent ALOS memory in SQLite.
    Thread-safe. One instance shared across the whole session.
    """

    def __init__(self, db_path: str = None):
        self._db_path    = db_path or get_db_path()
        self._conn       = init_db(self._db_path)
        self._lock       = threading.Lock()
        self.session_id: Optional[str] = None
        logger.info(f"ALOS MemoryManager ready — db: {self._db_path}")

    # ── Session management ────────────────────────────────────────────────────

    def new_session(self) -> str:
        """
        Start a new session. Call once at ALOS startup.
        Returns the new session_id.
        """
        self.session_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
        with self._lock:
            self._conn.execute(
                "INSERT INTO sessions (id, started_at) VALUES (?, ?)",
                (self.session_id, _now())
            )
            self._conn.commit()
        logger.info(f"ALOS new session: {self.session_id}")
        return self.session_id

    def end_session(self) -> None:
        """Mark the current session as ended. Call on ALOS shutdown."""
        if not self.session_id:
            return
        with self._lock:
            self._conn.execute(
                "UPDATE sessions SET ended_at = ? WHERE id = ?",
                (_now(), self.session_id)
            )
            self._conn.commit()
        logger.info(f"ALOS session ended: {self.session_id}")

    def get_last_session_id(self) -> Optional[str]:
        """Return the most recently completed session id (not the current one)."""
        row = self._conn.execute(
            "SELECT id FROM sessions WHERE id != ? ORDER BY started_at DESC LIMIT 1",
            (self.session_id or "",)
        ).fetchone()
        return row["id"] if row else None

    def list_sessions(self, limit: int = 10) -> list[dict]:
        """Return the most recent sessions (newest first)."""
        rows = self._conn.execute(
            """SELECT id, started_at, ended_at, message_count, label
               FROM sessions
               ORDER BY started_at DESC
               LIMIT ?""",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Conversation messages ─────────────────────────────────────────────────

    def save_message(self, role: str, content: str, intent: str = None) -> None:
        """
        Save one message to the conversations table.
        Also increments the session's message_count.
        """
        if not self.session_id:
            logger.warning("save_message called before new_session() — message not saved.")
            return
        with self._lock:
            self._conn.execute(
                """INSERT INTO conversations (session_id, timestamp, role, content, intent)
                   VALUES (?, ?, ?, ?, ?)""",
                (self.session_id, _now(), role, content, intent)
            )
            self._conn.execute(
                "UPDATE sessions SET message_count = message_count + 1 WHERE id = ?",
                (self.session_id,)
            )
            self._conn.commit()

    def get_session_history(self, session_id: str, limit: int = 100) -> list[dict]:
        """Return all messages for a specific session."""
        rows = self._conn.execute(
            """SELECT role, content, intent, timestamp
               FROM conversations
               WHERE session_id = ?
               ORDER BY id ASC
               LIMIT ?""",
            (session_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_last_session_history(self, limit: int = 40) -> list[dict]:
        """
        Return messages from the most recent previous session.
        This is what gets loaded into the engine on startup (the --resume effect).
        """
        last_id = self.get_last_session_id()
        if not last_id:
            return []
        return self.get_session_history(last_id, limit=limit)

    def get_recent_messages(self, n: int = 20) -> list[dict]:
        """Return the last N messages across ALL sessions (for context)."""
        rows = self._conn.execute(
            """SELECT role, content, intent, timestamp, session_id
               FROM conversations
               ORDER BY id DESC
               LIMIT ?""",
            (n,)
        ).fetchall()
        return list(reversed([dict(r) for r in rows]))

    def get_session_info(self, session_id: str) -> Optional[dict]:
        """Return session metadata row."""
        row = self._conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None

    # ── Long-term memory (facts) ──────────────────────────────────────────────

    def remember(self, key: str, value: str, category: str = "general") -> None:
        """
        Store a named fact. Overwrites if key already exists.
        Example: mem.remember("sandy_birthday", "April 5", "personal")
        """
        with self._lock:
            self._conn.execute(
                """INSERT INTO memory (key, value, category, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET
                       value=excluded.value,
                       category=excluded.category,
                       updated_at=excluded.updated_at""",
                (key.lower().strip(), value, category, _now())
            )
            self._conn.commit()
        logger.info(f"ALOS remembered: {key} = {value}")

    def recall(self, key: str) -> Optional[str]:
        """Retrieve a stored fact by key. Returns None if not found."""
        row = self._conn.execute(
            "SELECT value FROM memory WHERE key = ?",
            (key.lower().strip(),)
        ).fetchone()
        return row["value"] if row else None

    def list_memories(self, category: str = None) -> list[dict]:
        """List all stored facts, optionally filtered by category."""
        if category:
            rows = self._conn.execute(
                "SELECT key, value, category, updated_at FROM memory WHERE category = ? ORDER BY key",
                (category,)
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT key, value, category, updated_at FROM memory ORDER BY key"
            ).fetchall()
        return [dict(r) for r in rows]

    def forget(self, key: str) -> bool:
        """Delete a stored fact. Returns True if it existed."""
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM memory WHERE key = ?", (key.lower().strip(),)
            )
            self._conn.commit()
        return cur.rowcount > 0

    # ── Preferences ───────────────────────────────────────────────────────────

    def set_preference(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                """INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                (key, value, _now())
            )
            self._conn.commit()

    def get_preference(self, key: str, default: str = None) -> Optional[str]:
        row = self._conn.execute(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    # ── Stats ─────────────────────────────────────────────────────────────────

    def stats(self) -> dict:
        """Return a summary of what's stored in memory."""
        total_sessions = self._conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        total_messages = self._conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        total_facts    = self._conn.execute("SELECT COUNT(*) FROM memory").fetchone()[0]
        first_session  = self._conn.execute(
            "SELECT started_at FROM sessions ORDER BY started_at ASC LIMIT 1"
        ).fetchone()
        return {
            "total_sessions" : total_sessions,
            "total_messages" : total_messages,
            "total_facts"    : total_facts,
            "first_session"  : first_session[0] if first_session else None,
        }

    def close(self) -> None:
        self.end_session()
        self._conn.close()
