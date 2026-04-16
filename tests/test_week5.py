"""
ALOS — Week 5 Tests: Day Planner Module
Tests DayPlanner and PlannerHandler in isolation (no Ollama required).

Run:  python tests/test_week5.py
"""

import sys
import os
import sqlite3
import unittest
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ── Minimal in-memory DB fixture ─────────────────────────────────────────────

def _make_memory():
    """Create a lightweight in-memory DB that mimics MemoryManager."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT    NOT NULL,
            priority   TEXT    DEFAULT 'medium',
            due_date   TEXT,
            done       INTEGER DEFAULT 0,
            created_at TEXT    NOT NULL,
            done_at    TEXT
        );
        CREATE TABLE IF NOT EXISTS schedule (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            title          TEXT NOT NULL,
            event_datetime TEXT NOT NULL,
            done           INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS health_log (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            type      TEXT NOT NULL,
            value     TEXT,
            note      TEXT
        );
    """)
    conn.commit()

    class FakeMemory:
        _conn = conn

    return FakeMemory()


# ── DayPlanner tests ──────────────────────────────────────────────────────────

class TestDayPlannerTasks(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem, engine=None)

    # add_task
    def test_add_task_returns_dict(self):
        task = self.planner.add_task("Write report", priority="high")
        self.assertEqual(task["title"], "Write report")
        self.assertEqual(task["priority"], "high")

    def test_add_task_default_priority_medium(self):
        task = self.planner.add_task("Quick errand")
        self.assertEqual(task["priority"], "medium")

    def test_add_task_invalid_priority_defaults_medium(self):
        task = self.planner.add_task("Some task", priority="critical")
        self.assertEqual(task["priority"], "medium")

    def test_add_task_empty_title_returns_empty(self):
        task = self.planner.add_task("   ")
        self.assertEqual(task, {})

    def test_add_task_persisted(self):
        self.planner.add_task("Persist me", priority="low")
        pending = self.planner.get_all_pending()
        titles = [t["title"] for t in pending]
        self.assertIn("Persist me", titles)

    # complete_task
    def test_complete_task_found(self):
        self.planner.add_task("Finish slides")
        msg = self.planner.complete_task("slides")
        self.assertIn("Finish slides", msg)
        self.assertIn("complete", msg.lower())

    def test_complete_task_not_found(self):
        msg = self.planner.complete_task("nonexistent task xyz")
        self.assertIn("No pending task", msg)

    def test_complete_task_no_longer_pending(self):
        self.planner.add_task("Gone task")
        self.planner.complete_task("Gone task")
        pending = self.planner.get_all_pending()
        self.assertFalse(any(t["title"] == "Gone task" for t in pending))

    # delete_task
    def test_delete_task_found(self):
        self.planner.add_task("Delete me")
        msg = self.planner.delete_task("Delete me")
        self.assertIn("Deleted", msg)

    def test_delete_task_not_found(self):
        msg = self.planner.delete_task("absolutely not there")
        self.assertIn("No task matching", msg)

    # get_all_pending
    def test_get_all_pending_empty(self):
        self.assertEqual(self.planner.get_all_pending(), [])

    def test_get_all_pending_multiple(self):
        self.planner.add_task("Task A")
        self.planner.add_task("Task B")
        self.planner.add_task("Task C")
        self.assertEqual(len(self.planner.get_all_pending()), 3)

    def test_get_all_pending_excludes_done(self):
        self.planner.add_task("Done task")
        self.planner.complete_task("Done task")
        self.planner.add_task("Active task")
        pending = self.planner.get_all_pending()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["title"], "Active task")


class TestDayPlannerSuggestNext(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem)

    def test_suggest_next_empty(self):
        msg = self.planner.suggest_next()
        self.assertIn("All tasks done", msg)

    def test_suggest_next_returns_high_priority_first(self):
        self.planner.add_task("Low task", priority="low")
        self.planner.add_task("High task", priority="high")
        self.planner.add_task("Med task",  priority="medium")
        msg = self.planner.suggest_next()
        self.assertIn("High task", msg)
        self.assertIn("high priority", msg)

    def test_suggest_next_mentions_remaining_count(self):
        self.planner.add_task("A", priority="high")
        self.planner.add_task("B", priority="medium")
        self.planner.add_task("C", priority="low")
        msg = self.planner.suggest_next()
        self.assertIn("2 more", msg)


