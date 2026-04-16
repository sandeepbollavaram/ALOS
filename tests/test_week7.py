"""
ALOS — Week 7 Tests: Screen Monitor
Tests ScreenMonitor with mocked mss / pytesseract dependencies.

Run:  python tests/test_week7.py
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ── ScreenMonitor unit tests ──────────────────────────────────────────────────

class TestScreenMonitorHelpers(unittest.TestCase):
    """Tests helper functions inside screen_monitor with mocked deps."""

    def test_get_active_window_title_returns_string(self):
        """Should return a string even if ctypes fails."""
        from core.screen_monitor import _get_active_window_title
        result = _get_active_window_title()
        self.assertIsInstance(result, str)

    def test_take_screenshot_no_mss(self):
        """Without mss, _take_screenshot returns None gracefully."""
        import core.screen_monitor as sm
        original = sm._MSS_OK
        sm._MSS_OK = False
        try:
            result = sm._take_screenshot()
            self.assertIsNone(result)
        finally:
            sm._MSS_OK = original

    def test_ocr_image_no_tesseract(self):
        """Without pytesseract, _ocr_image returns empty string gracefully."""
        import core.screen_monitor as sm
        original = sm._TESS_OK
        sm._TESS_OK = False
        try:
            result = sm._ocr_image(MagicMock())
            self.assertEqual(result, "")
        finally:
            sm._TESS_OK = original

    def test_ocr_image_none_input(self):
        """_ocr_image(None) returns empty string without crashing."""
        from core.screen_monitor import _ocr_image
        result = _ocr_image(None)
        self.assertEqual(result, "")

    def test_ocr_truncates_long_text(self):
        """OCR result is capped at 500 characters."""
        import core.screen_monitor as sm
        if not sm._TESS_OK:
            self.skipTest("pytesseract not installed")

        long_text = "word " * 300  # 1500 chars
        mock_img  = MagicMock()
        mock_img.size = (100, 100)

        with patch("pytesseract.image_to_string", return_value=long_text):
            with patch.object(mock_img, "resize", return_value=mock_img):
                result = sm._ocr_image(mock_img)
        self.assertLessEqual(len(result), 500)


class TestScreenMonitorLifecycle(unittest.TestCase):
    def _make_monitor(self):
        from core.screen_monitor import ScreenMonitor
        return ScreenMonitor(engine=None, interval_secs=999)

    def test_instantiate(self):
        m = self._make_monitor()
        self.assertIsNotNone(m)

    def test_initial_context_empty(self):
        m = self._make_monitor()
        self.assertEqual(m.get_context(), "")

    def test_stop_before_start_no_error(self):
        m = self._make_monitor()
        m.stop()   # should not raise

    def test_start_without_libs_no_crash(self):
        import core.screen_monitor as sm
        orig_mss, orig_tess = sm._MSS_OK, sm._TESS_OK
        sm._MSS_OK = sm._TESS_OK = False
        try:
            m = sm.ScreenMonitor(engine=None)
            m.start()   # should warn and return, not crash
            m.stop()
        finally:
            sm._MSS_OK, sm._TESS_OK = orig_mss, orig_tess

    def test_is_available_both_missing(self):
        import core.screen_monitor as sm
        orig_mss, orig_tess = sm._MSS_OK, sm._TESS_OK
        sm._MSS_OK = sm._TESS_OK = False
        try:
            m = sm.ScreenMonitor()
            self.assertFalse(m.is_available())
        finally:
            sm._MSS_OK, sm._TESS_OK = orig_mss, orig_tess

    def test_capture_updates_engine(self):
        """_capture_and_update sets engine.screen_context."""
        import core.screen_monitor as sm

        class FakeEngine:
            screen_context = ""

        engine  = FakeEngine()
        monitor = sm.ScreenMonitor(engine=engine, interval_secs=999)

        # Patch internals to return controlled values
        with patch.object(sm, "_get_active_window_title", return_value="VS Code"):
            with patch.object(sm, "_take_screenshot",    return_value=None):
                with patch.object(sm, "_ocr_image",      return_value="def main():"):
                    monitor._capture_and_update()

        self.assertIn("VS Code", engine.screen_context)

    def test_capture_without_engine_no_crash(self):
        import core.screen_monitor as sm
        monitor = sm.ScreenMonitor(engine=None)
        with patch.object(sm, "_get_active_window_title", return_value="Notepad"):
            with patch.object(sm, "_take_screenshot",    return_value=None):
                with patch.object(sm, "_ocr_image",      return_value="hello"):
                    monitor._capture_and_update()  # must not raise


# ── Engine screen_context injection test ─────────────────────────────────────

class TestEngineScreenContext(unittest.TestCase):
    def test_screen_context_injected_into_prompt(self):
        """engine._build_system_prompt includes screen_context when set."""
        from core.engine import ALOSEngine
        engine = ALOSEngine.__new__(ALOSEngine)   # skip __init__
        engine.system_prompt  = "You are ALOS."
        engine.memory         = None
        engine.screen_context = "Active window: VS Code\nVisible text: def foo():"

        prompt = engine._build_system_prompt()
        self.assertIn("VS Code", prompt)
        self.assertIn("def foo():", prompt)

    def test_empty_context_not_injected(self):
        from core.engine import ALOSEngine
        engine = ALOSEngine.__new__(ALOSEngine)
        engine.system_prompt  = "You are ALOS."
        engine.memory         = None
        engine.screen_context = ""

        prompt = engine._build_system_prompt()
        self.assertNotIn("screen context", prompt.lower())


if __name__ == "__main__":
    print("=" * 60)
    print("  ALOS — Week 7 Test Suite: Screen Monitor")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()
    for cls in [
        TestScreenMonitorHelpers,
        TestScreenMonitorLifecycle,
        TestEngineScreenContext,
    ]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print()
    if result.wasSuccessful():
        print("  ALL TESTS PASSED — Week 7 complete!")
    else:
        print(f"  {len(result.failures)} failure(s), {len(result.errors)} error(s)")
    sys.exit(0 if result.wasSuccessful() else 1)
