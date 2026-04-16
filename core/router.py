"""
ALOS — Intent Router
Routes every user message to the correct handler based on its detected intent.

Flow:
  user_message
    → IntentDetector  → IntentResult(intent, confidence)
    → IntentRouter    → correct Handler
    → HandlerResult(response, data, display_type)

Usage:
    router = IntentRouter(engine=engine, memory=memory)
    router.start_reminder_service()   # starts background reminder thread

    result = router.route("Remind me at 5pm", intent_result)
    print(result.response)
"""

from core.handlers.base_handler import HandlerResult
from core.handlers.chat_handler import ChatHandler
from core.handlers.schedule_handler import ScheduleHandler
from core.handlers.reminder_handler import ReminderHandler, ReminderService
from core.handlers.health_handler import HealthHandler
from core.handlers.system_handler import SystemHandler
from core.handlers.code_handler import CodeHandler
from core.handlers.smart_home_handler import SmartHomeHandler
from core.handlers.planner_handler import PlannerHandler
from core.planner import DayPlanner
from utils.logger import get_logger

logger = get_logger(__name__)


class IntentRouter:
    """
    Holds one instance of each handler and dispatches messages by intent.
    Shares engine, memory, and planner across all handlers.
    """

    def __init__(self, engine=None, memory=None, bridge=None):
        self.engine  = engine
        self.memory  = memory
        self._reminder_service: ReminderService | None = None
        self.planner: DayPlanner | None = None

        # Build handler map
        kwargs = dict(engine=engine, memory=memory)
        self._handlers = {
            "chat"           : ChatHandler(**kwargs),
            "schedule"       : ScheduleHandler(**kwargs),
            "reminder"       : ReminderHandler(**kwargs),
            "health"         : HealthHandler(**kwargs),
            "system_command" : SystemHandler(**kwargs),
            "code"           : CodeHandler(**kwargs),
            "smart_home"     : SmartHomeHandler(**kwargs, bridge=bridge),
            "planner"        : PlannerHandler(**kwargs),  # Week 5
        }
        self._default = self._handlers["chat"]
        logger.info("ALOS IntentRouter initialised with 8 handlers.")

    # ── Public API ────────────────────────────────────────────────────────────

    def route(self, user_message: str, intent_result) -> HandlerResult:
        """
        Route user_message to the correct handler.
        Falls back to ChatHandler on any error.
        """
        intent = intent_result.intent if intent_result else "chat"
        handler = self._handlers.get(intent, self._default)

        logger.info(f"Router: [{intent}] -> {handler.NAME}Handler")

        try:
            result = handler.handle(user_message, intent_result)
            result.handler = handler.NAME
            return result
        except Exception as e:
            logger.error(f"Handler {handler.NAME} failed: {e} — falling back to chat")
            try:
                fallback = self._default.handle(user_message, intent_result)
                return fallback
            except Exception as e2:
                logger.error(f"Fallback also failed: {e2}")
                return HandlerResult(
                    response="I ran into an issue. Could you rephrase that?",
                    handler="fallback"
                )

    def start_reminder_service(self, alert_callback=None) -> None:
        """Start the background reminder checker thread."""
        from core.handlers.reminder_handler import set_alert_callback
        if alert_callback:
            set_alert_callback(alert_callback)
        self._reminder_service = ReminderService(memory=self.memory)
        self._reminder_service.start()
        logger.info("ALOS ReminderService running in background.")

    def start_planner(self, alert_callback=None) -> DayPlanner:
        """
        Create and start the DayPlanner (Week 5).
        Injects it into PlannerHandler so it can use it.
        """
        self.planner = DayPlanner(
            memory=self.memory,
            engine=self.engine,
            alert_callback=alert_callback,
        )
        self.planner.start()
        # Inject planner into its handler
        self._handlers["planner"].planner = self.planner
        logger.info("ALOS DayPlanner started.")
        return self.planner

    def stop_all(self) -> None:
        if self._reminder_service:
            self._reminder_service.stop()
        if self.planner:
            self.planner.stop()

    def stop_reminder_service(self) -> None:
        if self._reminder_service:
            self._reminder_service.stop()

    def set_bridge(self, bridge) -> None:
        """Inject or replace the hardware bridge after router construction."""
        self._handlers["smart_home"].bridge = bridge
        logger.info("Hardware bridge injected into SmartHomeHandler.")

    def get_handler(self, intent: str):
        return self._handlers.get(intent)
