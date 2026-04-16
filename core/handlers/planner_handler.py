"""
ALOS — Planner Handler
Routes task and planning messages to the DayPlanner.

Understands:
  "Add task: finish the report"         → add_task
  "Add high priority task: fix the bug" → add_task(priority=high)
  "Complete task: fix the bug"          → complete_task
  "What should I work on next?"         → suggest_next
  "Show my tasks"                       → get_tasks
  "Morning briefing"                    → morning_briefing
  "End of day summary"                  → end_of_day_summary
  "Delete task: old task"               → delete_task
"""

import re
from core.handlers.base_handler import BaseHandler, HandlerResult
from utils.logger import get_logger

logger = get_logger(__name__)

_ADD_KW      = ["add task", "new task", "create task", "add a task", "add to my list",
                "add to tasks", "i need to", "put on my list",
                "add high", "add low", "add medium", "add urgent"]
_COMPLETE_KW = ["complete task", "done with", "mark done", "mark complete",
                "tick off", "completed", "i finished", "i completed", "i've done",
                "finished the", "finished my", "just finished", "done the", "done my",
                "wrapped up", "took care of"]
_DELETE_KW   = ["delete task", "remove task", "cancel task"]
_VIEW_KW     = ["show tasks", "my tasks", "show my tasks", "list tasks", "what tasks",
                "pending tasks", "todo list", "to do list", "what do i need to do"]
_SUGGEST_KW  = ["what should i work on", "suggest next", "what's next", "what next",
                "recommend", "what to do next", "next task", "priorit"]
_BRIEFING_KW = ["morning briefing", "morning brief", "good morning", "start my day",
                "what's today", "today's plan", "plan for today", "brief me"]
_EOD_KW      = ["end of day", "day summary", "what did i do", "daily summary",
                "wrap up", "how was my day"]

_PRIORITY_MAP = {"high": "high", "urgent": "high", "medium": "medium",
                 "normal": "medium", "low": "low", "minor": "low"}


def _extract_task_title(text: str) -> str:
    """Strip command verbs to get a clean task title."""
    text = re.sub(
        r'\b(add (a |new |high |medium |low |urgent |priority )*task[:\s]*|'
        r'create (a |new )?task[:\s]*|new task[:\s]*|'
        r'add to (my )?list[:\s]*|i need to|put on my list[:\s]*)\b',
        '', text, flags=re.IGNORECASE
    )
    return text.strip(" :-")


def _extract_priority(text: str) -> str:
    text_l = text.lower()
    for kw, p in _PRIORITY_MAP.items():
        if kw in text_l:
            return p
    return "medium"


def _extract_complete_title(text: str) -> str:
    text = re.sub(
        r'\b(complete task|done with|mark done|mark complete|tick off|'
        r'i finished|i completed|i.ve done|completed|finished (the|my)?|'
        r'just finished|done (the|my)?|wrapped up|took care of)[:\s]*',
        '', text, flags=re.IGNORECASE
    )
    # Strip leading articles
    text = re.sub(r'^(a |an |the )', '', text.strip(), flags=re.IGNORECASE)
    return text.strip(" :-")


class PlannerHandler(BaseHandler):
    NAME = "planner"

    def __init__(self, engine=None, memory=None, planner=None):
        super().__init__(engine=engine, memory=memory)
        self.planner = planner   # DayPlanner instance injected by router

    def handle(self, user_message: str, intent) -> HandlerResult:
        lower = user_message.lower()

        # ── Morning briefing ──────────────────────────────────────────────
        if any(kw in lower for kw in _BRIEFING_KW):
            if self.planner:
                briefing = self.planner.morning_briefing()
                return HandlerResult(response=briefing, display_type="list",
                                     handler=self.NAME)
            return HandlerResult(response="Day planner not initialised.", handler=self.NAME)

        # ── End of day summary ────────────────────────────────────────────
        if any(kw in lower for kw in _EOD_KW):
            if self.planner:
                summary = self.planner.end_of_day_summary()
                return HandlerResult(response=summary, display_type="list",
                                     handler=self.NAME)
            return HandlerResult(response="Day planner not initialised.", handler=self.NAME)

        # ── Add task (checked before suggest to avoid "priority" keyword clash) ──
        if any(kw in lower for kw in _ADD_KW):
            title    = _extract_task_title(user_message)
            priority = _extract_priority(user_message)
            if not title:
                return HandlerResult(
                    response="What task would you like to add? Say 'Add task: <title>'",
                    handler=self.NAME
                )
            if self.planner:
                task = self.planner.add_task(title, priority=priority)
                badge = {"high": "high priority", "medium": "", "low": "low priority"}.get(priority, "")
                badge_str = f" ({badge})" if badge else ""
                return HandlerResult(
                    response=f"Added{badge_str}: '{task['title']}'",
                    handler=self.NAME,
                    data=[task]
                )

        # ── Suggest next task ─────────────────────────────────────────────
        if any(kw in lower for kw in _SUGGEST_KW):
            if self.planner:
                suggestion = self.planner.suggest_next()
                return HandlerResult(response=suggestion, handler=self.NAME)
            return HandlerResult(response="Day planner not initialised.", handler=self.NAME)

        # ── View tasks ────────────────────────────────────────────────────
        if any(kw in lower for kw in _VIEW_KW):
            if not self.planner:
                return HandlerResult(response="Day planner not initialised.", handler=self.NAME)
            tasks = self.planner.get_all_pending()
            if not tasks:
                return HandlerResult(
                    response="No pending tasks! Add one: 'Add task: <title>'",
                    handler=self.NAME
                )
            lines = []
            for t in tasks:
                badge = {"high": "[!]", "medium": "[ ]", "low": "[-]"}.get(t.get("priority","medium"), "[ ]")
                due = f"  (due {t['due_date']})" if t.get("due_date") else ""
                lines.append(f"  {badge} {t['title']}{due}")
            response = f"Your tasks ({len(tasks)} pending):\n" + "\n".join(lines)
            return HandlerResult(response=response, display_type="list",
                                 data=tasks, handler=self.NAME)

        # ── Complete task ─────────────────────────────────────────────────
        if any(kw in lower for kw in _COMPLETE_KW):
            title_frag = _extract_complete_title(user_message)
            if not title_frag and self.planner:
                # No title — suggest the top task
                suggestion = self.planner.suggest_next()
                return HandlerResult(
                    response=f"Which task? {suggestion}",
                    handler=self.NAME
                )
            if self.planner:
                msg = self.planner.complete_task(title_frag)
                return HandlerResult(response=msg, handler=self.NAME)

        # ── Delete task ───────────────────────────────────────────────────
        if any(kw in lower for kw in _DELETE_KW):
            title_frag = re.sub(
                r'\b(delete task|remove task|cancel task)[:\s]*', '',
                user_message, flags=re.IGNORECASE
            ).strip()
            if self.planner and title_frag:
                msg = self.planner.delete_task(title_frag)
                return HandlerResult(response=msg, handler=self.NAME)

        # ── Fallback to LLM ───────────────────────────────────────────────
        return self._fallback_chat(user_message)
