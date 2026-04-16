"""
ALOS — Week 4 Test Suite
Tests Intent Router and all handlers.

Run with:  python tests/test_week4.py
"""

import sys, os, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.handlers.base_handler import HandlerResult
from core.handlers.schedule_handler import ScheduleHandler, _parse_datetime_simple, _extract_title
from core.handlers.reminder_handler import ReminderHandler, _parse_reminder_time, _extract_reminder_label
from core.handlers.health_handler import HealthHandler, _detect_type, _check_feeling
from core.handlers.system_handler import SystemHandler
from core.handlers.code_handler import CodeHandler
from core.handlers.smart_home_handler import SmartHomeHandler, _parse_command
from core.router import IntentRouter
from core.intent_detector import IntentDetector, IntentResult
from database.manager import MemoryManager


def make_mem():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    m = MemoryManager(db_path=tmp.name)
    m.new_session()
    return m, tmp.name

def cleanup(path):
    try: os.remove(path)
    except: pass


# ── Schedule ──────────────────────────────────────────────────────────────────

def test_schedule_datetime_parsing():
    print("\n[TEST] Schedule — datetime parsing...")
    cases = [
        ("meeting at 3pm tomorrow",   True),
        ("call at 10:30am",           True),
        ("dinner on friday at 7pm",   True),
        ("just chatting",             False),
    ]
    p = f = 0
    for text, should_parse in cases:
        dt = _parse_datetime_simple(text)
        ok = (dt is not None) == should_parse
        status = "PASS" if ok else "FAIL"
        print(f"  {status}  '{text[:40]}' -> {dt}")
        if ok: p += 1
        else:  f += 1
    return p, f


def test_schedule_add_view_delete():
    print("\n[TEST] Schedule — add / view / delete (no engine)...")
    mem, path = make_mem()
    handler   = ScheduleHandler(engine=None, memory=mem)
    p = f = 0

    # Add
    r = handler.handle("Schedule a dentist appointment at 3pm tomorrow", None)
    assert isinstance(r, HandlerResult), "Should return HandlerResult"
    assert r.handler == "schedule"
    print(f"  PASS  add -> '{r.response[:60]}'")
    p += 1

    # View
    r2 = handler.handle("What do I have today?", None)
    assert r2.handler == "schedule"
    print(f"  PASS  view -> '{r2.response[:60]}'")
    p += 1

    # Delete
    r3 = handler.handle("Delete the dentist appointment", None)
    assert r3.handler == "schedule"
    print(f"  PASS  delete -> '{r3.response[:60]}'")
    p += 1

    mem.close(); cleanup(path)
    return p, f


# ── Reminder ──────────────────────────────────────────────────────────────────

def test_reminder_time_parsing():
    print("\n[TEST] Reminder — time parsing...")
    from datetime import datetime
    cases = [
        ("remind me in 30 minutes",     True),
        ("ping me at 5pm",              True),
        ("remind me tomorrow at 9am",   True),
        ("just say hello",              False),
    ]
    p = f = 0
    for text, should_parse in cases:
        dt = _parse_reminder_time(text)
        ok = (dt is not None) == should_parse
        status = "PASS" if ok else "FAIL"
        print(f"  {status}  '{text}' -> {dt}")
        if ok: p += 1
        else:  f += 1
    return p, f


def test_reminder_label_extraction():
    print("\n[TEST] Reminder — label extraction...")
    cases = [
        ("remind me to call mom at 5pm",       "call mom"),
        ("don't let me forget to send email",  "send email"),
        ("ping me at 8am tomorrow",            ""),
    ]
    p = f = 0
    for text, expected_fragment in cases:
        label = _extract_reminder_label(text)
        ok = expected_fragment.lower() in label.lower() or expected_fragment == ""
        status = "PASS" if ok else "FAIL"
        print(f"  {status}  '{text[:45]}' -> '{label}'")
        if ok: p += 1
        else:  f += 1
    return p, f


def test_reminder_saves_to_db():
    print("\n[TEST] Reminder — saves to schedule table...")
    mem, path = make_mem()
    handler   = ReminderHandler(engine=None, memory=mem)

    r = handler.handle("Remind me in 5 minutes to stretch", None)
    assert r.handler == "reminder"
    rows = mem._conn.execute("SELECT * FROM schedule").fetchall()
    assert len(rows) == 1, f"Expected 1 row, got {len(rows)}"
    assert "stretch" in rows[0]["title"].lower()
    print(f"  PASS  saved: '{rows[0]['title']}' at {rows[0]['event_datetime']}")

    mem.close(); cleanup(path)
    return 1, 0


# ── Health ────────────────────────────────────────────────────────────────────

