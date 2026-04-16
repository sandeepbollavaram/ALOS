"""
ALOS — Intent Detector
Classifies every user message into one of 7 intent categories.

Strategy:
  1. Keyword matching  → fast, deterministic, high confidence
  2. LLM fallback      → for ambiguous inputs (calls Ollama once with a focused prompt)

Intent categories:
  chat            — general conversation, questions, chitchat
  schedule        — add/view/delete calendar events or appointments
  reminder        — set a one-off reminder at a specific time
  health          — log or ask about health, water, food, sleep, exercise
  system_command  — ALOS control commands (clear history, switch model, etc.)
  smart_home      — control lights, fan, AC, relay, home devices
  code            — programming help, debug, explain code, write scripts
  planner         — task management, morning briefing, end-of-day summary

Usage:
    detector = IntentDetector(engine)
    result = detector.detect("remind me to call mom at 5pm")
    print(result.intent)       # "reminder"
    print(result.confidence)   # "high"
"""

import re
from dataclasses import dataclass, field
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


# ── Intent result ─────────────────────────────────────────────────────────────

@dataclass
class IntentResult:
    intent: str                          # one of the 7 categories
    confidence: str                      # "high" | "medium" | "low"
    matched_keywords: list[str] = field(default_factory=list)
    raw_input: str = ""

    def __str__(self) -> str:
        kw = ", ".join(self.matched_keywords) if self.matched_keywords else "none"
        return f"[{self.intent}] ({self.confidence}) — keywords: {kw}"


# ── Keyword rules ─────────────────────────────────────────────────────────────
# Each entry: (intent, confidence_if_matched, [keywords])
# Rules are checked IN ORDER — first match wins for high-confidence hits.

KEYWORD_RULES: list[tuple[str, str, list[str]]] = [

    # ── system_command ── (check early; very specific phrases)
    ("system_command", "high", [
        "clear history", "forget everything", "start over", "wipe memory",
        "switch model", "/model", "/status", "/help", "/clear", "/models",
        "/intent", "restart", "shut down", "go offline", "turn off alos",
    ]),

    # ── smart_home ──
    ("smart_home", "high", [
        "turn on the light", "turn off the light", "lights on", "lights off",
        "switch on", "switch off", "turn on fan", "turn off fan",
        "air conditioning", "ac on", "ac off", "thermostat",
        "relay", "smart home", "home automation",
        "dim the lights", "brighten the lights",
    ]),
    ("smart_home", "medium", [
        "light", "lights", "lamp", "fan", "heater", "plug", "socket",
    ]),

    # ── reminder ── (before schedule — "remind me at 5pm" is reminder, not schedule)
    ("reminder", "high", [
        "remind me", "reminder", "set a reminder", "alert me",
        "notify me", "don't let me forget", "ping me",
        "remind me at", "remind me in", "remind me to",
        "my reminders", "show reminders", "list reminders",
        "what reminders", "pending reminders", "active reminders",
        "delete reminder", "cancel reminder", "remove reminder",
    ]),

    # ── schedule ──
    ("schedule", "high", [
        "schedule", "add to calendar", "calendar", "appointment",
        "book a meeting", "set a meeting", "reschedule", "cancel meeting",
        "what's on my calendar", "what do i have today", "today's plan",
        "tomorrow's plan", "my agenda", "weekly plan",
        "any events", "events today", "events tomorrow",
        "do i have any events", "do i have anything scheduled",
        "anything scheduled", "anything on my calendar",
        "what events", "show my events", "my events", "show schedule",
        "my schedule", "show my schedule", "what's on today",
        "what is on today", "upcoming events",
    ]),
    ("schedule", "medium", [
        "meeting", "event", "appointment",
        "next week", "this week",
    ]),

    # ── health ──
    ("health", "high", [
        "drink water", "drink more water", "log water", "water intake",
        "log my meal", "what i ate", "food log", "calorie",
        "i feel tired", "i feel sick", "i have a headache",
        "health check", "health tip", "health log",
        "remind me to stretch", "posture reminder",
        "i slept", "sleep log", "mood log", "log my mood",
    ]),
    ("health", "medium", [
        "water", "tired", "sick", "headache", "exercise", "workout",
        "stretch", "sleep", "meal", "eat", "food", "mood", "health",
        "calories", "steps", "weight",
    ]),

    # ── planner ── (checked before schedule — task management != calendar events)
    ("planner", "high", [
        "add task", "new task", "create task", "add a task",
        "add high", "add low", "add medium", "add urgent",
        "complete task", "mark done", "mark complete", "tick off",
        "delete task", "remove task", "cancel task",
        "show tasks", "my tasks", "show my tasks", "list tasks", "pending tasks",
        "todo list", "to do list", "what do i need to do",
        "morning briefing", "morning brief", "start my day",
        "end of day", "day summary", "daily summary", "wrap up",
        "what should i work on", "suggest next", "what's next",
        "i need to", "put on my list", "add to my list",
    ]),
    ("planner", "medium", [
        "task", "tasks", "todo", "to-do", "priority", "briefing",
    ]),

    # ── code ──
    ("code", "high", [
        "write a function", "write code", "write a script", "write a program",
        "how do i code", "debug this", "fix this bug", "explain this code",
        "what does this code do", "refactor", "optimize this code",
        "python code", "javascript code", "c++ code",
        "rest api", "api endpoint", "sql query",
        "what is the difference between",
    ]),
    ("code", "medium", [
        "code", "function", "class", "variable", "loop", "array", "list",
        "python", "javascript", "typescript", "java", "c++", "rust",
        "html", "css", "sql", "database", "algorithm", "script",
        "bug", "error", "exception", "debug", "compile", "syntax",
        "library", "module", "import", "package", "framework",
        "git", "github", "docker", "terminal", "command line",
    ]),
]