class TestDayPlannerBriefing(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem)

    def test_morning_briefing_contains_greeting(self):
        briefing = self.planner.morning_briefing()
        self.assertIn("Good morning Sandy", briefing)

    def test_morning_briefing_contains_date(self):
        briefing = self.planner.morning_briefing()
        today = date.today().strftime("%A")
        self.assertIn(today, briefing)

    def test_morning_briefing_contains_health_tip(self):
        briefing = self.planner.morning_briefing()
        self.assertIn("Health tip", briefing)

    def test_morning_briefing_lists_todays_tasks(self):
        self.planner.add_task("Morning task", priority="high",
                              due_date=str(date.today()))
        briefing = self.planner.morning_briefing()
        self.assertIn("Morning task", briefing)

    def test_morning_briefing_no_tasks_message(self):
        briefing = self.planner.morning_briefing()
        self.assertIn("No tasks", briefing)


class TestDayPlannerEndOfDay(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem)

    def test_eod_contains_header(self):
        summary = self.planner.end_of_day_summary()
        self.assertIn("End of day", summary)

    def test_eod_shows_completed_task(self):
        self.planner.add_task("Report", due_date=str(date.today()))
        self.planner.complete_task("Report")
        summary = self.planner.end_of_day_summary()
        self.assertIn("Report", summary)
        self.assertIn("Completed", summary)

    def test_eod_shows_pending_task(self):
        self.planner.add_task("Unfinished", priority="low",
                              due_date=str(date.today()))
        summary = self.planner.end_of_day_summary()
        self.assertIn("Unfinished", summary)
        self.assertIn("pending", summary.lower())

    def test_eod_all_done_message(self):
        self.planner.add_task("Quick task", due_date=str(date.today()))
        self.planner.complete_task("Quick task")
        summary = self.planner.end_of_day_summary()
        self.assertIn("Great work", summary)


# ── PlannerHandler tests ──────────────────────────────────────────────────────

class TestPlannerHandler(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        from core.handlers.planner_handler import PlannerHandler

        class FakeIntent:
            intent = "planner"
            confidence = "high"

        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem)
        self.handler = PlannerHandler(planner=self.planner)
        self.intent = FakeIntent()

    def _handle(self, msg):
        return self.handler.handle(msg, self.intent)

    # add task
    def test_add_task_high_priority(self):
        r = self._handle("Add high priority task: fix the login bug")
        self.assertIn("fix the login bug", r.response)
        self.assertIn("high priority", r.response)

    def test_add_task_normal(self):
        r = self._handle("Add task: buy groceries")
        self.assertIn("buy groceries", r.response)

    def test_add_task_i_need_to(self):
        r = self._handle("I need to call the dentist")
        self.assertIn("call the dentist", r.response)

    def test_add_task_no_title_prompts(self):
        r = self._handle("Add task")
        self.assertIn("What task", r.response)

    # view tasks
    def test_view_tasks_empty(self):
        r = self._handle("Show my tasks")
        self.assertIn("No pending tasks", r.response)

    def test_view_tasks_with_items(self):
        self.planner.add_task("Task alpha")
        r = self._handle("show tasks")
        self.assertIn("Task alpha", r.response)

    def test_view_tasks_count_shown(self):
        self.planner.add_task("One")
        self.planner.add_task("Two")
        r = self._handle("list tasks")
        self.assertIn("2 pending", r.response)

    # complete task
    def test_complete_task_found(self):
        self.planner.add_task("Submit form")
        r = self._handle("mark done Submit form")
        self.assertIn("Submit form", r.response)

    def test_complete_task_partial_match(self):
        self.planner.add_task("Prepare presentation deck")
        r = self._handle("I finished presentation")
        self.assertIn("Prepare presentation deck", r.response)

    # delete task
    def test_delete_task(self):
        self.planner.add_task("Old irrelevant task")
        r = self._handle("delete task: Old irrelevant task")
        self.assertIn("Deleted", r.response)

    # suggest next
    def test_suggest_next_via_handler(self):
        self.planner.add_task("Urgent fix", priority="high")
        r = self._handle("What should I work on next?")
        self.assertIn("Urgent fix", r.response)

    def test_suggest_next_empty_list(self):
        r = self._handle("What's next?")
        self.assertIn("All tasks done", r.response)

    # morning briefing
    def test_morning_briefing_via_handler(self):
        r = self._handle("Morning briefing")
        self.assertIn("Good morning", r.response)

    def test_start_my_day(self):
        r = self._handle("Start my day")
        self.assertIn("Good morning", r.response)

    # end of day
    def test_end_of_day_via_handler(self):
        r = self._handle("end of day summary")
        self.assertIn("End of day", r.response)

    def test_wrap_up_keyword(self):
        r = self._handle("let's wrap up")
        self.assertIn("End of day", r.response)

    # handler with no planner injected
    def test_no_planner_returns_message(self):
        from core.handlers.planner_handler import PlannerHandler

        class FakeEngine:
            def chat(self, msg, intent=None): return "ok"
            def is_available(self): return False

        handler = PlannerHandler(engine=FakeEngine(), planner=None)

        class FakeIntent:
            intent = "planner"; confidence = "high"

        r = handler.handle("Show my tasks", FakeIntent())
        self.assertIn("not initialised", r.response)


