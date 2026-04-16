"""
ALOS — Voice Output Module
Text-to-Speech engine.

Windows: Uses PowerShell System.Speech (built-in, always works, no extra packages)
Linux  : Uses pyttsx3 (offline, no API key)

Usage:
    vo = VoiceOutput()
    vo.speak("Hello Sandy, ALOS is online.")
"""

import json
import os
import sys
import re
import subprocess
from utils.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    with open(path) as f:
        return json.load(f)


class VoiceOutput:
    """
    ALOS speaks text aloud.
    On Windows: PowerShell SAPI (System.Speech) — reliable, built-in, no driver issues.
    On Linux  : pyttsx3 — offline, no API key needed.
    """

    def __init__(self):
        cfg = _load_config()['voice']
        self.rate   = cfg.get('tts_rate', 175)
        self.volume = cfg.get('tts_volume', 1.0)

        self._platform = sys.platform  # 'win32' or 'linux'
        self._engine   = None          # pyttsx3 instance (Linux only)

        if self._platform == 'win32':
            logger.info("ALOS TTS: Windows — using PowerShell System.Speech")
        else:
            self._init_pyttsx3()

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def speak(self, text: str, block: bool = True) -> None:
        """Speak text aloud. block=True waits until finished."""
        if not text or not text.strip():
            return
        clean = self._clean_text(text)
        logger.info(f"ALOS speaking: {clean[:60]}{'...' if len(clean) > 60 else ''}")

        if self._platform == 'win32':
            self._speak_windows(clean, block=block)
        else:
            self._speak_pyttsx3(clean, block=block)

    def stop(self) -> None:
        """Interrupt speech (Linux pyttsx3 only)."""
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass

    def list_voices(self) -> list[str]:
        if self._platform == 'win32':
            return self._list_voices_windows()
        if self._engine:
            return [v.name for v in self._engine.getProperty('voices')]
        return []

    # ──────────────────────────────────────────────────────────────────────────
    # Windows — PowerShell System.Speech
    # ──────────────────────────────────────────────────────────────────────────

    def _speak_windows(self, text: str, block: bool = True) -> None:
        """
        Use PowerShell's System.Speech.Synthesis.SpeechSynthesizer.
        This always uses the Windows default audio output device — no driver issues.
        """
        # Escape single quotes so PowerShell doesn't break
        safe = text.replace("'", " ").replace('"', ' ').replace('\n', ' ')

        # Convert config rate (words-per-minute) to SAPI rate (-10 to +10)
        # 175 wpm -> ~2, 150 -> 0, 200 -> 4
        sapi_rate = max(-10, min(10, int((self.rate - 150) / 10)))

        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {sapi_rate}; "
            f"$s.Volume = {int(self.volume * 100)}; "
            f"$s.Speak('{safe}');"
        )

        try:
            proc = subprocess.Popen(
                ['powershell', '-NoProfile', '-NonInteractive', '-Command', ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if block:
                proc.wait()
        except Exception as e:
            logger.error(f"ALOS TTS (Windows) error: {e}")

    def _list_voices_windows(self) -> list[str]:
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }"
        )
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-NonInteractive', '-Command', ps_script],
                capture_output=True, text=True, timeout=10
            )
            return [v.strip() for v in result.stdout.strip().splitlines() if v.strip()]
        except Exception:
            return []

    # ──────────────────────────────────────────────────────────────────────────
    # Linux — pyttsx3
    # ──────────────────────────────────────────────────────────────────────────

    def _init_pyttsx3(self) -> None:
        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty('rate', self.rate)
            self._engine.setProperty('volume', self.volume)
            voices = self._engine.getProperty('voices')
            if voices:
                self._engine.setProperty('voice', voices[0].id)
            logger.info(f"ALOS TTS (pyttsx3) ready — rate={self.rate}")
        except ImportError:
            logger.error("pyttsx3 not installed. Run: pip install pyttsx3")
            raise

    def _speak_pyttsx3(self, text: str, block: bool = True) -> None:
        if not self._engine:
            return
        try:
            self._engine.say(text)
            if block:
                self._engine.runAndWait()
        except Exception as e:
            logger.error(f"ALOS TTS (pyttsx3) error: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Shared
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _clean_text(text: str) -> str:
        """Remove markdown symbols that sound bad when spoken."""
        text = re.sub(r'\*{1,2}(.*?)\*{1,2}', r'\1', text)
        text = re.sub(r'#{1,6}\s', '', text)
        text = re.sub(r'`{1,3}.*?`{1,3}', '', text, flags=re.DOTALL)
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
        text = re.sub(r'\n{2,}', '. ', text)
        text = re.sub(r'\n', ' ', text)
        text = re.sub(r'\s{2,}', ' ', text)
        return text.strip()
