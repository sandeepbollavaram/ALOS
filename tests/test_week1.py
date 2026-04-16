"""
ALOS — Week 1 Test Suite
Tests the AI engine, TTS, and pipeline in text mode (no mic needed).
Run with:  python tests/test_week1.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.engine import ALOSEngine
from core.voice_output import VoiceOutput
from utils.logger import get_logger

logger = get_logger("alos.test_week1")

TEST_PROMPTS = [
    # Greetings
    "Hello, who are you?",
    "Good morning ALOS!",
    "Hey ALOS, are you there?",
    # Personal assistant
    "What can you help me with?",
    "What are your main features?",
    "My name is Sandy, remember that.",
    # Planning
    "Help me plan my day.",
    "What should I work on first today?",
    "I have a meeting at 3pm, remind me 30 minutes before.",
    # Coding
    "How do I reverse a string in Python?",
    "Explain what a REST API is in simple terms.",
    "What is the difference between a list and a tuple in Python?",
    # Health
    "I've been sitting for 2 hours, what should I do?",
    "Remind me to drink water every hour.",
    "I feel tired, any suggestions?",
    # General knowledge
    "What is machine learning?",
    "Explain WiFi in simple words.",
    "What is an ESP32 microcontroller?",
    # Commands
    "Clear history.",
    "Give me a motivational quote to start my day.",
    "What is today's date?",
]


def test_engine_available():
    print("\n[TEST] Checking if Ollama is reachable...")
    engine = ALOSEngine()
    assert engine.is_available(), "Ollama is not running! Run: ollama serve"
    print("       PASS — Ollama is online.")
    return engine


def test_all_prompts(engine: ALOSEngine):
    print(f"\n[TEST] Running {len(TEST_PROMPTS)} prompt tests...\n")
    passed = failed = 0

    for i, prompt in enumerate(TEST_PROMPTS, 1):
        try:
            response = engine.chat(prompt)
            assert isinstance(response, str) and len(response) > 0
            print(f"  [{i:02d}] PASS")
            print(f"        Sandy: {prompt}")
            print(f"        ALOS : {response[:120]}{'...' if len(response) > 120 else ''}\n")
            passed += 1
        except Exception as e:
            print(f"  [{i:02d}] FAIL — {prompt} | Error: {e}\n")
            failed += 1

    return passed, failed


def test_history_trim(engine: ALOSEngine):
    print("\n[TEST] Testing conversation history trim...")
    engine.clear_history()
    for i in range(25):
        engine.chat(f"Test message number {i}")
    assert len(engine.history) <= engine.max_history
    print(f"       PASS — history trimmed to {len(engine.history)} messages.")


def test_tts():
    print("\n[TEST] Testing ALOS Text-to-Speech...")
    vo = VoiceOutput()
    try:
        vo.speak("ALOS week one test complete. All systems nominal.", block=True)
        print("       PASS — ALOS TTS spoke successfully.")
        return True
    except Exception as e:
        print(f"       FAIL — {e}")
        return False


def main():
    print("=" * 60)
    print("  ALOS — Week 1 Test Suite")
    print("=" * 60)

    try:
        engine = test_engine_available()
    except AssertionError as e:
        print(f"\n[CRITICAL] {e}")
        sys.exit(1)

    passed, failed = test_all_prompts(engine)
    test_history_trim(engine)
    tts_ok = test_tts()

    print("\n" + "=" * 60)
    print(f"  Prompt tests : {passed} passed, {failed} failed")
    print(f"  History trim : PASS")
    print(f"  TTS          : {'PASS' if tts_ok else 'FAIL'}")
    print("=" * 60)

    if failed == 0 and tts_ok:
        print("  ALL WEEK 1 TESTS PASSED — ALOS is ready for Week 2!")
    else:
        print("  Some tests failed — check logs above.")
    print()


if __name__ == '__main__':
    main()