# Default fallback
_DEFAULT_INTENT = "chat"


# ── Detector class ────────────────────────────────────────────────────────────

class IntentDetector:
    """
    Classifies user messages into ALOS intent categories.
    Uses keyword matching first; falls back to LLM for ambiguous inputs.
    """

    # Intents the LLM fallback can return
    VALID_INTENTS = {
        "chat", "schedule", "reminder", "health",
        "system_command", "smart_home", "code", "planner",
    }

    # Minimum keyword-match confidence to skip LLM fallback
    # "high" → never ask LLM
    # "medium" → ask LLM to confirm
    # None (no match) → always ask LLM
    _LLM_PROMPT = (
        "You are an intent classifier for a personal AI assistant called ALOS. "
        "Classify the following user message into EXACTLY ONE of these 8 categories:\n"
        "  chat          - general conversation, questions, chitchat\n"
        "  schedule      - add/view/delete calendar events or appointments\n"
        "  reminder      - set a timed reminder (e.g. 'remind me at 5pm')\n"
        "  health        - log water, meals, sleep, exercise, or express feelings\n"
        "  system_command - control ALOS itself (clear history, status, model switch)\n"
        "  smart_home    - control lights, fan, AC, relays, or home devices\n"
        "  code          - programming help, debug, explain or write code\n"
        "  planner       - manage tasks, morning briefing, end of day summary\n\n"
        "Respond with ONLY the single category word — nothing else.\n\n"
        'User message: "{message}"'
    )

    def __init__(self, engine=None):
        """
        engine: optional ALOSEngine instance for LLM-based fallback classification.
                If None, medium-confidence matches default to their keyword match.
        """
        self._engine = engine
        logger.info("ALOS IntentDetector initialised.")

    # ── Public API ────────────────────────────────────────────────────────────

    def detect(self, user_message: str) -> IntentResult:
        """Classify a user message and return an IntentResult."""
        if not user_message or not user_message.strip():
            return IntentResult(intent="chat", confidence="high", raw_input=user_message)

        text = user_message.lower().strip()
        result = self._keyword_match(text)

        if result.confidence == "high":
            logger.debug(f"Intent (keyword-high): {result}")
            return result

        if result.confidence == "medium" and self._engine is None:
            # No LLM available — trust keyword match
            logger.debug(f"Intent (keyword-medium, no LLM): {result}")
            return result

        # LLM fallback for medium or no match
        llm_intent = self._llm_classify(user_message)
        if llm_intent:
            # If keyword gave medium and LLM agrees → high confidence
            # If keyword gave medium and LLM differs → trust LLM at medium
            if result.confidence == "medium" and llm_intent == result.intent:
                return IntentResult(
                    intent=llm_intent,
                    confidence="high",
                    matched_keywords=result.matched_keywords,
                    raw_input=user_message,
                )
            return IntentResult(
                intent=llm_intent,
                confidence="medium",
                matched_keywords=result.matched_keywords,
                raw_input=user_message,
            )

        # LLM failed → use whatever we have (medium keyword or chat default)
        logger.debug(f"Intent (fallback): {result}")
        return result

    def detect_batch(self, messages: list[str]) -> list[IntentResult]:
        """Classify a list of messages."""
        return [self.detect(msg) for msg in messages]

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _keyword_match(self, text: str) -> IntentResult:
        """Check all keyword rules in priority order. Return best match."""
        best_intent = _DEFAULT_INTENT
        best_confidence = "low"
        best_keywords: list[str] = []

        for intent, confidence, keywords in KEYWORD_RULES:
            matched = [kw for kw in keywords if kw in text]
            if not matched:
                continue

            # First high-confidence match wins immediately
            if confidence == "high":
                return IntentResult(
                    intent=intent,
                    confidence="high",
                    matched_keywords=matched,
                    raw_input=text,
                )

            # Track best medium match
            if confidence == "medium" and best_confidence != "high":
                if len(matched) > len(best_keywords):
                    best_intent = intent
                    best_confidence = "medium"
                    best_keywords = matched

        if best_confidence == "medium":
            return IntentResult(
                intent=best_intent,
                confidence="medium",
                matched_keywords=best_keywords,
                raw_input=text,
            )

        # No match → default to chat
        return IntentResult(
            intent="chat",
            confidence="low",
            matched_keywords=[],
            raw_input=text,
        )

    def _llm_classify(self, user_message: str) -> Optional[str]:
        """Ask Ollama to classify the message. Returns intent string or None."""
        if self._engine is None:
            return None
        try:
            prompt = self._LLM_PROMPT.format(message=user_message[:300])
            # Use a fresh message (not conversation history) for classification
            raw = self._engine._call_ollama(
                [{"role": "user", "content": prompt}]
            ).strip().lower()
            # Extract just the first word in case LLM adds extra text
            first_word = re.split(r'[\s,.\-]+', raw)[0]
            if first_word in self.VALID_INTENTS:
                logger.debug(f"LLM classified intent as: {first_word}")
                return first_word
            logger.warning(f"LLM returned unexpected intent: '{raw}' — ignoring")
        except Exception as e:
            logger.warning(f"LLM intent fallback failed: {e}")
        return None
