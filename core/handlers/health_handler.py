"""
ALOS — Health Handler
Logs and responds to health-related messages.

Understands:
  "I drank 2 glasses of water"
  "Had lunch — pasta and salad"
  "I slept 7 hours last night"
  "My mood is great today"
  "I did 30 minutes of exercise"
  "I feel tired / overwhelmed / focused"
  "Show my health log"
"""

import re
from datetime import datetime
from core.handlers.base_handler import BaseHandler, HandlerResult
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Type detection ─────────────────────────────────────────────────────────────

_TYPE_KEYWORDS = {
    "water"   : ["water", "drink", "drank", "hydrat", "glass", "bottle"],
    "meal"    : ["eat", "ate", "had lunch", "had dinner", "had breakfast",
                 "meal", "food", "lunch", "dinner", "breakfast", "snack"],
    "sleep"   : ["sleep", "slept", "nap", "rest", "hours of sleep", "went to bed"],
    "mood"    : ["mood", "feel", "feeling", "happy", "sad", "stress", "anxious",
                 "great", "tired", "exhausted", "energetic", "motivated",
                 "overwhelmed", "frustrated", "foggy", "focused", "energized",
                 "irritable", "nervous", "bored"],
    "exercise": ["exercise", "workout", "walk", "run", "gym", "yoga", "stretch",
                 "jog", "cycling", "minutes of", "steps"],
}

_TIPS = {
    "water"   : "Staying hydrated is great! Aim for 8 glasses a day.",
    "meal"    : "Good nutrition fuels your focus. Keep it balanced!",
    "sleep"   : "Consistent sleep improves memory and mood. Aim for 7-9 hours.",
    "mood"    : "Acknowledging your feelings is the first step to managing them.",
    "exercise": "Movement boosts energy and reduces stress. Keep it up!",
}

_FEELING_RESPONSES = {
    "tired"      : "You've been working hard. Consider a short break, drink some water, and stretch for 5 minutes.",
    "headache"   : "Try drinking water, stepping away from the screen, and resting your eyes for a few minutes.",
    "stressed"   : "Take a deep breath. Break your tasks into small steps — you've got this.",
    "sick"       : "Rest is the best medicine. Stay hydrated and take it easy today.",
    "great"      : "Fantastic! Ride that energy — it's a great time to tackle your most important task.",
    "happy"      : "That's wonderful! Keep that positive energy going.",
    "anxious"    : "Try the 4-7-8 breathing technique: breathe in 4s, hold 7s, out 8s. It really helps.",
    "exhausted"  : "Your body is asking for rest. Even a 20-minute nap can restore focus significantly.",
    "motivated"  : "Use that momentum! Start with your biggest task while energy is high.",
    "overwhelmed": "One thing at a time. Write everything on your mind down, pick the most important, and focus only on that.",
    "frustrated" : "Take a moment to step back. Sometimes a short walk or coffee break is all it takes to reset.",
    "foggy"      : "Brain fog often signals low hydration or sleep debt. Drink some water and take a few deep breaths.",
    "focused"    : "You're in the zone! Protect that focus — silence notifications and keep going.",
    "energized"  : "Great energy! This is prime time to tackle your hardest task — use it wisely.",
    "irritable"  : "Irritability often signals hunger, fatigue, or stress. Try a snack, water, or a 5-minute break.",
    "nervous"    : "Nerves are normal. Try slow deep breaths — inhale 4 counts, exhale 6. You've got this.",
    "bored"      : "Boredom can spark creativity. Try switching tasks or taking a short walk to reset your focus.",
}


def _detect_type(text: str) -> str:
    """Identify the health category using word-boundary matching."""
    text_l = text.lower()
    for htype, kws in _TYPE_KEYWORDS.items():
        for kw in kws:
            if re.search(r'\b' + re.escape(kw) + r'\b', text_l):
                return htype
    return "general"


def _extract_value(text: str, htype: str) -> str:
    """Try to pull a numeric or descriptive value from the text."""
    # Numeric quantity (e.g., "7 hours", "2 glasses", "30 minutes")
    m = re.search(r'(\d+\.?\d*)\s*(glass|bottle|hour|minute|step|km|kg|lb|cal)', text, re.IGNORECASE)
    if m:
        return f"{m.group(1)} {m.group(2)}s"

    # Mood adjective — word boundaries to avoid partial matches
    for feeling in _FEELING_RESPONSES:
        if re.search(r'\b' + re.escape(feeling) + r'\b', text.lower()):
            return feeling

    # Fallback: last 40 chars of the message
    return text.strip()[-40:]


def _check_feeling(text: str) -> str | None:
    """Return a targeted tip if Sandy expresses a feeling. Uses word boundaries."""
    text_l = text.lower()
    for feeling, tip in _FEELING_RESPONSES.items():
        if re.search(r'\b' + re.escape(feeling) + r'\b', text_l):
            return tip
    return None


# ── Handler ───────────────────────────────────────────────────────────────────

class HealthHandler(BaseHandler):
    NAME = "health"

    _VIEW_KW = ["show health", "health log", "my health", "how am i doing", "health summary"]

    def handle(self, user_message: str, intent) -> HandlerResult:
        lower = user_message.lower()

        # ── View log ──────────────────────────────────────────────────────
        if any(kw in lower for kw in self._VIEW_KW):
            return self._view_log()

        # ── Detect feeling, type, and value ──────────────────────────────
        feeling_tip = _check_feeling(lower)
        htype       = _detect_type(lower)
        value       = _extract_value(user_message, htype)

        # A feeling was detected but type came back "general" → log as "mood"
        if feeling_tip and htype == "general":
            htype = "mood"
            value = _extract_value(user_message, "mood")

        # ── Log to DB ─────────────────────────────────────────────────────
        if self.memory and htype != "general":
            try:
                self.memory._conn.execute(
                    "INSERT INTO health_log (timestamp, type, value, note) VALUES (?, ?, ?, ?)",
                    (datetime.now().isoformat(), htype, value, user_message[:200])
                )
                self.memory._conn.commit()
                logger.info(f"Health logged: {htype} = {value}")
            except Exception as e:
                logger.error(f"Health log error: {e}")

        # ── Build response ────────────────────────────────────────────────
        if feeling_tip:
            response = feeling_tip
        elif htype != "general":
            tip      = _TIPS.get(htype, "")
            response = f"Logged your {htype}: {value}. {tip}"
        else:
            # Unknown health topic — let LLM answer
            response = self.engine.chat(user_message) if self.engine else \
                "Tell me more about how you're feeling."

        return HandlerResult(
            response=response,
            handler=self.NAME,
            data=[{"type": htype, "value": value}] if htype != "general" else []
        )

    # ── View ──────────────────────────────────────────────────────────────────

    def _view_log(self) -> HandlerResult:
        if not self.memory:
            return HandlerResult(response="No health data yet.", handler=self.NAME)

        rows = self.memory._conn.execute(
            """SELECT timestamp, type, value FROM health_log
               ORDER BY timestamp DESC LIMIT 10"""
        ).fetchall()

        if not rows:
            return HandlerResult(
                response="No health entries logged yet. Tell me things like 'I drank water' or 'I slept 7 hours'.",
                handler=self.NAME
            )

        data  = [{"timestamp": r["timestamp"][:16], "type": r["type"], "value": r["value"]}
                 for r in rows]
        lines = "\n".join(f"  • {d['timestamp']}  {d['type']:10s}  {d['value']}" for d in data)
        return HandlerResult(
            response=f"Recent health log:\n{lines}",
            display_type="list",
            data=data,
            handler=self.NAME
        )
