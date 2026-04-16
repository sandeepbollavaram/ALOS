"""
ALOS — Core AI Engine
Connects to a locally running Ollama instance.
No API keys. No internet required.

Week 3: Connected to MemoryManager — every message is auto-saved to SQLite.
        On startup, the last session is loaded so ALOS remembers everything.

Usage:
    mem = MemoryManager()
    mem.new_session()
    engine = ALOSEngine(memory_manager=mem)
    response = engine.chat("What should I do today?")
"""

import json
import os
import requests
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    with open(path) as f:
        return json.load(f)


class ALOSEngine:
    """
    Wraps the Ollama local LLM API for ALOS.
    Maintains a rolling conversation history in-memory AND persists it to SQLite.
    """

    def __init__(self, model: Optional[str] = None, memory_manager=None,
                 config: dict = None, memory=None):
        # Accept both calling styles:
        #   legacy: ALOSEngine(model, memory_manager)
        #   new:    ALOSEngine(config=cfg, memory=mem)
        cfg = config or _load_config()
        ai_cfg = cfg['ai']

        self.host          = ai_cfg['ollama_host']
        self.model         = model or ai_cfg['model']
        self.fallback      = ai_cfg['fallback_model']
        self.max_history   = ai_cfg['max_history']
        self.system_prompt = ai_cfg['system_prompt']
        self.memory        = memory or memory_manager   # MemoryManager instance

        self.history: list[dict] = []
        self.screen_context: str = ""   # Week 7: injected by ScreenMonitor

        # Week 3: load last session on startup (the --resume effect)
        if self.memory:
            self._load_last_session()

        logger.info(f"ALOS Engine initialised — model: {self.model} | memory: {'on' if self.memory else 'off'}")

    # ── Public API ────────────────────────────────────────────────────────────

    def chat(self, user_message: str, intent: str = None) -> str:
        """Send a message and get a response. Auto-saves to SQLite if memory is on."""
        if not user_message.strip():
            return "I didn't catch that. Could you say it again?"

        self.history.append({"role": "user", "content": user_message})
        self._trim_history()

        # Week 3: save user message to DB
        if self.memory:
            self.memory.save_message("user", user_message, intent=intent)

        messages = [{"role": "system", "content": self._build_system_prompt()}] + self.history

        try:
            response_text = self._call_ollama(messages)
        except requests.ConnectionError:
            logger.warning("Ollama not reachable — trying fallback model")
            response_text = self._call_ollama(messages, model=self.fallback)

        self.history.append({"role": "assistant", "content": response_text})

        # Week 3: save assistant response to DB
        if self.memory:
            self.memory.save_message("assistant", response_text, intent=intent)

        logger.info(f"Sandy : {user_message[:60]}...")
        logger.info(f"ALOS  : {response_text[:60]}...")
        return response_text

    def clear_history(self) -> None:
        """Wipe in-memory conversation history (DB history is preserved)."""
        self.history = []
        logger.info("ALOS in-memory history cleared.")

    def is_available(self) -> bool:
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=5)
            r.raise_for_status()
            return [m['name'] for m in r.json().get('models', [])]
        except Exception as e:
            logger.error(f"Could not list models: {e}")
            return []

    def set_model(self, model_name: str) -> None:
        self.model = model_name
        logger.info(f"ALOS switched to model: {model_name}")

    # ── Week 3: Memory helpers ────────────────────────────────────────────────

    def remember(self, key: str, value: str, category: str = "general") -> None:
        """Store a long-term fact. Persists across all future sessions."""
        if self.memory:
            self.memory.remember(key, value, category)

    def recall(self, key: str) -> Optional[str]:
        """Retrieve a stored fact."""
        if self.memory:
            return self.memory.recall(key)
        return None

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _load_last_session(self) -> None:
        """Load the previous session's messages into history on startup."""
        if not self.memory:
            return
        messages = self.memory.get_last_session_history(limit=self.max_history)
        if not messages:
            return
        # Load into history as role/content pairs (exclude intent metadata)
        self.history = [{"role": m["role"], "content": m["content"]} for m in messages]
        self._trim_history()
        logger.info(f"ALOS resumed: loaded {len(self.history)} messages from last session.")

    def _build_system_prompt(self) -> str:
        """
        Build the system prompt with:
        - Current date and time  (always injected)
        - Long-term facts from memory (Week 3)
        - Live screen context (Week 7)
        """
        from datetime import datetime as _dt
        prompt = self.system_prompt

        # Always inject current date/time so LLM is temporally grounded
        now_str = _dt.now().strftime("%A, %B %d, %Y at %I:%M %p")
        prompt += f"\n\nCurrent date and time: {now_str}"

        # Long-term remembered facts
        if self.memory:
            try:
                facts = self.memory.list_memories()
                if facts:
                    fact_lines = "\n".join(f"  - {f['key']}: {f['value']}" for f in facts)
                    prompt += f"\n\nThings you know about Sandy:\n{fact_lines}"
            except Exception:
                pass

        # Live screen context (ScreenMonitor, Week 7)
        if self.screen_context:
            prompt += f"\n\nWhat Sandy is currently doing (live screen):\n{self.screen_context}"

        return prompt

    def _call_ollama(self, messages: list[dict], model: Optional[str] = None) -> str:
        model = model or self.model
        payload = {
            "model":    model,
            "messages": messages,
            "stream":   False,
            "options":  {"temperature": 0.7, "top_p": 0.9}
        }
        r = requests.post(f"{self.host}/api/chat", json=payload, timeout=120)
        r.raise_for_status()
        return r.json()["message"]["content"].strip()

    def _trim_history(self) -> None:
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
            logger.debug("ALOS history trimmed.")
