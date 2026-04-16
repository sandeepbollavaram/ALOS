"""
ALOS — Reminder Handler
Sets one-off reminders and fires them via a background alert thread.

Understands:
  "Remind me to call mom at 5pm"
  "Remind me in 30 minutes"
  "Ping me at 8am tomorrow"
  "Don't let me forget to submit the report"
  "Show my reminders"
  "Delete the call mom reminder"
"""

import re
import threading
from datetime import datetime, timedelta
from core.handlers.base_handler import BaseHandler, HandlerResult
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Global alert callback ─────────────────────────────────────────────────────
_alert_callback = None


def set_alert_callback(fn):
    """Register the function to call when a reminder fires."""
    global _alert_callback
    _alert_callback = fn


# ── Time parsing ──────────────────────────────────────────────────────────────

def _parse_reminder_time(text: str) -> datetime | None:
    """
    Parse a natural-language time expression into a datetime.
    Returns None if no recognisable time is found.

    Order matters:
      1. "in X minutes/hours"
      2. "tomorrow at Xam/pm"  ← must come BEFORE generic "at X"
      3. "at Xam/pm" today (or rolled to tomorrow if already passed)
      4. "next <weekday>"
    """
    text_l = text.lower()
    now    = datetime.now()

    # 1. "in X minutes / hours"
    m = re.search(r'\bin\s+(\d+)\s*(minute|min|hour|hr)s?\b', text_l)
    if m:
        val  = int(m.group(1))
        unit = m.group(2)
        delta = timedelta(hours=val) if unit.startswith(("hour","hr")) else timedelta(minutes=val)
        return now + delta

    # 2. "tomorrow at X" — checked BEFORE generic "at X" to avoid today/tomorrow confusion
    if "tomorrow" in text_l:
        m = re.search(r'\bat?\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b', text_l)
        if m:
            hour   = int(m.group(1))
            minute = int(m.group(2) or 0)
            ampm   = m.group(3)
            if ampm == "pm" and hour != 12: hour += 12
            if ampm == "am" and hour == 12: hour  = 0
            base = now + timedelta(days=1)
            return base.replace(hour=hour, minute=minute, second=0, microsecond=0)
        # "tomorrow" with no time → default 9am tomorrow
        return (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)

    # 3. "at X" — today; roll to tomorrow if time has already passed
    m = re.search(r'\bat\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b', text_l)
    if m:
        hour   = int(m.group(1))
        minute = int(m.group(2) or 0)
        ampm   = m.group(3)
        if ampm == "pm" and hour != 12: hour += 12
        if ampm == "am" and hour == 12: hour  = 0
        dt = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if dt <= now:
            dt += timedelta(days=1)
        return dt

    # 4. "next <weekday>"
    _DAYS = {"monday":0,"tuesday":1,"wednesday":2,"thursday":3,
             "friday":4,"saturday":5,"sunday":6}
    for day_name, idx in _DAYS.items():
        if day_name in text_l:
            days_ahead = (idx - now.weekday()) % 7 or 7
            base = now + timedelta(days=days_ahead)
            return base.replace(hour=9, minute=0, second=0, microsecond=0)

    return None


def _extract_reminder_label(text: str) -> str:
    """Extract what to remind about, stripping time + verb prefixes."""
    # Strip time expressions
    text = re.sub(r'\bin\s+\d+\s*(minute|min|hour|hr)s?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bat\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b',    '', text, flags=re.IGNORECASE)
    text = re.sub(r'\btomorrow\b',                                   '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bnext\s+\w+day\b',                             '', text, flags=re.IGNORECASE)
    # Strip reminder verbs
    text = re.sub(
        r'\b(remind me (to|about|that)?|don.t let me forget (to)?|'
        r'ping me( (to|about))?|alert me( (to|about))?|'
        r'notify me( (to|about))?|set a reminder (to|for|about)?)\b',
        '', text, flags=re.IGNORECASE
    )
    text = re.sub(r'\s{2,}', ' ', text).strip(" ,.-")
    return text if len(text) > 2 else "reminder"


def _friendly_when(dt: datetime) -> str:
    """Human-readable countdown string."""
    diff = dt - datetime.now()
    mins = int(diff.total_seconds() / 60)
    if mins < 1:    return "right now"
    if mins < 60:   return f"in {mins} minute{'s' if mins != 1 else ''}"
    if mins < 1440: return f"in {mins // 60}h {mins % 60}m"
    return f"on {dt.strftime('%A at %I:%M %p')}"


# ── Reminder background service ───────────────────────────────────────────────

