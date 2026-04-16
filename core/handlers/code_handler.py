"""ALOS — Code Handler
Handles programming questions with a code-focused prompt.
Uses _ask_llm so the code-system prefix never pollutes conversation history.
"""
from core.handlers.base_handler import BaseHandler, HandlerResult

_CODE_SYSTEM = (
    "You are a coding assistant embedded in ALOS. Be concise and technical. "
    "Always include working code examples. Use Python unless another language is specified. "
    "Format code in markdown code blocks. "
    "Explain briefly — no filler text, no introductory sentences."
)


class CodeHandler(BaseHandler):
    NAME = "code"

    def handle(self, user_message: str, intent) -> HandlerResult:
        if not self.engine:
            return HandlerResult(response="Engine not available.", handler=self.NAME)

        # Build a focused prompt and send directly to Ollama (no history pollution)
        prompt   = f"{_CODE_SYSTEM}\n\nQuestion: {user_message}"
        response = self._ask_llm(prompt)

        # If _ask_llm fails (engine not available, timeout, etc.) fall back to
        # normal engine.chat so the user still gets an answer
        if not response:
            response = self.engine.chat(user_message, intent="code")

        return HandlerResult(response=response, handler=self.NAME)