def test_health_type_detection():
    print("\n[TEST] Health — type detection...")
    cases = [
        ("I drank 3 glasses of water", "water"),
        ("Had lunch today",            "meal"),
        ("Slept 8 hours",              "sleep"),
        ("My mood is great",           "mood"),
        ("Did 20 minutes of exercise", "exercise"),
    ]
    p = f = 0
    for text, expected in cases:
        got = _detect_type(text)
        ok  = got == expected
        print(f"  {'PASS' if ok else 'FAIL'}  '{text[:40]}' -> {got} (expected {expected})")
        if ok: p += 1
        else:  f += 1
    return p, f


def test_health_feeling_response():
    print("\n[TEST] Health — feeling responses...")
    cases = [
        ("I feel tired today",    True),
        ("I have a headache",     True),
        ("I'm feeling stressed",  True),
        ("what is 2+2",           False),
    ]
    p = f = 0
    for text, should_match in cases:
        tip = _check_feeling(text.lower())
        ok  = (tip is not None) == should_match
        print(f"  {'PASS' if ok else 'FAIL'}  '{text}' -> {'tip found' if tip else 'no tip'}")
        if ok: p += 1
        else:  f += 1
    return p, f


def test_health_logs_to_db():
    print("\n[TEST] Health — logs to health_log table...")
    mem, path = make_mem()
    handler   = HealthHandler(engine=None, memory=mem)

    handler.handle("I drank 2 glasses of water", None)
    handler.handle("Slept 7 hours last night", None)

    rows = mem._conn.execute("SELECT * FROM health_log").fetchall()
    assert len(rows) == 2, f"Expected 2 rows, got {len(rows)}"
    types = {r["type"] for r in rows}
    assert "water" in types and "sleep" in types
    print(f"  PASS  Logged: {', '.join(types)}")

    mem.close(); cleanup(path)
    return 1, 0


# ── Smart Home ────────────────────────────────────────────────────────────────

def test_smart_home_parsing():
    print("\n[TEST] Smart Home — command parsing...")
    cases = [
        ("turn on the lights",   ("on",  "light")),
        ("turn off the fan",     ("off", "fan")),
        ("switch on the AC",     ("on",  "ac")),
        ("dim the lights",       ("dim", "light")),
    ]
    p = f = 0
    for text, (exp_action, exp_device) in cases:
        action, device = _parse_command(text)
        ok = action == exp_action and device == exp_device
        print(f"  {'PASS' if ok else 'FAIL'}  '{text}' -> {action} {device}")
        if ok: p += 1
        else:  f += 1
    return p, f


# ── Router ────────────────────────────────────────────────────────────────────

def test_router_dispatch():
    print("\n[TEST] Router — dispatches to correct handler...")
    mem, path = make_mem()
    router    = IntentRouter(engine=None, memory=mem)
    detector  = IntentDetector(engine=None)

    cases = [
        ("turn on the lights",         "smart_home"),
        ("I feel tired today",         "health"),
        ("I drank water",              "health"),
        ("What do I have today?",      "schedule"),
        ("clear history",              "system_command"),
    ]
    p = f = 0
    for text, expected_handler in cases:
        ir     = detector.detect(text)
        result = router.route(text, ir)
        ok     = result.handler == expected_handler
        print(f"  {'PASS' if ok else 'FAIL'}  [{ir.intent}] '{text[:40]}' -> handler={result.handler}")
        if ok: p += 1
        else:  f += 1

    mem.close(); cleanup(path)
    return p, f


def test_router_fallback_on_error():
    print("\n[TEST] Router — fallback to chat on error...")
    mem, path = make_mem()
    router = IntentRouter(engine=None, memory=mem)
    ir = IntentResult(intent="schedule", confidence="high", raw_input="test")
    # Should not raise, should return a HandlerResult
    result = router.route("schedule something weird", ir)
    assert isinstance(result, HandlerResult)
    print(f"  PASS  fallback returned HandlerResult: handler={result.handler}")
    mem.close(); cleanup(path)
    return 1, 0


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 62)
    print("  ALOS — Week 4 Test Suite: Intent Router + All Handlers")
    print("=" * 62)

    tests = [
        test_schedule_datetime_parsing,
        test_schedule_add_view_delete,
        test_reminder_time_parsing,
        test_reminder_label_extraction,
        test_reminder_saves_to_db,
        test_health_type_detection,
        test_health_feeling_response,
        test_health_logs_to_db,
        test_smart_home_parsing,
        test_router_dispatch,
        test_router_fallback_on_error,
    ]

    total_p = total_f = 0
    for test in tests:
        try:
            p, f = test()
            total_p += p
            total_f += f
        except Exception as e:
            print(f"  FAIL  {test.__name__}: {e}")
            total_f += 1

    print("\n" + "=" * 62)
    print(f"  TOTAL : {total_p} passed, {total_f} failed")
    print("=" * 62)
    if total_f == 0:
        print("  ALL WEEK 4 TESTS PASSED — Router is ready!")
    else:
        print(f"  {total_f} test(s) failed.")
    print()


if __name__ == '__main__':
    main()
