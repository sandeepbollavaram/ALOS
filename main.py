"""
ALOS — Main Entry Point
========================
Usage:
    python main.py              # Full voice mode (mic + TTS)
    python main.py --text       # Text-only mode (no mic — great for testing)
    python main.py --test       # Run system diagnostics and exit
    python main.py --model phi3 # Use a different local Ollama model
"""

import sys
import os
import argparse
import json

sys.path.insert(0, os.path.dirname(__file__))

from utils.logger import get_logger

logger = get_logger("alos.main")

BANNER = """
 █████╗ ██╗      ██████╗ ███████╗
██╔══██╗██║     ██╔═══██╗██╔════╝
███████║██║     ██║   ██║███████╗
██╔══██║██║     ██║   ██║╚════██║
██║  ██║███████╗╚██████╔╝███████║
╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚══════╝

  A  L  O  S
  Personal & Professional AI System
  Phase 1 — Week 1  |  Developer: Sandy Bollavram
"""


def parse_args():
    p = argparse.ArgumentParser(description="ALOS — AI System")
    p.add_argument('--text',  action='store_true', help='Text-only mode (no mic)')
    p.add_argument('--test',  action='store_true', help='Run system diagnostics')
    p.add_argument('--model', type=str, default=None, help='Ollama model name')
    return p.parse_args()


def run_diagnostics():
    """Check every ALOS component is installed and reachable."""
    print("\n" + "="*55)
    print("  ALOS — System Diagnostics")
    print("="*55)

    results = {}

    # 1. Ollama
    print("\n[1/4] Checking Ollama...")
    try:
        from core.engine import ALOSEngine
        engine = ALOSEngine()
        if engine.is_available():
            models = engine.list_models()
            print(f"      [PASS] Ollama running. Models: {models}")
            results['ollama'] = True
        else:
            print("      [FAIL] Ollama not reachable. Run:  ollama serve")
            results['ollama'] = False
    except Exception as e:
        print(f"      [FAIL] {e}")
        results['ollama'] = False

    # 2. Whisper
    print("\n[2/4] Checking Whisper (Speech-to-Text)...")
    try:
        import faster_whisper
        print("      [PASS] Whisper installed.")
        results['whisper'] = True
    except ImportError:
        print("      [FAIL] Run:  pip install openai-whisper")
        results['whisper'] = False

    # 3. TTS
    print("\n[3/4] Checking Text-to-Speech (pyttsx3)...")
    try:
        import pyttsx3
        e = pyttsx3.init()
        voices = e.getProperty('voices')
        print(f"      [PASS] pyttsx3 ready. {len(voices)} voice(s) found.")
        results['tts'] = True
    except Exception as e:
        print(f"      [FAIL] {e}")
        results['tts'] = False

    # 4. Microphone
    print("\n[4/4] Checking microphone (sounddevice)...")
    try:
        import sounddevice as sd
        devs = [d for d in sd.query_devices() if d['max_input_channels'] > 0]
        print(f"      [PASS] sounddevice ready. {len(devs)} input device(s).")
        results['mic'] = True
    except Exception as e:
        print(f"      [FAIL] {e}")
        results['mic'] = False

    passed = sum(results.values())
    total  = len(results)
    print("\n" + "="*55)
    print(f"  Result: {passed}/{total} checks passed")
    if passed == total:
        print("  Status: ALL SYSTEMS GO — run: python main.py")
    else:
        print("  Status: Some components need attention (see above)")
    print("="*55 + "\n")
    return passed == total


def main():
    print(BANNER)
    args = parse_args()

    if args.test:
        success = run_diagnostics()
        sys.exit(0 if success else 1)

    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    with open(config_path) as f:
        config = json.load(f)

    if args.model:
        config['ai']['model'] = args.model
        print(f"Using model: {args.model}")

    voice_mode = not args.text
    if not voice_mode:
        print("TEXT MODE — type your messages below.\n")

    try:
        from core.pipeline import ALOSPipeline
        pipeline = ALOSPipeline(voice_mode=voice_mode)
        pipeline.run_loop()
    except KeyboardInterrupt:
        print("\nALOS shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\n[ERROR] {e}")
        print("Run  python main.py --test  to diagnose.")
        sys.exit(1)


if __name__ == '__main__':
    main()
