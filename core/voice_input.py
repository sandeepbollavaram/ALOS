"""
ALOS — Voice Input Module
Uses faster-whisper running 100% locally (no API key, no PyTorch needed).
faster-whisper is faster, lighter, and more reliable on Windows than openai-whisper.

Usage:
    vi = VoiceInput()
    text = vi.listen()
    print(text)
"""

import json
import os
import tempfile
import numpy as np
from utils.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    with open(path) as f:
        return json.load(f)


class VoiceInput:
    """
    Captures microphone audio and transcribes it with faster-whisper.
    No PyTorch required. Supports silence detection and automatic retry.
    """

    def __init__(self, model_size: str = None):
        cfg = _load_config()['voice']

        self.sample_rate       = cfg['sample_rate']
        self.record_duration   = cfg['record_duration']
        self.silence_threshold = cfg['silence_threshold']
        self.language          = cfg['language']
        self.min_words         = cfg.get('min_words', 3)   # Week 2: minimum word count
        model_size             = model_size or cfg['whisper_model']

        try:
            from faster_whisper import WhisperModel
            import sounddevice as sd
            import soundfile as sf
            self._sd = sd
            self._sf = sf
            logger.info(f"ALOS loading faster-whisper model '{model_size}'...")
            # device='cpu', compute_type='int8' — works on any PC, no GPU needed
            self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
            logger.info("ALOS faster-whisper ready.")
        except ImportError as e:
            logger.error(
                "Missing dependency. Run: pip install faster-whisper sounddevice soundfile\n"
                f"Error: {e}"
            )
            raise

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def listen(self, duration: int = None, retries: int = 2) -> str:
        """
        Record from microphone and return transcribed text.

        Week 2 improvements:
          - Silence detection with RMS threshold
          - Minimum word count check (< min_words → ask Sandy to repeat)
          - Partial / too-short transcription → re-listen up to `retries` times
          - Returns "" only after all retries exhausted
        """
        duration = duration or self.record_duration

        for attempt in range(retries + 1):
            audio = self._record(duration)

            if self._is_silent(audio):
                logger.info("ALOS: silence detected (RMS below threshold).")
                if attempt < retries:
                    logger.info("ALOS: waiting for speech, retrying...")
                    continue
                return ""

            text = self._transcribe(audio)

            # Too short — could be noise burst or partial word
            if not text or not text.strip():
                logger.info("ALOS: transcription empty — retrying...")
                if attempt < retries:
                    continue
                return ""

            word_count = len(text.strip().split())
            if word_count < self.min_words:
                logger.info(
                    f"ALOS: transcription too short ({word_count} word(s): '{text.strip()}') "
                    f"— minimum is {self.min_words} words."
                )
                if attempt < retries:
                    continue
                # Return empty so caller can prompt Sandy to repeat
                return ""

            return text.strip()

        return ""

    def transcribe_file(self, file_path: str) -> str:
        """Transcribe an existing audio file."""
        segments, _ = self._model.transcribe(file_path, language=self.language)
        return " ".join(seg.text for seg in segments).strip()

    # ──────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _record(self, duration: int) -> np.ndarray:
        logger.info(f"ALOS listening for {duration}s...")
        audio = self._sd.rec(
            int(duration * self.sample_rate),
            samplerate=self.sample_rate,
            channels=1,
            dtype='float32'
        )
        self._sd.wait()
        return audio.flatten()

    def _transcribe(self, audio: np.ndarray) -> str:
        """Save audio to a temp WAV file and transcribe with faster-whisper."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            self._sf.write(tmp_path, audio, self.sample_rate)
            segments, _ = self._model.transcribe(
                tmp_path,
                language=self.language,
                beam_size=5
            )
            return " ".join(seg.text for seg in segments)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def _is_silent(self, audio: np.ndarray) -> bool:
        rms = float(np.sqrt(np.mean(audio ** 2)))
        logger.debug(f"ALOS audio RMS: {rms:.5f}")
        return rms < self.silence_threshold
