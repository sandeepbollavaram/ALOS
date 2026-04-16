"""ALOS — Handler package. Imports all handlers for easy access."""
from core.handlers.base_handler import BaseHandler, HandlerResult
from core.handlers.chat_handler import ChatHandler
from core.handlers.schedule_handler import ScheduleHandler
from core.handlers.reminder_handler import ReminderHandler
from core.handlers.health_handler import HealthHandler
from core.handlers.system_handler import SystemHandler
from core.handlers.code_handler import CodeHandler
from core.handlers.smart_home_handler import SmartHomeHandler
from core.handlers.planner_handler import PlannerHandler

__all__ = [
    "BaseHandler", "HandlerResult",
    "ChatHandler", "ScheduleHandler", "ReminderHandler",
    "HealthHandler", "SystemHandler", "CodeHandler", "SmartHomeHandler",
    "PlannerHandler",
]
