"""
ALOS — Base Skill
All ALOS skills inherit from BaseSkill.
A skill is a named module that provides tools the LLM can call.

Example:
    class FileSkill(BaseSkill):
        name        = "filesystem"
        description = "Read and list files on the local filesystem"
        version     = "1.0.0"

        @tool("Read a file and return its contents")
        def read_file(self, path: str) -> str:
            return open(path).read()
"""

from __future__ import annotations
import functools
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable


# ── @tool decorator ───────────────────────────────────────────────────────────

def tool(description: str = ""):
    """Mark a method as an ALOS tool callable by the LLM."""
    def decorator(fn: Callable) -> Callable:
        fn._is_tool        = True
        fn._tool_desc      = description or fn.__doc__ or fn.__name__
        fn._tool_name      = fn.__name__
        return fn
    return decorator


# ── Tool descriptor ───────────────────────────────────────────────────────────

@dataclass
class ToolDescriptor:
    name        : str
    description : str
    parameters  : dict[str, str]   # param_name → type hint string
    fn          : Callable

    def call(self, skill_instance, **kwargs) -> Any:
        return self.fn(skill_instance, **kwargs)

    def to_dict(self) -> dict:
        """Convert to LLM-friendly tool spec."""
        return {
            "name"       : self.name,
            "description": self.description,
            "parameters" : {
                "type"      : "object",
                "properties": {
                    k: {"type": v, "description": k}
                    for k, v in self.parameters.items()
                },
                "required": list(self.parameters.keys()),
            },
        }


# ── Base Skill ────────────────────────────────────────────────────────────────

class BaseSkill:
    """
    Base class for all ALOS skills.

    Subclass and:
      1. Set class attributes: name, description, version
      2. Decorate methods with @tool("description")
      3. Register via SkillRegistry.register(MySkill)
    """

    name        : str  = "base"
    description : str  = "Base skill"
    version     : str  = "1.0.0"
    enabled     : bool = True

    # Injected by SkillRegistry after registration
    engine  = None
    memory  = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # Collect all @tool methods into cls._tools
        cls._tools: dict[str, ToolDescriptor] = {}
        for attr_name in dir(cls):
            method = getattr(cls, attr_name, None)
            if callable(method) and getattr(method, "_is_tool", False):
                # Build parameter map from type hints
                hints = {
                    k: v.__name__ if hasattr(v, "__name__") else str(v)
                    for k, v in inspect.get_annotations(method).items()
                    if k != "return"
                }
                cls._tools[method._tool_name] = ToolDescriptor(
                    name        = method._tool_name,
                    description = method._tool_desc,
                    parameters  = hints,
                    fn          = method,
                )

    # ── Tool execution ────────────────────────────────────────────────────────

    def call_tool(self, tool_name: str, **kwargs) -> Any:
        """Call a named tool on this skill."""
        td = self._tools.get(tool_name)
        if not td:
            raise ValueError(f"Skill '{self.name}' has no tool '{tool_name}'")
        return td.call(self, **kwargs)

    def list_tools(self) -> list[ToolDescriptor]:
        return list(self._tools.values())

    def tool_specs(self) -> list[dict]:
        """Return LLM-friendly tool specs for all tools in this skill."""
        return [td.to_dict() for td in self._tools.values()]

    # ── Optional lifecycle hooks ──────────────────────────────────────────────

    def on_load(self):
        """Called once when the skill is registered and enabled."""
        pass

    def on_unload(self):
        """Called when the skill is disabled or removed."""
        pass
