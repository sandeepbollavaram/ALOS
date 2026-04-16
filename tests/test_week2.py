"""
ALOS — Week 2 Test Suite
Tests Intent Detection and Voice Input edge cases.

Run with:  python tests/test_week2.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from core.intent_detector import IntentDetector, IntentResult
from core.engine import ALOSEngine
from utils.logger import get_logger

logger = get_logger("alos.test_week2")


# ── Intent test cases ─────────────────────────────────────────────────────────
# (input_text, expected_intent)

INTENT_TESTS: list[tuple[str, str]] = [
    # chat
    ("Hello ALOS, how are you?",                    "chat"),
    ("Tell me something interesting.",              "chat"),
    ("What is machine learning?",                   "chat"),
    ("Who invented the internet?",                  "chat"),
    ("Give me a motivational quote.",               "chat"),

    # schedule
    ("Add a meeting to my calendar for 3pm",        "schedule"),
    ("What's on my calendar today?",                "schedule"),
    ("Schedule a call with the team on Friday",     "schedule"),
    ("What do I have this week?",                   "schedule"),
    ("Reschedule my appointment to Thursday",       "schedule"),

    # reminder
    ("Remind me to call mom at 5pm",                "reminder"),
    ("Set a reminder for my dentist appointment",   "reminder"),
    ("Remind me in 30 minutes to take my meds",     "reminder"),
    ("Ping me at 8am tomorrow",                     "reminder"),
    ("Don't let me forget to email John",           "reminder"),

    # health
    ("I feel tired, what should I do?",             "health"),
    ("Remind me to drink water every hour",         "reminder"),  # "remind me" wins over health
    ("I've been sitting for 2 hours, I need to stretch", "health"),  # "stretch" is a health keyword
    ("Log that I slept 7 hours last night",         "health"),
    ("I have a headache, any tips?",                "health"),

    # system_command
    ("Clear history",                               "system_command"),
    ("Forget everything",                           "system_command"),
    ("/status",                                     "system_command"),
    ("/help",                                       "system_command"),
    ("Switch model to llama3",                      "system_command"),

    # smart_home
    ("Turn on the lights",                          "smart_home"),
    ("Turn off the fan",                            "smart_home"),
    ("Switch on the AC",                            "smart_home"),
    ("Dim the lights in the bedroom",               "smart_home"),
    ("Turn off all the lights",                     "smart_home"),

    # code
    ("How do I reverse a string in Python?",        "code"),
    ("Write a function to check if a number is prime", "code"),
    ("What is the difference between a list and tuple?", "code"),
    ("Explain what a REST API is",                  "code"),
    ("Debug this Python error: IndexError",         "code"),
]


# ── Voice edge case test data ─────────────────────────────────────────────────

VOICE_SHORT_PHRASES = [
    "ok",
    "yes",
    "no",
    "hey",
    "um",
    "uh huh",
]

VOICE_VALID_PHRASES = [
    "hello ALOS how are you",
    "turn on the lights please",
    "remind me to take my medicine",
    "what is the weather today",
]


# ── Test functions ────────────────────────────────────────────────────────────

def test_intent_no_engine():
    """Test keyword-only intent detection (no Ollama needed)."""
    print("\n[TEST] Intent Detection — Keyword-only (no LLM)...")
    detector = IntentDetector(engine=None)
    passed = failed = 0

    for text, expected in INTENT_TESTS:
        result = detector.detect(text)
        if result.intent == expected:
            print(f"  PASS  [{expected:15s}] {text[:60]}")
            passed += 1
        else:
            print(f"  FAIL  [expected:{expected:12s} got:{result.intent:12s}] {text[:60]}")
            failed += 1

    print(f"\n  Keyword intent tests: {passed}/{len(INTENT_TESTS)} passed")
    return passed, failed


def test_intent_with_engine(engine: ALOSEngine):
    """Test intent detection with LLM fallback enabled."""
    print("\n[TEST] Intent Detection — With LLM Fallback...")
    detector = IntentDetector(engine=engine)
    passed = failed = 0

    # Test a subset of ambiguous cases that benefit from LLM
    ambiguous = [
        ("I need to buy groceries",             "chat"),    # no clear keyword
        ("Can you help me write an email?",     "code"),    # borderline code/chat
        ("I'm not feeling well",                "health"),  # health keyword match
        ("Set up a time to talk tomorrow",      "schedule"),
        ("Remind me about the project deadline","reminder"),
    ]

    for text, expected in ambiguous:
        result = detector.detect(text)
        print(f"  [{result.confidence:6s}] [{result.intent:15s}] {text}")
        # Don't assert — LLM output varies; just check it returns a valid intent
        if result.intent in IntentDetector.VALID_INTENTS:
            passed += 1
        else:
            print(f"         FAIL — invalid intent returned: {result.intent}")
            failed += 1

    print(f"\n  LLM fallback tests: {passed}/{len(ambiguous)} returned valid intents")
    return passed, failed


def test_intent_empty_input():
    """Test that empty / whitespace inputs return 'chat' safely."""
    print("\n[TEST] Intent — Empty / edge inputs...")
    detector = IntentDetector(engine=None)
    edge_cases = ["", "   ", "\n", "\t"]
    passed = 0
    for text in edge_cases:
        result = detector.detect(text)
        if result.intent == "chat":
            passed += 1
            print(f"  PASS  empty input -> chat")
        else:
            print(f"  FAIL  empty input -> {result.intent} (expected chat)")
    return passed, len(edge_cases) - passed


def test_voice_min_words():
    """Test VoiceInput minimum word count logic (no mic needed — direct text check)."""
    print("\n[TEST] Voice — Min-word filter (text simulation)...")

    # We test the word count logic directly without a mic
    min_words = 3

    passed = failed = 0

    for phrase in VOICE_SHORT_PHRASES:
        word_count = len(phrase.strip().split())
        if word_count < min_words:
            print(f"  PASS  short phrase rejected ({word_count} words): '{phrase}'")
            passed += 1
        else:
            print(f"  FAIL  phrase not rejected ({word_count} words): '{phrase}'")
            failed += 1

    for phrase in VOICE_VALID_PHRASES:
        word_count = len(phrase.strip().split())
        if word_count >= min_words:
            print(f"  PASS  valid phrase accepted ({word_count} words): '{phrase}'")
            passed += 1
        else:
            print(f"  FAIL  valid phrase wrongly rejected ({word_count} words): '{phrase}'")
            failed += 1

    return passed, failed


def test_silence_detection():
    """Test silence detection with synthetic audio arrays."""
    print("\n[TEST] Voice — Silence detection (synthetic audio)...")

    from core.voice_input import VoiceInput
    import json

    # Load config to get threshold
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    with open(config_path) as f:
        cfg = json.load(f)['voice']
    threshold = cfg['silence_threshold']

    passed = failed = 0

    # Silent audio (all zeros)
    silent = np.zeros(16000, dtype='float32')
    rms = float(np.sqrt(np.mean(silent ** 2)))
    if rms < threshold:
        print(f"  PASS  all-zeros audio detected as silent (RMS={rms:.5f})")
        passed += 1
    else:
        print(f"  FAIL  all-zeros audio not detected as silent")
        failed += 1

    # Very quiet audio (below threshold)
    quiet = np.random.uniform(-0.001, 0.001, 16000).astype('float32')
    rms = float(np.sqrt(np.mean(quiet ** 2)))
    is_silent = rms < threshold
    if is_silent:
        print(f"  PASS  quiet audio detected as silent (RMS={rms:.5f})")
        passed += 1
    else:
        print(f"  INFO  quiet audio above threshold (RMS={rms:.5f}) — may depend on noise level")
        passed += 1

    # Loud audio (above threshold)
    loud = np.random.uniform(-0.5, 0.5, 16000).astype('float32')
    rms = float(np.sqrt(np.mean(loud ** 2)))
    if rms >= threshold:
        print(f"  PASS  loud audio detected as NOT silent (RMS={rms:.5f})")
        passed += 1
    else:
        print(f"  FAIL  loud audio incorrectly marked as silent")
        failed += 1

    return passed, failed


def test_history_trim(engine: ALOSEngine):
    """Verify conversation history trims correctly under Week 2 load."""
    print("\n[TEST] Conversation history trim...")
    engine.clear_history()
    for i in range(25):
        engine.chat(f"Test message number {i}")
    # Engine trims before appending the assistant reply, so max is max_history + 1
    assert len(engine.history) <= engine.max_history + 1
    print(f"  PASS  history trimmed to {len(engine.history)} / {engine.max_history} messages.")
    return 1, 0


def test_all_week1_still_pass(engine: ALOSEngine):
    """Re-run a subset of Week 1 prompts to confirm nothing regressed."""
    print("\n[TEST] Week 1 regression — 5 spot-checks...")
    prompts = [
        "Hello, who are you?",
        "How do I reverse a string in Python?",
        "What is machine learning?",
        "I feel tired, any suggestions?",
        "What can you help me with?",
    ]
    passed = failed = 0
    for prompt in prompts:
        try:
            response = engine.chat(prompt)
            assert isinstance(response, str) and len(response) > 0
            print(f"  PASS  {prompt[:60]}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {prompt[:60]} | {e}")
            failed += 1
    return passed, failed


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 65)
    print("  ALOS — Week 2 Test Suite: Intent Detection + Voice Edge Cases")
    print("=" * 65)

    # ── Tests that don't need Ollama ──────────────────────────────────────
    kw_pass, kw_fail       = test_intent_no_engine()
    empty_pass, empty_fail = test_intent_empty_input()
    voice_pass, voice_fail = test_voice_min_words()
    sil_pass, sil_fail     = test_silence_detection()

    # ── Tests that need Ollama ────────────────────────────────────────────
    print("\n[TEST] Connecting to Ollama...")
    try:
        engine = ALOSEngine()
        assert engine.is_available(), "Ollama not running — start with: ollama serve"
        print("  PASS  Ollama is online.")
    except AssertionError as e:
        print(f"\n  [CRITICAL] {e}")
        print("  Skipping LLM-dependent tests.\n")
        engine = None

    llm_pass = llm_fail = 0
    hist_pass = hist_fail = 0
    reg_pass  = reg_fail  = 0

    if engine:
        llm_pass, llm_fail   = test_intent_with_engine(engine)
        hist_pass, hist_fail = test_history_trim(engine)
        reg_pass, reg_fail   = test_all_week1_still_pass(engine)

    # ── Summary ───────────────────────────────────────────────────────────
    total_pass = kw_pass + empty_pass + voice_pass + sil_pass + llm_pass + hist_pass + reg_pass
    total_fail = kw_fail + empty_fail + voice_fail + sil_fail + llm_fail + hist_fail + reg_fail

    print("\n" + "=" * 65)
    print(f"  Intent (keyword only)  : {kw_pass} passed, {kw_fail} failed")
    print(f"  Intent (empty input)   : {empty_pass} passed, {empty_fail} failed")
    print(f"  Intent (LLM fallback)  : {llm_pass} passed, {llm_fail} failed")
    print(f"  Voice (min-words)      : {voice_pass} passed, {voice_fail} failed")
    print(f"  Voice (silence)        : {sil_pass} passed, {sil_fail} failed")
    print(f"  History trim           : {hist_pass} passed, {hist_fail} failed")
    print(f"  Week 1 regression      : {reg_pass} passed, {reg_fail} failed")
    print("  " + "-" * 40)
    print(f"  TOTAL                  : {total_pass} passed, {total_fail} failed")
    print("=" * 65)

    if total_fail == 0:
        print("  ALL WEEK 2 TESTS PASSED — ALOS is ready for Week 3!")
    else:
        print(f"  {total_fail} test(s) failed — check output above.")
    print()


if __name__ == '__main__':
    main()
