"""
ALOS — Skill Registry
Central registry for all loaded skills. Thread-safe.
"""

from __future__ import annotations
import threading
from core.skills.base_skill import BaseSkill, ToolDescriptor
from utils.logger import get_logger

logger = get_logger(__name__)
_lock  = threading.Lock()


class SkillRegistry:
    """
    Singleton registry — use class methods directly.

    Usage:
        SkillRegistry.register(FileSkill)
        SkillRegistry.enable("filesystem")
        tools = SkillRegistry.all_tool_specs()
        result = SkillRegistry.call("filesystem", "read_file", path="/tmp/x.txt")
    """

    _skills: dict[str, BaseSkill] = {}

    @classmethod
    def register(cls, skill_class: type[BaseSkill],
                 engine=None, memory=None) -> BaseSkill:
        """Instantiate and register a skill class."""
        with _lock:
            instance = skill_class()
            instance.engine = engine
            instance.memory = memory
            cls._skills[instance.name] = instance
            try:
                instance.on_load()
            except Exception as e:
                logger.error(f"Skill {instance.name} on_load error: {e}")
            logger.info(f"Skill registered: {instance.name} v{instance.version}")
            return instance

    @classmethod
    def unregister(cls, name: str):
        with _lock:
            skill = cls._skills.pop(name, None)
            if skill:
                try:
                    skill.on_unload()
                except Exception:
                    pass
                logger.info(f"Skill unregistered: {name}")

    @classmethod
    def get(cls, name: str) -> BaseSkill | None:
        return cls._skills.get(name)

    @classmethod
    def all(cls) -> list[BaseSkill]:
        return list(cls._skills.values())

    @classmethod
    def enabled(cls) -> list[BaseSkill]:
        return [s for s in cls._skills.values() if s.enabled]

    @classmethod
    def enable(cls, name: str):
        s = cls._skills.get(name)
        if s:
            s.enabled = True

    @classmethod
    def disable(cls, name: str):
        s = cls._skills.get(name)
        if s:
            s.enabled = False

    @classmethod
    def call(cls, skill_name: str, tool_name: str, **kwargs):
        """Call a tool on a registered skill."""
        skill = cls._skills.get(skill_name)
        if not skill:
            raise ValueError(f"Skill '{skill_name}' not registered.")
        if not skill.enabled:
            raise ValueError(f"Skill '{skill_name}' is disabled.")
        return skill.call_tool(tool_name, **kwargs)

    @classmethod
    def all_tool_specs(cls) -> list[dict]:
        """All tool specs from all enabled skills — passed to LLM."""
        specs = []
        for skill in cls.enabled():
            specs.extend(skill.tool_specs())
        return specs

    @classmethod
    def find_tool(cls, tool_name: str) -> tuple[BaseSkill, ToolDescriptor] | None:
        """Find which skill owns a tool by name."""
        for skill in cls.enabled():
            td = skill._tools.get(tool_name)
            if td:
                return skill, td
        return None

    @classmethod
    def load_defaults(cls, engine=None, memory=None):
        """Load the built-in ALOS skills."""
        try:
            from core.skills.builtin import register_all
            register_all(engine=engine, memory=memory)
            logger.info(f"Default skills loaded: {[s.name for s in cls.all()]}")
        except Exception as e:
            logger.error(f"Failed to load default skills: {e}")
