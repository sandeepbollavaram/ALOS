"""ALOS — Base Handler + HandlerResult dataclass."""
from dataclasses import dataclass, field
from typing import Optional, Any


@dataclass
class HandlerResult:
    """
    Returned by every handler after processing a user message.

    response     : text to show in CLI / speak via TTS
    speak        : True = TTS should read this aloud
    display_type : "text" | "table" | "list" — hints the CLI on how to render data
    data         : optional structured payload (schedule rows, health rows, etc.)
    handler      : name of the handler that produced this result
    """
    response:     str
    speak:        bool          = True
    display_type: str           = "text"
    data:         list          = field(default_factory=list)
    handler:      str           = "base"


class BaseHandler:
    """
    All ALOS handlers inherit from this.
    Subclasses implement handle() and optionally _extract_with_llm().
    """

    NAME = "base"

    def __init__(self, engine=None, memory=None):
        self.engine = engine    # ALOSEngine
        self.memory = memory    # MemoryManager

    def handle(self, user_message: str, intent) -> HandlerResult:
        """Process user_message and return a HandlerResult. Override in subclass."""
        raise NotImplementedError

    # ── Shared LLM extraction helper ─────────────────────────────────────────

    def _ask_llm(self, prompt: str, max_tokens: int = 200) -> str:
        """
        Send a focused prompt to Ollama and return raw text.
        Used for structured extraction (JSON responses).
        Does NOT affect conversation history.
        """
        if not self.engine:
            return ""
        try:
            return self.engine._call_ollama(
                [{"role": "user", "content": prompt}]
            ).strip()
        except Exception:
            return ""

    def _fallback_chat(self, user_message: str) -> HandlerResult:
        """Fall back to plain engine.chat when structured extraction fails."""
        response = self.engine.chat(user_message) if self.engine else "I couldn't process that."
        return HandlerResult(response=response, handler=self.NAME)