class ReminderService:
    """
    Background daemon that checks pending reminders every 30 seconds
    and fires the alert callback when one is due.
    """

    def __init__(self, memory=None):
        self.memory  = memory
        self._stop   = threading.Event()
        self._thread = threading.Thread(
            target=self._loop, daemon=True, name="ALOS-Reminders"
        )

    def start(self):
        self._thread.start()
        logger.info("ALOS ReminderService started.")

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.wait(30):
            self._fire_due()

    def _fire_due(self):
        if not self.memory:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            rows = self.memory._conn.execute(
                """SELECT id, title FROM schedule
                   WHERE event_datetime <= ? AND done = 0 AND reminder_mins >= 0""",
                (now,)
            ).fetchall()
            for row in rows:
                self.memory._conn.execute(
                    "UPDATE schedule SET done = 1 WHERE id = ?", (row["id"],)
                )
                self.memory._conn.commit()
                msg = f"Reminder: {row['title']}"
                logger.info(f"ALOS reminder fired: {msg}")
                if _alert_callback:
                    try:
                        _alert_callback(msg)
                    except Exception as e:
                        logger.error(f"Alert callback error: {e}")
        except Exception as e:
            logger.error(f"ReminderService loop error: {e}")


# ── Handler ───────────────────────────────────────────────────────────────────

class ReminderHandler(BaseHandler):
    NAME = "reminder"

    _VIEW_KW   = ["my reminders", "show reminders", "list reminders",
                  "what reminders", "pending reminders", "active reminders"]
    _DELETE_KW = ["delete reminder", "cancel reminder", "remove reminder",
                  "delete the", "cancel the", "remove the"]

    def handle(self, user_message: str, intent) -> HandlerResult:
        lower = user_message.lower()

        # ── View pending reminders ────────────────────────────────────────
        if any(kw in lower for kw in self._VIEW_KW):
            return self._view_reminders()

        # ── Delete a reminder ─────────────────────────────────────────────
        if any(kw in lower for kw in self._DELETE_KW):
            return self._delete_reminder(user_message)

        # ── Set a new reminder ────────────────────────────────────────────
        dt    = _parse_reminder_time(user_message)
        label = _extract_reminder_label(user_message)

        if not dt:
            # No time found — ask for clarification
            fallback = (
                "When would you like me to remind you? "
                "Try: 'in 30 minutes', 'at 5pm', or 'tomorrow at 9am'."
            )
            return HandlerResult(response=fallback, handler=self.NAME)

        # Save to schedule table (reminder_mins = 0 means fire exactly on time)
        if self.memory:
            self.memory._conn.execute(
                """INSERT INTO schedule (title, event_datetime, reminder_mins, created_at)
                   VALUES (?, ?, 0, ?)""",
                (label, dt.strftime("%Y-%m-%d %H:%M"), datetime.now().isoformat())
            )
            self.memory._conn.commit()

        when_str = _friendly_when(dt)
        response = f"Got it! I'll remind you to '{label}' {when_str}."
        return HandlerResult(
            response=response,
            handler=self.NAME,
            data=[{"label": label, "datetime": dt.isoformat(), "when": when_str}]
        )

    # ── View ──────────────────────────────────────────────────────────────────

    def _view_reminders(self) -> HandlerResult:
        if not self.memory:
            return HandlerResult(response="No database connected.", handler=self.NAME)

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        rows = self.memory._conn.execute(
            """SELECT id, title, event_datetime FROM schedule
               WHERE event_datetime > ? AND done = 0 AND reminder_mins = 0
               ORDER BY event_datetime ASC LIMIT 10""",
            (now,)
        ).fetchall()

        if not rows:
            return HandlerResult(
                response="No active reminders. Set one: 'Remind me to call mom at 5pm'.",
                handler=self.NAME
            )

        lines = []
        for r in rows:
            try:
                dt  = datetime.fromisoformat(r["event_datetime"])
                fmt = dt.strftime("%a %d %b  %I:%M %p")
                countdown = _friendly_when(dt)
            except Exception:
                fmt = r["event_datetime"]
                countdown = ""
            lines.append(f"  • {fmt}  —  {r['title']}  ({countdown})")

        response = f"Your reminders ({len(rows)}):\n" + "\n".join(lines)
        return HandlerResult(
            response=response,
            display_type="list",
            data=[dict(r) for r in rows],
            handler=self.NAME
        )

    # ── Delete ────────────────────────────────────────────────────────────────

    def _delete_reminder(self, text: str) -> HandlerResult:
        if not self.memory:
            return HandlerResult(response="No database connected.", handler=self.NAME)

        # Extract search fragment — strip delete verb
        frag = re.sub(
            r'\b(delete|cancel|remove)\s+(reminder|the)?\b', '',
            text, flags=re.IGNORECASE
        ).strip()

        if not frag:
            return self._view_reminders()   # show list if no fragment given

        row = self.memory._conn.execute(
            """SELECT id, title FROM schedule
               WHERE LOWER(title) LIKE ? AND done = 0 AND reminder_mins = 0 LIMIT 1""",
            (f"%{frag.lower()}%",)
        ).fetchone()

        if not row:
            return HandlerResult(
                response=f"No active reminder matching '{frag}'. Use 'show reminders' to see all.",
                handler=self.NAME
            )

        self.memory._conn.execute("DELETE FROM schedule WHERE id = ?", (row["id"],))
        self.memory._conn.commit()
        return HandlerResult(
            response=f"Cancelled reminder: '{row['title']}'.",
            handler=self.NAME
        )
