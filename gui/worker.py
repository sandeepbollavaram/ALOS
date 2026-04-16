"""
ALOS — GUI AI Worker Thread
Runs every AI call on a background QThread so the UI never freezes.

Supports two calling styles:

  # Legacy (test_week6.py compatible):
  AIWorker(router, detector, message)

  # New (main_window.py v2):
  AIWorker(user_message="...", router=router, engine=engine)
"""

from PyQt6.QtCore import QThread, pyqtSignal


class AIWorker(QThread):
    """
    Detects intent then routes the message on a background thread.
    Emits response_ready(response_text, handler_name, intent) when done.
    Emits error_occurred(error_message) on exception.
    """

    response_ready = pyqtSignal(str, str, str)   # response, handler, intent
    error_occurred = pyqtSignal(str)

    def __init__(self, router=None, detector=None, message: str = "",
                 *, user_message: str = "", engine=None, parent=None):
        super().__init__(parent)
        self.router  = router
        self.message = user_message or message   # accept both kwarg styles

        # Detector: use provided, or build from engine, or None
        if detector is not None:
            self.detector = detector
        elif engine is not None:
            try:
                from core.intent_detector import IntentDetector
                self.detector = IntentDetector(engine)
            except Exception:
                self.detector = None
        else:
            self.detector = None

    def run(self) -> None:
        try:
            if self.detector:
                intent_result = self.detector.detect(self.message)
            else:
                # No detector — use fallback intent result
                from core.intent_detector import IntentResult
                intent_result = IntentResult(
                    intent="chat", confidence="low",
                    matched_keywords=[], raw_input=self.message
                )
            result = self.router.route(self.message, intent_result)
            self.response_ready.emit(
                result.response,
                result.handler or "chat",
                intent_result.intent,
            )
        except Exception as exc:
            self.error_occurred.emit(str(exc))