# ── Priority ordering tests ───────────────────────────────────────────────────

class TestPriorityOrdering(unittest.TestCase):
    def setUp(self):
        from core.planner import DayPlanner
        self.mem = _make_memory()
        self.planner = DayPlanner(memory=self.mem)

    def test_high_before_medium_before_low(self):
        self.planner.add_task("Low task",    priority="low")
        self.planner.add_task("Medium task", priority="medium")
        self.planner.add_task("High task",   priority="high")

        rows = self.mem._conn.execute(
            "SELECT priority FROM tasks WHERE done=0 ORDER BY priority ASC"
        ).fetchall()
        priorities = [r["priority"] for r in rows]
        # SQLite ASC: 'high' < 'low' < 'medium' (alpha) — but DayPlanner
        # sorts using _PRIORITY_ORDER = {high:0, medium:1, low:2} in suggest_next
        msg = self.planner.suggest_next()
        self.assertIn("High task", msg)


# ── Health check-in message tests ─────────────────────────────────────────────

class TestHealthCheckinMessages(unittest.TestCase):
    def test_all_messages_defined(self):
        from core.planner import _CHECKIN_MESSAGES, _CHECKIN_INTERVALS
        self.assertEqual(set(_CHECKIN_MESSAGES.keys()), set(_CHECKIN_INTERVALS.keys()))

    def test_water_interval(self):
        from core.planner import _CHECKIN_INTERVALS
        self.assertEqual(_CHECKIN_INTERVALS["water"], 60)

    def test_posture_interval(self):
        from core.planner import _CHECKIN_INTERVALS
        self.assertEqual(_CHECKIN_INTERVALS["posture"], 45)

    def test_stretch_interval(self):
        from core.planner import _CHECKIN_INTERVALS
        self.assertEqual(_CHECKIN_INTERVALS["stretch"], 90)


if __name__ == "__main__":
    print("=" * 60)
    print("  ALOS — Week 5 Test Suite: Day Planner")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()
    for cls in [
        TestDayPlannerTasks,
        TestDayPlannerSuggestNext,
        TestDayPlannerBriefing,
        TestDayPlannerEndOfDay,
        TestPlannerHandler,
        TestPriorityOrdering,
        TestHealthCheckinMessages,
    ]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print()
    if result.wasSuccessful():
        print("  ALL TESTS PASSED — Week 5 complete!")
    else:
        print(f"  {len(result.failures)} failure(s), {len(result.errors)} error(s)")
    sys.exit(0 if result.wasSuccessful() else 1)
