"""
ALOS — Schedule Handler
Handles add / view / delete calendar events.

Understands:
  "Schedule a meeting at 3pm tomorrow"
  "Add dentist appointment on Friday at 10am"
  "What do I have today?"       → today only
  "Any events this week?"       → upcoming 7 days
  "Show my schedule"            → all upcoming
  "Delete the 3pm meeting"
"""

import re
from datetime import datetime, timedelta, date
from core.handlers.base_handler import BaseHandler, HandlerResult
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Weekday map ───────────────────────────────────────────────────────────────

_DAYS = {
    "monday":0, "tuesday":1, "wednesday":2, "thursday":3,
    "friday":4, "saturday":5, "sunday":6,
}


def _next_weekday(weekday_idx: int) -> datetime:
    today = datetime.now()
    days_ahead = (weekday_idx - today.weekday()) % 7 or 7
    return today + timedelta(days=days_ahead)


# ── Datetime parser ───────────────────────────────────────────────────────────

def _parse_datetime_simple(text: str) -> datetime | None:
    """
    Parse natural English datetime expressions.
    Priority:
      1. "tomorrow" / "today" + time
      2. Weekday name + time
      3. Time alone → assume today (or tomorrow if passed)
    """
    text_l = text.lower()
    now    = datetime.now()
    hour, minute = None, 0

    # Extract time
    m = re.search(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b', text_l)
    if m:
        hour   = int(m.group(1))
        minute = int(m.group(2) or 0)
        if m.group(3) == "pm" and hour != 12: hour += 12
        if m.group(3) == "am" and hour == 12: hour  = 0
    else:
        m24 = re.search(r'\b(\d{2}):(\d{2})\b', text_l)
        if m24:
            hour, minute = int(m24.group(1)), int(m24.group(2))

    # Determine date base
    base = None
    if "tomorrow" in text_l:
        base = now + timedelta(days=1)
    elif "today" in text_l:
        base = now
    else:
        for day_name, idx in _DAYS.items():
            if re.search(r'\b' + day_name + r'\b', text_l):
                base = _next_weekday(idx)
                break

    if base is None and hour is None:
        return None
    if base is None:
        # Time given without date → assume today, roll to tomorrow if passed
        base = now
        if hour is not None:
            candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now:
                base = now + timedelta(days=1)
        else:
            base = now

    return base.replace(
        hour   = hour   if hour   is not None else 9,
        minute = minute if hour   is not None else 0,
        second = 0, microsecond = 0
    )


# ── Title extractor ───────────────────────────────────────────────────────────

def _extract_title(text: str) -> str:
    """Strip scheduling verbs/prepositions to get a clean event title."""
    # Remove scheduling action words
    text = re.sub(
        r'\b(schedule|add|set|create|book|plan|put|remind me (about)?)\b',
        '', text, flags=re.IGNORECASE
    )
    # Remove articles + prepositions
    text = re.sub(r'\b(a |an |the |me |on |at |for |with )\b', ' ', text, flags=re.IGNORECASE)
    # Remove time expressions
    text = re.sub(r'\d{1,2}(?::\d{2})?\s*(?:am|pm)\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b(\d{2}:\d{2})\b', '', text)
    # Remove date words
    text = re.sub(
        r'\b(today|tomorrow|next week|this week|'
        r'monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
        '', text, flags=re.IGNORECASE
    )
    text = re.sub(r'\s{2,}', ' ', text).strip(" ,.-:")
    return text or "Event"


# ── Handler ───────────────────────────────────────────────────────────────────

class ScheduleHandler(BaseHandler):
    NAME = "schedule"

    # Keywords that mean "show me what's on my calendar"
    _VIEW = [
        "what do i have", "show my schedule", "my schedule", "today's schedule",
        "what's on", "what is on", "list events", "show events", "agenda",
        "any events", "events today", "events tomorrow", "events this week",
        "do i have any events", "do i have anything scheduled",
        "anything scheduled", "anything on my calendar",
        "what events", "show my events", "my events", "show schedule",
        "what's on today", "what is on today", "upcoming events", "my calendar",
        "what's happening today", "what is happening today",
        "anything today", "anything this week",
    ]
    _DELETE = ["delete", "remove", "cancel"]

    def handle(self, user_message: str, intent) -> HandlerResult:
        lower = user_message.lower()

        # ── View schedule ─────────────────────────────────────────────────
        if any(kw in lower for kw in self._VIEW):
            # Determine time scope from the query
            if "this week" in lower or "week" in lower:
                return self._view_window(days=7, label="this week")
            elif "tomorrow" in lower:
                tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
                return self._view_date(tomorrow, label="tomorrow")
            else:
                # Default: today only for "any events today" style queries
                return self._view_date(
                    datetime.now().strftime("%Y-%m-%d"), label="today"
                )

        # ── Delete event ──────────────────────────────────────────────────
        if any(kw in lower for kw in self._DELETE):
            return self._delete_event(user_message)

        # ── Add event ─────────────────────────────────────────────────────
        return self._add_event(user_message)

    # ── Add ───────────────────────────────────────────────────────────────────

    def _add_event(self, text: str) -> HandlerResult:
        dt    = _parse_datetime_simple(text)
        title = self._get_title_from_llm(text) or _extract_title(text)

        if not dt:
            clarify = (
                "When would you like to schedule that? "
                "Try: 'dentist appointment tomorrow at 3pm' or 'meeting on Friday at 10am'."
            )
            return HandlerResult(response=clarify, handler=self.NAME)

        if self.memory:
            self.memory._conn.execute(
                """INSERT INTO schedule (title, event_datetime, reminder_mins, created_at)
                   VALUES (?, ?, 30, ?)""",
                (title, dt.strftime("%Y-%m-%d %H:%M"), datetime.now().isoformat())
            )
            self.memory._conn.commit()

        friendly = dt.strftime("%A, %B %d at %I:%M %p")
        response = f"Scheduled: {title} on {friendly}. I'll remind you 30 minutes before."
        logger.info(f"Event added: {title} at {dt}")
        return HandlerResult(
            response=response,
            handler=self.NAME,
            data=[{"title": title, "datetime": dt.isoformat()}]
        )

    # ── View (date-specific) ──────────────────────────────────────────────────

    def _view_date(self, date_str: str, label: str = "today") -> HandlerResult:
        """Show events for a specific date only."""
        if not self.memory:
            return HandlerResult(response="No database connected.", handler=self.NAME)

        rows = self.memory._conn.execute(
            """SELECT id, title, event_datetime, done
               FROM schedule
               WHERE event_datetime LIKE ? AND done = 0
               ORDER BY event_datetime ASC""",
            (f"{date_str}%",)
        ).fetchall()

        if not rows:
            return HandlerResult(
                response=f"Nothing scheduled for {label}. Your calendar is clear!",
                handler=self.NAME
            )

        items = self._format_rows(rows)
        response = (
            f"You have {len(items)} event{'s' if len(items) != 1 else ''} {label}:\n"
            + "\n".join(f"  • {e['datetime']}  —  {e['title']}" for e in items)
        )
        return HandlerResult(response=response, display_type="list",
                             data=items, handler=self.NAME)

    def _view_window(self, days: int = 7, label: str = "upcoming") -> HandlerResult:
        """Show events in the next N days."""
        if not self.memory:
            return HandlerResult(response="No database connected.", handler=self.NAME)

        today     = datetime.now().strftime("%Y-%m-%d")
        end_date  = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")

        rows = self.memory._conn.execute(
            """SELECT id, title, event_datetime, done
               FROM schedule
               WHERE event_datetime >= ? AND event_datetime < ? AND done = 0
               ORDER BY event_datetime ASC LIMIT 15""",
            (today, end_date + " 23:59")
        ).fetchall()

        if not rows:
            return HandlerResult(
                response=f"No events scheduled for {label}.",
                handler=self.NAME
            )

        items = self._format_rows(rows)
        response = (
            f"You have {len(items)} event{'s' if len(items) != 1 else ''} {label}:\n"
            + "\n".join(f"  • {e['datetime']}  —  {e['title']}" for e in items)
        )
        return HandlerResult(response=response, display_type="list",
                             data=items, handler=self.NAME)

    # ── Delete ────────────────────────────────────────────────────────────────

    def _delete_event(self, text: str) -> HandlerResult:
        if not self.memory:
            return HandlerResult(response="No database connected.", handler=self.NAME)

        words = [
            w for w in re.split(r'\W+', text.lower())
            if len(w) > 3 and w not in (
                "delete","remove","cancel","event","meeting",
                "appointment","schedule","today","tomorrow"
            )
        ]

        if not words:
            return HandlerResult(
                response="Which event would you like to delete? "
                         "Say something like 'delete the dentist appointment'.",
                handler=self.NAME
            )

        for word in words:
            row = self.memory._conn.execute(
                "SELECT id, title FROM schedule "
                "WHERE LOWER(title) LIKE ? AND done = 0 LIMIT 1",
                (f"%{word}%",)
            ).fetchone()
            if row:
                self.memory._conn.execute(
                    "DELETE FROM schedule WHERE id = ?", (row["id"],)
                )
                self.memory._conn.commit()
                return HandlerResult(
                    response=f"Removed: '{row['title']}'.",
                    handler=self.NAME
                )

        return HandlerResult(
            response="Couldn't find a matching event. "
                     "Try 'show my schedule' to see what's listed.",
            handler=self.NAME
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _format_rows(self, rows) -> list[dict]:
        items = []
        for r in rows:
            try:
                dt  = datetime.fromisoformat(r["event_datetime"])
                fmt = dt.strftime("%a %d %b  %I:%M %p")
            except Exception:
                fmt = r["event_datetime"]
            items.append({
                "id":       r["id"],
                "title":    r["title"],
                "datetime": fmt,
                "done":     r["done"],
            })
        return items

    def _get_title_from_llm(self, text: str) -> str | None:
        prompt = (
            "Extract only the event title from this scheduling request. "
            "Return ONLY the title text, nothing else (no quotes, no punctuation, "
            "no explanation).\n"
            f'Request: "{text}"'
        )
        raw = self._ask_llm(prompt)
        if raw and len(raw) < 80 and "\n" not in raw:
            return raw.strip().strip('"\'')
        return None
