"""
ALOS — Live Voice Diagnostic
Pinpoints exactly why voice input is not responding.

Run with:  python tests/test_voice_live.py
"""

import sys
import os
import json
import tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Load config
config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
with open(config_path) as f:
    cfg = json.load(f)['voice']

SAMPLE_RATE       = cfg['sample_rate']        # 16000
RECORD_DURATION   = cfg['record_duration']    # 6s
SILENCE_THRESHOLD = cfg['silence_threshold']  # 0.01
MIN_WORDS         = cfg.get('min_words', 3)   # 3


def sep(title=""):
    print("\n" + "="*55)
    if title:
        print(f"  {title}")
        print("="*55)


# ── Step 1: List mic devices ──────────────────────────────────────────────────
def check_devices():
    sep("STEP 1 — Microphone Devices")
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        default_input = sd.default.device[0]
        print(f"\n  Default input device index: {default_input}")
        print()
        for i, d in enumerate(devices):
            if d['max_input_channels'] > 0:
                marker = " <-- DEFAULT" if i == default_input else ""
                print(f"  [{i:2d}] {d['name'][:50]}{marker}")
        return sd, default_input
    except Exception as e:
        print(f"  [FAIL] sounddevice error: {e}")
        print("  Fix:  pip install sounddevice")
        sys.exit(1)


# ── Step 2: Record and measure RMS ────────────────────────────────────────────
def check_rms(sd):
    sep("STEP 2 — Record 3 seconds & check RMS level")
    print(f"\n  Silence threshold in config: {SILENCE_THRESHOLD}")
    print(f"  Recording {RECORD_DURATION}s from default mic...")
    print("  >>> SPEAK NOW <<<\n")

    audio = sd.rec(
        int(RECORD_DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='float32'
    )
    sd.wait()
    audio = audio.flatten()

    rms = float(np.sqrt(np.mean(audio ** 2)))
    peak = float(np.max(np.abs(audio)))

    print(f"  RMS level  : {rms:.5f}")
    print(f"  Peak level : {peak:.5f}")
    print(f"  Threshold  : {SILENCE_THRESHOLD}")

    if rms < SILENCE_THRESHOLD:
        print(f"\n  [PROBLEM] Audio is BELOW silence threshold!")
        print(f"  ALOS thinks you are silent and skips transcription.")
        print(f"  Fix options:")
        print(f"    A) Speak louder / move mic closer")
        print(f"    B) Lower threshold in config.json:")
        print(f'       "silence_threshold": {rms * 0.5:.5f}')
    else:
        print(f"\n  [OK] Audio is ABOVE silence threshold — mic is working.")

    return audio, rms >= SILENCE_THRESHOLD


# ── Step 3: Transcribe ────────────────────────────────────────────────────────
def check_transcription(audio):
    sep("STEP 3 — Transcription (faster-whisper)")
    print(f"\n  Transcribing recorded audio...")

    try:
        from faster_whisper import WhisperModel
        import soundfile as sf

        model = WhisperModel(cfg['whisper_model'], device="cpu", compute_type="int8")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        sf.write(tmp_path, audio, SAMPLE_RATE)

        segments, info = model.transcribe(tmp_path, language=cfg['language'], beam_size=5)
        text = " ".join(seg.text for seg in segments).strip()
        os.remove(tmp_path)

        print(f"\n  Transcribed text : '{text}'")
        word_count = len(text.split()) if text else 0
        print(f"  Word count       : {word_count}")
        print(f"  Min words needed : {MIN_WORDS}")

        if not text:
            print(f"\n  [PROBLEM] Transcription is EMPTY.")
            print(f"  Whisper heard nothing meaningful.")
            print(f"  Fix: Speak clearly during the recording window.")
        elif word_count < MIN_WORDS:
            print(f"\n  [PROBLEM] Too few words ({word_count} < {MIN_WORDS}).")
            print(f"  ALOS rejects short transcriptions and asks you to repeat.")
            print(f"  Fix options:")
            print(f"    A) Speak longer sentences (at least {MIN_WORDS} words)")
            print(f'    B) Lower min_words in config.json: "min_words": 1')
        else:
            print(f"\n  [OK] Transcription passed — ALOS would process this.")

        return text

    except ImportError:
        print("  [FAIL] faster-whisper not installed.")
        print("  Fix:  pip install faster-whisper")
        return ""
    except Exception as e:
        print(f"  [FAIL] Transcription error: {e}")
        return ""


# ── Step 4: Intent detection ──────────────────────────────────────────────────
def check_intent(text):
    if not text or len(text.split()) < MIN_WORDS:
        return
    sep("STEP 4 — Intent Detection")
    from core.intent_detector import IntentDetector
    detector = IntentDetector(engine=None)
    result = detector.detect(text)
    print(f"\n  Intent     : {result.intent}")
    print(f"  Confidence : {result.confidence}")
    if result.matched_keywords:
        print(f"  Keywords   : {', '.join(result.matched_keywords)}")
    print(f"\n  [OK] Intent detected — ALOS would route to [{result.intent}] handler.")


# ── Summary ───────────────────────────────────────────────────────────────────
def summary(rms_ok, text):
    sep("SUMMARY")
    word_count = len(text.split()) if text else 0
    checks = [
        ("Mic detected audio (RMS above threshold)", rms_ok),
        ("Transcription not empty",                  bool(text)),
        ("Word count >= min_words",                  word_count >= MIN_WORDS),
    ]
    all_ok = True
    for label, ok in checks:
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label}")
        if not ok:
            all_ok = False

    print()
    if all_ok:
        print("  All checks passed — voice pipeline should work.")
        print("  If still not responding, check TTS (is audio output muted?)")
        print("  Run:  python main.py --test")
    else:
        print("  Fix the FAIL items above, then re-run:  python tests/test_voice_live.py")
    print()


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n  ALOS — Voice Diagnostic")
    print("  This will record your mic once and show what ALOS hears.\n")

    sd, default_input = check_devices()
    audio, rms_ok     = check_rms(sd)
    text              = check_transcription(audio)
    check_intent(text)
    summary(rms_ok, text)
