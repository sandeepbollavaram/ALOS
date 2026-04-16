"""
ALOS — Screen Monitor  (Week 7)
Takes a screenshot every 30 seconds, runs OCR, detects the active window title,
and feeds the extracted context into the ALOS engine's system prompt.

Requirements:
    pip install mss pytesseract Pillow
    + Tesseract OCR binary: https://github.com/UB-Mannheim/tesseract/wiki

Usage:
    monitor = ScreenMonitor(engine=engine)
    monitor.start()           # begins background thread
    monitor.get_context()     # returns latest context string
    monitor.stop()            # stops background thread
"""

import re
import threading
import platform
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)

# Graceful imports — missing libraries disable features without crashing
try:
    import mss
    from PIL import Image
    _MSS_OK = True
except ImportError:
    _MSS_OK = False
    logger.warning("mss / Pillow not installed — screenshots disabled.")

try:
    import pytesseract
    _TESS_OK = True
except ImportError:
    _TESS_OK = False
    logger.warning("pytesseract not installed — OCR disabled.")


def _get_active_window_title() -> str:
    """Return the title of the currently focused window. Cross-platform."""
    system = platform.system()
    try:
        if system == "Windows":
            import ctypes
            hwnd   = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf    = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value.strip()

        elif system == "Linux":
            import subprocess
            result = subprocess.run(
                ["xdotool", "getactivewindow", "getwindowname"],
                capture_output=True, text=True, timeout=2
            )
            return result.stdout.strip()

        elif system == "Darwin":
            import subprocess
            script = 'tell application "System Events" to get name of first process whose frontmost is true'
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=2
            )
            return result.stdout.strip()

    except Exception:
        pass
    return ""


def _take_screenshot() -> "Image.Image | None":
    """Capture the primary monitor. Returns a PIL Image or None."""
    if not _MSS_OK:
        return None
    try:
        with mss.mss() as sct:
            shot = sct.grab(sct.monitors[1])  # monitor[0] is the virtual combined
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            return img
    except Exception as e:
        logger.error(f"Screenshot failed: {e}")
        return None


def _ocr_image(img: "Image.Image") -> str:
    """Run Tesseract OCR on a PIL image. Returns extracted text (truncated)."""
    if not _TESS_OK or img is None:
        return ""
    try:
        # Downscale to speed up OCR and reduce noise
        w, h = img.size
        img  = img.resize((w // 2, h // 2), Image.LANCZOS)
        text = pytesseract.image_to_string(img, timeout=10)

        # Clean: remove repeated whitespace / blank lines, cap at 500 chars
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = text.strip()[:500]
        return text
    except Exception as e:
        logger.error(f"OCR failed: {e}")
        return ""


class ScreenMonitor:
    """
    Background daemon that periodically reads the screen and updates
    the ALOS engine's screen_context attribute.

    The engine's `_build_system_prompt()` injects this context
    (if `engine.screen_context` is not empty) into the system prompt,
    giving ALOS awareness of what Sandy is currently working on.
    """

    def __init__(self, engine=None, interval_secs: int = 30):
        self.engine        = engine
        self.interval      = interval_secs
        self._stop         = threading.Event()
        self._thread       = None
        self._last_context = ""
        self._last_window  = ""

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the background monitoring thread."""
        if not (_MSS_OK or _TESS_OK):
            logger.warning("ScreenMonitor: neither mss nor pytesseract available — not starting.")
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, daemon=True, name="ALOS-ScreenMonitor"
        )
        self._thread.start()
        logger.info(f"ALOS ScreenMonitor started (interval={self.interval}s).")

    def stop(self) -> None:
        self._stop.set()

    # ── Public API ────────────────────────────────────────────────────────────

    def get_context(self) -> str:
        """Return the latest context string (window + OCR text)."""
        return self._last_context

    def get_active_window(self) -> str:
        return self._last_window

    def is_available(self) -> bool:
        return _MSS_OK and _TESS_OK

    # ── Background loop ───────────────────────────────────────────────────────

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            self._capture_and_update()

    def _capture_and_update(self) -> None:
        try:
            window_title = _get_active_window_title()
            self._last_window = window_title

            img = _take_screenshot()
            ocr_text = _ocr_image(img)

            parts = []
            if window_title:
                parts.append(f"Active window: {window_title}")
            if ocr_text:
                parts.append(f"Visible text on screen:\n{ocr_text}")

            context = "\n".join(parts)
            self._last_context = context

            # Inject into engine
            if self.engine and hasattr(self.engine, "screen_context"):
                self.engine.screen_context = context

            logger.debug(f"ScreenMonitor updated. Window: '{window_title}', OCR: {len(ocr_text)} chars")

        except Exception as e:
            logger.error(f"ScreenMonitor capture error: {e}")
