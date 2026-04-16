"""
ALOS — Week 6 Tests: PyQt6 GUI
Tests GUI worker logic, chat widget state, and schedule widget operations.
Avoids rendering-heavy tests — focuses on data flow and signals.

Run:  python tests/test_week6.py
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# PyQt6 requires a QApplication before any widget is instantiated
from PyQt6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication(sys.argv)


# ── AIWorker tests ────────────────────────────────────────────────────────────

class TestAIWorker(unittest.TestCase):
    """Test the background worker thread signal/slot behaviour."""

    def _make_worker(self, response="Test response", intent="chat", handler="chat",
                     raise_error=False):
        from gui.worker import AIWorker

        class FakeIntentResult:
            def __init__(self):
                self.intent      = intent
                self.confidence  = "high"

        class FakeDetector:
            def detect(self, msg):
                return FakeIntentResult()

        class FakeHandlerResult:
            def __init__(self):
                self.response = response
                self.handler  = handler

        class FakeRouter:
            def route(self, msg, intent_result):
                if raise_error:
                    raise RuntimeError("deliberate test error")
                return FakeHandlerResult()

        return AIWorker(FakeRouter(), FakeDetector(), "Hello ALOS")

    def test_worker_emits_response_ready(self):
        worker   = self._make_worker(response="Hello Sandy!")
        received = []
        worker.response_ready.connect(lambda r, h, i: received.append((r, h, i)))
        worker.run()
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0][0], "Hello Sandy!")
        self.assertEqual(received[0][2], "chat")

    def test_worker_emits_error_on_exception(self):
        worker = self._make_worker(raise_error=True)
        errors = []
        worker.error_occurred.connect(errors.append)
        worker.run()
        self.assertEqual(len(errors), 1)
        self.assertIn("deliberate test error", errors[0])

    def test_worker_passes_intent(self):
        worker   = self._make_worker(intent="reminder")
        received = []
        worker.response_ready.connect(lambda r, h, i: received.append(i))
        worker.run()
        self.assertEqual(received[0], "reminder")

    def test_worker_passes_handler(self):
        worker   = self._make_worker(handler="planner")
        received = []
        worker.response_ready.connect(lambda r, h, i: received.append(h))
        worker.run()
        self.assertEqual(received[0], "planner")


# ── ChatWidget tests ──────────────────────────────────────────────────────────

class TestChatWidget(unittest.TestCase):
    def setUp(self):
        from gui.chat_widget import ChatWidget
        self.chat = ChatWidget()

    def test_add_user_message(self):
        before = self.chat._layout.count()
        self.chat.add_message("user", "Hello ALOS")
        self.assertEqual(self.chat._layout.count(), before + 1)

    def test_add_alos_message(self):
        before = self.chat._layout.count()
        self.chat.add_message("assistant", "Hello Sandy!", intent="chat")
        self.assertEqual(self.chat._layout.count(), before + 1)

    def test_add_thinking_once(self):
        self.chat.add_thinking()
        before = self.chat._layout.count()
        self.chat.add_thinking()   # second call should be ignored
        self.assertEqual(self.chat._layout.count(), before)

    def test_clear_thinking_removes_widget(self):
        self.chat.add_thinking()
        self.assertIsNotNone(self.chat._thinking_widget)
        self.chat.clear_thinking()
        self.assertIsNone(self.chat._thinking_widget)

    def test_clear_removes_all(self):
        self.chat.add_message("user",      "Msg 1")
        self.chat.add_message("assistant", "Msg 2")
        self.chat.add_thinking()
        self.chat.clear()
        self.assertEqual(self.chat._layout.count(), 0)
        self.assertIsNone(self.chat._thinking_widget)

    def test_add_system_message(self):
        before = self.chat._layout.count()
        self.chat.add_system("System alert!")
        self.assertEqual(self.chat._layout.count(), before + 1)

    def test_multiple_messages(self):
        for i in range(5):
            self.chat.add_message("user", f"Message {i}")
        self.assertEqual(self.chat._layout.count(), 5)


# ── ScheduleWidget tests ──────────────────────────────────────────────────────

class TestScheduleWidget(unittest.TestCase):
    def _make_schedule(self, tasks=None):
        import sqlite3
        from gui.schedule_widget import ScheduleWidget
        from core.planner import DayPlanner

        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT DEFAULT 'medium',
                due_date TEXT,
                done INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                done_at TEXT
            );
            CREATE TABLE schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_datetime TEXT NOT NULL,
                done INTEGER DEFAULT 0
            );
        """)
        conn.commit()

        class FakeMem:
            _conn = conn

        planner = DayPlanner(memory=FakeMem())
        for t in (tasks or []):
            planner.add_task(t["title"], priority=t.get("priority", "medium"))

        return ScheduleWidget(planner=planner, memory=FakeMem())

    def test_refresh_no_crash(self):
        w = self._make_schedule()
        w.refresh()   # should not raise

    def test_tasks_appear_in_content(self):
        w = self._make_schedule(tasks=[{"title": "Buy milk"}, {"title": "Call Bob"}])
        from PyQt6.QtWidgets import QCheckBox
        checkboxes = w.findChildren(QCheckBox)
        titles = [cb.text() for cb in checkboxes]
        self.assertIn("Buy milk", titles)
        self.assertIn("Call Bob", titles)

    def test_no_tasks_shows_info(self):
        w = self._make_schedule(tasks=[])
        from PyQt6.QtWidgets import QLabel
        labels = w.findChildren(QLabel)
        texts = [l.text() for l in labels]
        self.assertTrue(any("No pending" in t for t in texts))

    def test_add_task_via_input(self):
        w = self._make_schedule()
        w._task_input.setText("New task from test")
        added = []
        w.task_added.connect(added.append)
        w._on_add_task()
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0], "New task from test")

    def test_add_empty_task_ignored(self):
        w = self._make_schedule()
        added = []
        w.task_added.connect(added.append)
        w._task_input.setText("   ")
        w._on_add_task()
        self.assertEqual(len(added), 0)


