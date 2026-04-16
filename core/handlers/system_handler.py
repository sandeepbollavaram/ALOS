"""ALOS — System Handler
Handles ALOS control commands: clear history, model switch, status.
"""
from datetime import datetime
from core.handlers.base_handler import BaseHandler, HandlerResult


class SystemHandler(BaseHandler):
    NAME = "system_command"

    def handle(self, user_message: str, intent) -> HandlerResult:
        lower = user_message.lower().strip()

        # ── Clear history ─────────────────────────────────────────────────
        if any(w in lower for w in ["clear history", "forget everything", "start over", "wipe memory"]):
            if self.engine:
                self.engine.clear_history()
            return HandlerResult(response="Memory cleared. Starting fresh.", handler=self.NAME)

        # ── Model switch ──────────────────────────────────────────────────
        if "switch model" in lower or lower.startswith("/model"):
            return HandlerResult(
                response="Use /models in the CLI to pick a model interactively.",
                speak=False, handler=self.NAME
            )

        # ── Status ────────────────────────────────────────────────────────
        if "/status" in lower or "system status" in lower:
            return self._status()

        # ── Default: let LLM handle it conversationally ───────────────────
        response = self.engine.chat(user_message) if self.engine else "System command not recognised."
        return HandlerResult(response=response, handler=self.NAME)

    # ── /status builder ───────────────────────────────────────────────────────

    def _status(self) -> HandlerResult:
        now   = datetime.now().strftime("%A, %B %d at %I:%M %p")
        model = self.engine.model if self.engine else "unknown"
        alive = self.engine.is_available() if self.engine else False
        ollama_str = "online" if alive else "OFFLINE"

        lines = [
            f"ALOS Status  —  {now}",
            f"  • Model   : {model}  ({ollama_str})",
        ]

        if self.memory:
            try:
                # Pending reminders (reminder_mins = 0)
                reminders = self.memory._conn.execute(
                    "SELECT COUNT(*) FROM schedule WHERE done=0 AND reminder_mins=0"
                ).fetchone()[0]

                # Upcoming scheduled events (reminder_mins > 0)
                events = self.memory._conn.execute(
                    "SELECT COUNT(*) FROM schedule WHERE done=0 AND reminder_mins>0"
                ).fetchone()[0]

                lines.append(f"  • Reminders: {reminders} pending")
                lines.append(f"  • Events   : {events} upcoming")
            except Exception:
                pass

            try:
                tasks = self.memory._conn.execute(
                    "SELECT COUNT(*) FROM tasks WHERE status='pending'"
                ).fetchone()[0]
                lines.append(f"  • Tasks    : {tasks} pending")
            except Exception:
                pass

            try:
                msg_count = self.memory._conn.execute(
                    "SELECT COUNT(*) FROM conversations"
                ).fetchone()[0]
                lines.append(f"  • Messages : {msg_count} in history")
            except Exception:
                pass

        return HandlerResult(
            response="\n".join(lines),
            speak=False,
            handler=self.NAME
        )
