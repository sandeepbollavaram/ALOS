"""
ALOS — Day Planner
Manages daily tasks, morning briefings, proactive health check-ins,
and end-of-day summaries.

Usage:
    planner = DayPlanner(memory=mem, engine=engine)
    planner.start()                    # starts background health check-in thread

    print(planner.morning_briefing())  # spoken at startup
    planner.add_task("Finish report", priority="high")
    planner.complete_task("Finish report")
    print(planner.suggest_next())
    print(planner.end_of_day_summary())
"""

import re
import threading
from datetime import datetime, date, timedelta
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Priority ordering ─────────────────────────────────────────────────────────
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# ── Health check-in schedule (minute offsets from last check-in) ──────────────
_CHECKIN_INTERVALS = {
    "water"  : 60,    # remind to drink water every 60 minutes
    "stretch": 90,    # remind to stretch every 90 minutes
    "posture": 45,    # posture reminder every 45 minutes
}

_CHECKIN_MESSAGES = {
    "water"  : "Time to drink a glass of water! Staying hydrated keeps you focused.",
    "stretch": "You've been at it for a while — take 2 minutes to stretch.",
    "posture": "Quick posture check: sit up straight, relax your shoulders.",
}


class DayPlanner:
    """
    ALOS Day Planner — tracks today's tasks, gives briefings, and
    proactively checks in on Sandy's health throughout the day.
    """

    def __init__(self, memory=None, engine=None, alert_callback=None):
        self.memory         = memory
        self.engine         = engine
        self.alert_callback = alert_callback   # fn(msg) called for proactive alerts
        self._stop          = threading.Event()
        self._thread        = None
        self._last_checkin  = {k: datetime.now() for k in _CHECKIN_INTERVALS}

        # Ensure tasks table exists (schema may already have it)
        if memory:
            try:
                memory._conn.executescript("""
                    CREATE TABLE IF NOT EXISTS tasks (
                        id         INTEGER PRIMARY KEY AUTOINCREMENT,
                        title      TEXT    NOT NULL,
                        priority   TEXT    DEFAULT 'medium',
                        due_date   TEXT,
                        done       INTEGER DEFAULT 0,
                        created_at TEXT    NOT NULL,
                        done_at    TEXT
                    );
                """)
                memory._conn.commit()
            except Exception:
                pass

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the background health check-in thread."""
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._checkin_loop, daemon=True, name="ALOS-HealthCheckin"
        )
        self._thread.start()
        logger.info("ALOS DayPlanner started — health check-ins active.")

    def stop(self) -> None:
        self._stop.set()

    # ── Morning briefing ──────────────────────────────────────────────────────

    def morning_briefing(self) -> str:
        """
        Build the morning briefing text:
          - Greeting with date
          - Today's schedule
          - Today's tasks (by priority)
          - Health tip of the day
        """
        today     = date.today()
        day_str   = today.strftime("%A, %B %d")
        lines     = [f"Good morning Sandy! Today is {day_str}."]

        # Schedule events today
        events = self._get_todays_events()
        if events:
            lines.append(f"\nYou have {len(events)} event(s) today:")
            for e in events:
                try:
                    t = datetime.fromisoformat(e["event_datetime"]).strftime("%I:%M %p")
                except Exception:
                    t = e["event_datetime"]
                lines.append(f"  • {t}  —  {e['title']}")
        else:
            lines.append("\nNo events scheduled today.")

        # Tasks for today
        tasks = self.get_tasks(due_date=str(today), include_done=False)
        if tasks:
            lines.append(f"\nYou have {len(tasks)} task(s) to complete:")
            for t in tasks:
                priority_badge = {"high": "[!]", "medium": "[ ]", "low": "[-]"}.get(t["priority"], "[ ]")
                lines.append(f"  {priority_badge} {t['title']}")
        else:
            lines.append("\nNo tasks for today. Use 'add task' to plan your day.")

        # Health tip
        tip = self._daily_health_tip()
        lines.append(f"\nHealth tip: {tip}")

        return "\n".join(lines)

    # ── Task management ───────────────────────────────────────────────────────

    def add_task(self, title: str, priority: str = "medium", due_date: str = None) -> dict:
        """Add a task. Returns the created task dict."""
        if not title.strip():
            return {}
        priority  = priority.lower() if priority in ("high", "medium", "low") else "medium"
        due_date  = due_date or str(date.today())

        if self.memory:
            cur = self.memory._conn.execute(
                "INSERT INTO tasks (title, priority, due_date, created_at) VALUES (?, ?, ?, ?)",
                (title.strip(), priority, due_date, datetime.now().isoformat())
            )
            self.memory._conn.commit()
            task_id = cur.lastrowid
            logger.info(f"Task added [{priority}]: {title}")
            return {"id": task_id, "title": title, "priority": priority, "due_date": due_date}
        return {"title": title, "priority": priority, "due_date": due_date}

    def complete_task(self, title_fragment: str) -> str:
        """Mark a task as done by title (partial match). Returns status message."""
        if not self.memory:
            return "No database connected."
        row = self.memory._conn.execute(
            "SELECT id, title FROM tasks WHERE LOWER(title) LIKE ? AND done=0 LIMIT 1",
            (f"%{title_fragment.lower()}%",)
        ).fetchone()
        if not row:
            return f"No pending task matching '{title_fragment}'."
        self.memory._conn.execute(
            "UPDATE tasks SET done=1, done_at=? WHERE id=?",
            (datetime.now().isoformat(), row["id"])
        )
        self.memory._conn.commit()
        logger.info(f"Task completed: {row['title']}")
        return f"Done! Marked '{row['title']}' as complete."

    def get_tasks(self, due_date: str = None, include_done: bool = False) -> list[dict]:
        """Return tasks, optionally filtered by date and done status."""
        if not self.memory:
            return []
        due_date = due_date or str(date.today())
        if include_done:
            rows = self.memory._conn.execute(
                "SELECT * FROM tasks WHERE due_date=? ORDER BY priority ASC, id ASC",
                (due_date,)
            ).fetchall()
        else:
            rows = self.memory._conn.execute(
                "SELECT * FROM tasks WHERE due_date=? AND done=0 ORDER BY priority ASC, id ASC",
                (due_date,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_all_pending(self) -> list[dict]:
        """Return all pending tasks across all dates."""
        if not self.memory:
            return []
        rows = self.memory._conn.execute(
            "SELECT * FROM tasks WHERE done=0 ORDER BY due_date ASC, priority ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_task(self, title_fragment: str) -> str:
        """Delete a task by partial title match."""
        if not self.memory:
            return "No database connected."
        row = self.memory._conn.execute(
            "SELECT id, title FROM tasks WHERE LOWER(title) LIKE ? LIMIT 1",
            (f"%{title_fragment.lower()}%",)
        ).fetchone()
        if not row:
            return f"No task matching '{title_fragment}'."
        self.memory._conn.execute("DELETE FROM tasks WHERE id=?", (row["id"],))
        self.memory._conn.commit()
        return f"Deleted task: '{row['title']}'."

    # ── Suggest next ──────────────────────────────────────────────────────────

    def suggest_next(self) -> str:
        """Recommend what Sandy should work on next."""
        tasks = self.get_all_pending()
        if not tasks:
            return "All tasks done! Enjoy your free time, Sandy."

        # Sort: high priority first, then by due_date
        tasks.sort(key=lambda t: (
            _PRIORITY_ORDER.get(t.get("priority", "medium"), 1),
            t.get("due_date") or "9999"
        ))

        top = tasks[0]
        others = len(tasks) - 1
        badge = {"high": "high priority", "medium": "normal priority", "low": "low priority"}.get(
            top.get("priority", "medium"), "")
        msg = f"Focus on: '{top['title']}' ({badge})."
        if others:
            msg += f" You have {others} more task(s) after this."
        return msg

    # ── End of day summary ────────────────────────────────────────────────────

    def end_of_day_summary(self) -> str:
        """What was accomplished today and what's left."""
        today     = str(date.today())
        done      = self.get_tasks(today, include_done=True)
        done_list = [t for t in done if t.get("done")]
        pending   = [t for t in done if not t.get("done")]

        lines = ["End of day summary:"]
        if done_list:
            lines.append(f"\n  Completed ({len(done_list)}):")
            for t in done_list:
                lines.append(f"    [x] {t['title']}")
        else:
            lines.append("\n  No tasks completed today.")

        if pending:
            lines.append(f"\n  Still pending ({len(pending)}):")
            for t in pending:
                lines.append(f"    [ ] {t['title']}  [{t.get('priority','medium')}]")
        else:
            lines.append("\n  All tasks completed! Great work today.")

        # Health summary
        if self.memory:
            health_rows = self.memory._conn.execute(
                "SELECT type, COUNT(*) as cnt FROM health_log WHERE timestamp >= ? GROUP BY type",
                (today,)
            ).fetchall()
            if health_rows:
                lines.append("\n  Health today:")
                for r in health_rows:
                    lines.append(f"    • {r['type']}: {r['cnt']} entr(ies)")

        return "\n".join(lines)

    # ── Background health check-in loop ──────────────────────────────────────

    def _checkin_loop(self) -> None:
        """Checks every minute whether a health check-in is due."""
        while not self._stop.wait(60):
            now = datetime.now()
            for checkin_type, interval_mins in _CHECKIN_INTERVALS.items():
                last = self._last_checkin[checkin_type]
                elapsed = (now - last).total_seconds() / 60
                if elapsed >= interval_mins:
                    self._last_checkin[checkin_type] = now
                    msg = _CHECKIN_MESSAGES[checkin_type]
                    logger.info(f"Health check-in: {checkin_type}")
                    if self.alert_callback:
                        try:
                            self.alert_callback(msg)
                        except Exception as e:
                            logger.error(f"Check-in callback error: {e}")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_todays_events(self) -> list[dict]:
        if not self.memory:
            return []
        today = str(date.today())
        rows = self.memory._conn.execute(
            """SELECT title, event_datetime FROM schedule
               WHERE event_datetime LIKE ? AND done=0 ORDER BY event_datetime ASC""",
            (f"{today}%",)
        ).fetchall()
        return [dict(r) for r in rows]

    def _daily_health_tip(self) -> str:
        tips = [
            "Drink a glass of water first thing in the morning.",
            "Take a 5-minute walk every hour to stay energised.",
            "Deep breathing for 2 minutes reduces stress instantly.",
            "Eat a protein-rich breakfast to stay focused all morning.",
            "Stretch your neck and shoulders every 45 minutes.",
            "Keep a consistent sleep schedule — even on weekends.",
            "Avoid screens for 30 minutes before bed for better sleep.",
        ]
        idx = date.today().toordinal() % len(tips)
        return tips[idx]