# ── SettingsDialog tests ──────────────────────────────────────────────────────

class TestSettingsDialog(unittest.TestCase):
    def test_instantiate(self):
        from gui.settings_dialog import SettingsDialog
        dlg = SettingsDialog(engine=None, memory=None)
        self.assertIsNotNone(dlg)

    def test_apply_with_engine(self):
        from gui.settings_dialog import SettingsDialog

        class FakeEngine:
            model         = "llama3.2:1b"
            max_history   = 20
            system_prompt = "You are ALOS."
            def list_models(self): return ["llama3.2:1b", "llama3"]
            def set_model(self, m): self.model = m

        engine = FakeEngine()
        dlg    = SettingsDialog(engine=engine)
        dlg._apply()
        # Should not raise

    def test_has_four_tabs(self):
        from gui.settings_dialog import SettingsDialog
        from PyQt6.QtWidgets import QTabWidget
        dlg  = SettingsDialog()
        tabs = dlg.findChildren(QTabWidget)
        self.assertTrue(len(tabs) > 0)
        self.assertEqual(tabs[0].count(), 4)


# ── TrayIcon tests ────────────────────────────────────────────────────────────

class TestTrayIcon(unittest.TestCase):
    def test_make_icon(self):
        from gui.tray_icon import ALOSTrayIcon
        icon = ALOSTrayIcon._make_icon()
        self.assertFalse(icon.isNull())

    def test_instantiate(self):
        from gui.tray_icon import ALOSTrayIcon
        tray = ALOSTrayIcon()
        self.assertIsNotNone(tray)


if __name__ == "__main__":
    print("=" * 60)
    print("  ALOS — Week 6 Test Suite: PyQt6 GUI")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()
    for cls in [
        TestAIWorker,
        TestChatWidget,
        TestScheduleWidget,
        TestSettingsDialog,
        TestTrayIcon,
    ]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print()
    if result.wasSuccessful():
        print("  ALL TESTS PASSED — Week 6 complete!")
    else:
        print(f"  {len(result.failures)} failure(s), {len(result.errors)} error(s)")
    sys.exit(0 if result.wasSuccessful() else 1)
