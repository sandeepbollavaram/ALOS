"""
ALOS — Voice Pipeline
Chains VoiceInput → IntentDetector → ALOSEngine → VoiceOutput into a seamless
conversation loop.

Week 2 addition: every message is classified by IntentDetector before being
sent to the engine. The detected intent is passed to optional callbacks so the
CLI and future GUI can display it.

Usage:
    pipeline = ALOSPipeline()
    pipeline.run_loop()         # continuous voice loop
    pipeline.run_once()         # single exchange
    pipeline.chat_text("hi")   # text-only mode (no mic needed)
"""

import os
import time
from typing import Optional, Callable
from core.engine import ALOSEngine
from core.voice_input import VoiceInput
from core.voice_output import VoiceOutput
from core.intent_detector import IntentDetector, IntentResult
from utils.logger import get_logger

logger = get_logger(__name__)


class ALOSPipeline:
    """
    Orchestrates the full ALOS voice conversation loop.
    Supports both voice mode and text mode.
    Accepts optional callbacks for GUI integration (Phase 6).
    """

    def __init__(
        self,
        voice_mode: bool = True,
        on_user_speech: Optional[Callable[[str], None]] = None,
        on_ai_response: Optional[Callable[[str], None]] = None,
        on_intent: Optional[Callable[[IntentResult], None]] = None,
    ):
        self.voice_mode     = voice_mode
        self.on_user_speech = on_user_speech
        self.on_ai_response = on_ai_response
        self.on_intent      = on_intent   # Week 2: intent callback
        self.running        = False

        logger.info("Initialising ALOS Engine...")
        self.engine = ALOSEngine()

        if not self.engine.is_available():
            logger.warning(
                "Ollama is not running! Start it with:  ollama serve\n"
                "Then pull a model:  ollama pull llama3.2:1b"
            )

        # Week 2: Intent detector (pass engine for LLM fallback)
        logger.info("Initialising ALOS Intent Detector...")
        self.intent_detector = IntentDetector(engine=self.engine)

        if voice_mode:
            logger.info("Initialising ALOS Voice Input (Whisper)...")
            self.voice_in = VoiceInput()
            logger.info("Initialising ALOS Voice Output (TTS)...")
            self.voice_out = VoiceOutput()
        else:
            self.voice_in  = None
            self.voice_out = None

        logger.info("ALOS Pipeline ready.")

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def run_loop(self) -> None:
        """Run continuously: listen → intent → think → speak → repeat."""
        self.running = True
        print("\n" + "="*50)
        print("  ALOS is online.  Press Ctrl+C to stop.")
        print("="*50 + "\n")

        self._speak_startup()

        while self.running:
            try:
                self.run_once()
                time.sleep(0.3)
            except KeyboardInterrupt:
                self.stop()
                break
            except Exception as e:
                logger.error(f"ALOS pipeline error: {e}")
                time.sleep(1)

    def run_once(self) -> tuple[str, str, Optional[IntentResult]]:
        """Single exchange: listen → intent → think → speak."""
        if self.voice_mode:
            user_text = self.voice_in.listen()
            if not user_text:
                # Week 2: prompt Sandy to repeat when transcription too short
                if self.voice_out:
                    self.voice_out.speak("Sorry, could you say that again?", block=False)
                return "", "", None
        else:
            user_text = input("Sandy: ").strip()
            if not user_text:
                return "", "", None

        if self.on_user_speech:
            self.on_user_speech(user_text)

        print(f"\nSandy : {user_text}")

        if self._handle_command(user_text):
            return user_text, "[command]", None

        # Week 2: detect intent before sending to engine
        intent_result = self.intent_detector.detect(user_text)
        logger.info(f"Intent detected: {intent_result}")

        if self.on_intent:
            self.on_intent(intent_result)

        ai_response = self.engine.chat(user_text)
        print(f"ALOS  : {ai_response}\n")

        if self.on_ai_response:
            self.on_ai_response(ai_response)

        if self.voice_mode and self.voice_out:
            self.voice_out.speak(ai_response)

        return user_text, ai_response, intent_result

    def chat_text(self, message: str) -> tuple[str, IntentResult]:
        """Text-only chat — useful for testing without a microphone."""
        intent_result = self.intent_detector.detect(message)
        response = self.engine.chat(message)
        print(f"ALOS  : {response}")
        return response, intent_result

    def stop(self) -> None:
        """Gracefully stop ALOS."""
        self.running = False
        if self.voice_out:
            self.voice_out.stop()
        print("\nALOS offline. Goodbye Sandy!")
        logger.info("ALOS Pipeline stopped.")

    # ──────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _speak_startup(self) -> None:
        greeting = "ALOS online. Hello Sandy, I am ready to assist you."
        print(f"ALOS  : {greeting}\n")
        if self.voice_out:
            self.voice_out.speak(greeting, block=False)

    def _handle_command(self, text: str) -> bool:
        """Handle built-in ALOS commands. Returns True if handled."""
        text_lower = text.lower().strip()

        if any(w in text_lower for w in ['clear history', 'forget everything', 'start over']):
            self.engine.clear_history()
            msg = "Memory cleared. Starting fresh."
            print(f"ALOS  : {msg}")
            if self.voice_out:
                self.voice_out.speak(msg)
            return True

        if any(w in text_lower for w in ['stop', 'exit', 'quit', 'goodbye', 'shut down', 'offline']):
            self.stop()
            return True

        return False
