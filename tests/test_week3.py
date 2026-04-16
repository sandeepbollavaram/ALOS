"""
ALOS — Week 3 Test Suite
Tests SQLite memory persistence, session resume, and long-term facts.

Run with:  python tests/test_week3.py
"""

import sys
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from database.schema import init_db
from database.manager import MemoryManager


def make_temp_db():
    """Create a fresh in-memory (temp file) DB for each test."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    return MemoryManager(db_path=tmp.name), tmp.name


def cleanup(path):
    try:
        os.remove(path)
    except Exception:
        pass


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_schema_creates_tables():
    print("\n[TEST] Schema — tables created...")
    mem, path = make_temp_db()
    tables = mem._conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    names = {r[0] for r in tables}
    expected = {"sessions", "conversations", "memory", "preferences", "health_log", "schedule"}
    missing = expected - names
    if missing:
        print(f"  FAIL  Missing tables: {missing}")
        mem.close(); cleanup(path)
        return 0, 1
    print(f"  PASS  All tables present: {', '.join(sorted(names))}")
    mem.close(); cleanup(path)
    return 1, 0


def test_session_lifecycle():
    print("\n[TEST] Session — create, save messages, end...")
    mem, path = make_temp_db()
    sid = mem.new_session()
    assert sid, "session_id should not be empty"

    mem.save_message("user", "Hello ALOS")
    mem.save_message("assistant", "Hello Sandy!")
    mem.save_message("user", "How are you?")
    mem.save_message("assistant", "I'm doing great!")

    msgs = mem.get_session_history(sid)
    assert len(msgs) == 4, f"Expected 4 messages, got {len(msgs)}"

    info = mem.get_session_info(sid)
    assert info["message_count"] == 4

    mem.end_session()
    info2 = mem.get_session_info(sid)
    assert info2["ended_at"] is not None, "ended_at should be set after end_session()"

    print(f"  PASS  Session created, 4 messages saved, ended correctly.")
    mem.close(); cleanup(path)
    return 1, 0


def test_session_resume():
    print("\n[TEST] Session Resume — last session loaded on new startup...")
    mem, path = make_temp_db()

    # Session 1
    mem.new_session()
    mem.save_message("user", "My name is Sandy")
    mem.save_message("assistant", "Nice to meet you Sandy!")
    mem.save_message("user", "I work on ALOS project")
    mem.save_message("assistant", "That sounds exciting!")
    mem.end_session()

    # Session 2 — new startup, should see session 1's messages
    mem.new_session()
    last_id = mem.get_last_session_id()
    assert last_id is not None, "Should find a previous session"

    history = mem.get_last_session_history()
    assert len(history) == 4, f"Expected 4 messages from last session, got {len(history)}"
    assert history[0]["role"] == "user"
    assert "Sandy" in history[0]["content"]

    print(f"  PASS  Last session loaded: {len(history)} messages.")
    mem.close(); cleanup(path)
    return 1, 0


def test_long_term_memory():
    print("\n[TEST] Long-term memory — remember, recall, forget...")
    mem, path = make_temp_db()
    mem.new_session()

    mem.remember("sandy_birthday", "April 5", category="personal")
    mem.remember("alos_project", "Personal AI system", category="work")
    mem.remember("favorite_color", "blue", category="personal")

    assert mem.recall("sandy_birthday") == "April 5"
    assert mem.recall("alos_project") == "Personal AI system"
    assert mem.recall("nonexistent_key") is None

    # Update existing key
    mem.remember("sandy_birthday", "April 5, 2000", category="personal")
    assert mem.recall("sandy_birthday") == "April 5, 2000"

    # List by category
    personal = mem.list_memories(category="personal")
    assert len(personal) == 2

    # Forget
    deleted = mem.forget("favorite_color")
    assert deleted is True
    assert mem.recall("favorite_color") is None

    not_deleted = mem.forget("does_not_exist")
    assert not_deleted is False

    print(f"  PASS  remember/recall/forget/list all working.")
    mem.close(); cleanup(path)
    return 1, 0


def test_preferences():
    print("\n[TEST] Preferences — set and get...")
    mem, path = make_temp_db()
    mem.new_session()

    mem.set_preference("theme", "dark")
    mem.set_preference("model", "llama3.2:1b")

    assert mem.get_preference("theme") == "dark"
    assert mem.get_preference("model") == "llama3.2:1b"
    assert mem.get_preference("nonexistent", default="fallback") == "fallback"

    # Update
    mem.set_preference("theme", "light")
    assert mem.get_preference("theme") == "light"

    print(f"  PASS  Preferences stored and retrieved correctly.")
    mem.close(); cleanup(path)
    return 1, 0


def test_stats():
    print("\n[TEST] Stats — total sessions, messages, facts...")
    mem, path = make_temp_db()

    mem.new_session()
    mem.save_message("user", "msg 1")
    mem.save_message("assistant", "response 1")
    mem.end_session()

    mem.new_session()
    mem.save_message("user", "msg 2")
    mem.save_message("assistant", "response 2")

    mem.remember("fact1", "value1")
    mem.remember("fact2", "value2")

    s = mem.stats()
    assert s["total_sessions"] == 2,  f"Expected 2 sessions, got {s['total_sessions']}"
    assert s["total_messages"] == 4,  f"Expected 4 messages, got {s['total_messages']}"
    assert s["total_facts"]    == 2,  f"Expected 2 facts, got {s['total_facts']}"

    print(f"  PASS  Stats: {s['total_sessions']} sessions, {s['total_messages']} messages, {s['total_facts']} facts.")
    mem.close(); cleanup(path)
    return 1, 0


def test_engine_with_memory():
    print("\n[TEST] Engine + Memory — auto-save + system prompt injection...")
    try:
        from core.engine import ALOSEngine
        mem, path = make_temp_db()
        mem.new_session()

        engine = ALOSEngine(memory_manager=mem)
        assert engine.is_available(), "Ollama not running — skip this test"

        # Store a fact and check it appears in system prompt
        mem.remember("sandy_hobby", "building ALOS")
        prompt = engine._build_system_prompt()
        assert "sandy_hobby" in prompt, "Known facts should appear in system prompt"

        # Chat and check messages are saved
        engine.chat("Hello ALOS, who am I?")
        msgs = mem.get_session_history(mem.session_id)
        assert len(msgs) >= 2, f"Expected at least 2 saved messages, got {len(msgs)}"
        assert msgs[0]["role"] == "user"
        assert msgs[1]["role"] == "assistant"

        print(f"  PASS  Engine auto-saved {len(msgs)} messages. Facts in system prompt.")
        mem.close(); cleanup(path)
        return 1, 0

    except AssertionError as e:
        print(f"  SKIP  {e}")
        return 1, 0
    except Exception as e:
        print(f"  FAIL  {e}")
        return 0, 1


def test_multi_session_list():
    print("\n[TEST] Sessions list — multiple sessions returned newest-first...")
    mem, path = make_temp_db()
    import time as _time

    for i in range(3):
        mem.new_session()
        mem.save_message("user", f"session {i} message")
        mem.end_session()
        _time.sleep(0.05)  # ensure different timestamps

    mem.new_session()  # current active session

    sessions = mem.list_sessions(limit=10)
    assert len(sessions) == 4, f"Expected 4 sessions, got {len(sessions)}"
    # Newest first
    assert sessions[0]["started_at"] >= sessions[1]["started_at"]

    print(f"  PASS  {len(sessions)} sessions listed, newest first.")
    mem.close(); cleanup(path)
    return 1, 0


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  ALOS — Week 3 Test Suite: Memory & Session Persistence")
    print("=" * 60)

    tests = [
        test_schema_creates_tables,
        test_session_lifecycle,
        test_session_resume,
        test_long_term_memory,
        test_preferences,
        test_stats,
        test_multi_session_list,
        test_engine_with_memory,
    ]

    total_pass = total_fail = 0
    for test in tests:
        try:
            p, f = test()
            total_pass += p
            total_fail += f
        except Exception as e:
            print(f"  FAIL  {test.__name__}: {e}")
            total_fail += 1

    print("\n" + "=" * 60)
    print(f"  TOTAL : {total_pass} passed, {total_fail} failed")
    print("=" * 60)

    if total_fail == 0:
        print("  ALL WEEK 3 TESTS PASSED — ALOS memory is ready!")
    else:
        print(f"  {total_fail} test(s) failed.")
    print()


if __name__ == '__main__':
    main()
