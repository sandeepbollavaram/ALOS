"""
ALOS — Voice CLI
Full voice interface with live visual feedback.

Run: python voice_cli.py

Shows:
  - "Listening..." spinner while mic records
  - Transcription displayed immediately after hearing
  - "Thinking..." spinner while ALOS processes
  - ALOS response printed AND spoken aloud
  - Intent label for every message
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))

from rich.console import Console
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner
from rich.rule import Rule
from rich.theme import Theme

theme = Theme({
    "alos"   : "bold cyan",
    "sandy"  : "bold white",
    "dim"    : "dim white",
    "success": "bold green",
    "error"  : "bold red",
    "warn"   : "bold yellow",
    "label"  : "bold blue",
    "accent" : "cyan",
    "mic"    : "bold magenta",
    "intent.chat"           : "dim cyan",
    "intent.schedule"       : "dim green",
    "intent.reminder"       : "dim yellow",
    "intent.health"         : "dim magenta",
    "intent.system_command" : "dim blue",
    "intent.smart_home"     : "dim red",
    "intent.code"           : "dim white",
    "intent.planner"        : "dim cyan",
})

console = Console(theme=theme, highlight=False)

INTENT_ICONS = {
    "chat"           : "chat",
    "schedule"       : "schedule",
    "reminder"       : "reminder",
    "health"         : "health",
    "system_command" : "system",
    "smart_home"     : "smart home",
    "code"           : "code",
    "planner"        : "planner",
}

BANNER = """
 █████╗ ██╗      ██████╗ ███████╗
██╔══██╗██║     ██╔═══██╗██╔════╝
███████║██║     ██║   ██║███████╗
██╔══██║██║     ██║   ██║╚════██║
██║  ██║███████╗╚██████╔╝███████║
╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚══════╝"""


def show_banner():
    console.print(f"[alos]{BANNER}[/alos]")
    console.print()
    console.print("  [accent]A L O S[/accent]  —  Voice Mode")
    console.print("  [dim]Say something clearly. Ctrl+C to exit.[/dim]")
    console.print()
    console.rule(style="cyan")
    console.print()


def speak_now(voice_out, text):
    """Speak on the main thread — required for pyttsx3 on Windows."""
    console.print(f"  [dim]Speaking...[/dim]")
    voice_out.speak(text, block=True)
    console.print(f"  [dim]Done.[/dim]")
    console.print()


def run_voice_cli():
    show_banner()

    # ── Load engine, detector, voice ──────────────────────────────────────
    from core.engine import ALOSEngine
    from core.intent_detector import IntentDetector
    from core.router import IntentRouter
    from core.voice_input import VoiceInput
    from core.voice_output import VoiceOutput
    from database.manager import MemoryManager

    console.print("  [dim]Initialising ALOS...[/dim]")

    memory = MemoryManager()
    memory.new_session()

    engine   = ALOSEngine(memory_manager=memory)
    if not engine.is_available():
        console.print("[error]  Ollama is not running![/error]")
        console.print("  Run: [accent]ollama serve[/accent]")
        sys.exit(1)

    detector = IntentDetector(engine=engine)
    router   = IntentRouter(engine=engine, memory=memory)

    console.print("  [dim]Loading Whisper speech model (first time is slow)...[/dim]")
    voice_in = VoiceInput()

    console.print("  [dim]Initialising TTS...[/dim]")
    try:
        voice_out = VoiceOutput()
        tts_ok = True
    except Exception as e:
        console.print(f"  [warn]TTS unavailable ({e}) — text only mode.[/warn]")
        voice_out = None
        tts_ok = False

    console.print(f"  [success]ALOS online.[/success]  "
                  f"Model: [accent]{engine.model}[/accent]  |  "
                  f"TTS: [{'success' if tts_ok else 'warn'}]{'on' if tts_ok else 'off'}[/{'success' if tts_ok else 'warn'}]")
    console.print()
    console.rule(style="dim")
    console.print()

    # Shared alert callback for reminders and planner health check-ins
    def _alert(msg: str):
        console.print(f"\n  [warn]  ALERT:[/warn] [accent]{msg}[/accent]\n")
        if voice_out:
            speak_now(voice_out, msg)

    router.start_reminder_service(alert_callback=_alert)
    planner = router.start_planner(alert_callback=_alert)

    # Morning briefing as startup greeting
    if planner:
        briefing = planner.morning_briefing()
        console.print(f"[alos]  ALOS  >[/alos] {briefing}")
    else:
        console.print(f"[alos]  ALOS  >[/alos] ALOS online. Hello Sandy, I am listening.")
        briefing = "ALOS online. Hello Sandy, I am listening."
    console.print()
    if voice_out:
        speak_now(voice_out, briefing)

    record_duration = voice_in.record_duration  # from config (6s)

    while True:
        try:
            # ── STEP 1: Listening spinner ─────────────────────────────────
            audio = None
            with Live(
                Spinner("point", text=Text(
                    f"  Listening...  (speak now, {record_duration}s window)",
                    style="mic"
                )),
                console=console,
                refresh_per_second=10,
                transient=True,
            ):
                import sounddevice as sd
                import numpy as np
                audio = sd.rec(
                    int(record_duration * voice_in.sample_rate),
                    samplerate=voice_in.sample_rate,
                    channels=1,
                    dtype='float32'
                )
                sd.wait()
                audio = audio.flatten()

            rms = float(np.sqrt(np.mean(audio ** 2)))

            # ── STEP 2: Silence check ─────────────────────────────────────
            if rms < voice_in.silence_threshold:
                console.print(f"  [dim]( silence detected — RMS {rms:.4f} < {voice_in.silence_threshold} )[/dim]")
                console.print()
                continue

            # ── STEP 3: Transcribing spinner ──────────────────────────────
            transcript = ""
            with Live(
                Spinner("dots", text=Text("  Transcribing...", style="dim")),
                console=console,
                refresh_per_second=10,
                transient=True,
            ):
                import tempfile, soundfile as sf
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp_path = tmp.name
                sf.write(tmp_path, audio, voice_in.sample_rate)
                segments, _ = voice_in._model.transcribe(
                    tmp_path, language=voice_in.language, beam_size=5
                )
                transcript = " ".join(seg.text for seg in segments).strip()
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

            # ── STEP 4: Show transcription ────────────────────────────────
            if not transcript:
                console.print("  [dim]( could not transcribe — please speak clearly )[/dim]")
                console.print()
                continue

            word_count = len(transcript.split())
            if word_count < voice_in.min_words:
                console.print(f"[sandy]  Sandy >[/sandy] [dim]{transcript}[/dim]")
                console.print(f"  [warn]( too short — {word_count} word(s), need {voice_in.min_words} )[/warn]")
                console.print()
                continue

            # Show Sandy's voice input
            console.print(f"[sandy]  Sandy >[/sandy] {transcript}")

            # ── STEP 5: Check for exit commands ──────────────────────────
            cmd = transcript.lower().strip()
            if any(w in cmd for w in ['exit', 'quit', 'stop', 'goodbye', 'shut down', 'go offline']):
                farewell = "Goodbye Sandy. ALOS going offline."
                console.print()
                console.print(f"[alos]  ALOS  >[/alos] {farewell}")
                console.print()
                console.rule(style="dim")
                if voice_out:
                    voice_out.speak(farewell)
                break

            if any(w in cmd for w in ['clear history', 'forget everything', 'start over']):
                engine.clear_history()
                msg = "Memory cleared. Starting fresh."
                console.print(f"[alos]  ALOS  >[/alos] [dim]{msg}[/dim]")
                console.print()
                if voice_out:
                    speak_now(voice_out,msg)
                continue

            # ── STEP 6: Intent detection ──────────────────────────────────
            intent_result = detector.detect(transcript)

            # ── STEP 7: Thinking spinner + AI response ────────────────────
            response = ""
            elapsed = 0.0
            with Live(
                Spinner("dots", text=Text("  ALOS is thinking...", style="dim")),
                console=console,
                refresh_per_second=10,
                transient=True,
            ):
                start  = time.time()
                result = router.route(transcript, intent_result)
                elapsed = time.time() - start
                response = result.response

            # ── STEP 8: Show + speak response ─────────────────────────────
            console.print()
            console.print(f"[alos]  ALOS  >[/alos] {response}")
            console.print(f"  [dim]({elapsed:.1f}s  ·  {result.handler})[/dim]")

            # Intent label
            icon  = INTENT_ICONS.get(intent_result.intent, intent_result.intent)
            style = f"intent.{intent_result.intent}"
            console.print(f"  [{style}]intent: {icon}  ({intent_result.confidence})[/{style}]")
            console.print()

            # Speak response
            if voice_out:
                speak_now(voice_out,response)

        except KeyboardInterrupt:
            console.print()
            console.print(f"[alos]  ALOS  >[/alos] ALOS going offline. Goodbye Sandy.")
            console.print()
            console.rule(style="dim")
            if voice_out:
                voice_out.speak("Goodbye Sandy.")
            break
        except Exception as e:
            console.print(f"[error]  Error: {e}[/error]")
            console.print()
            time.sleep(1)

    router.stop_all()
    memory.close()


if __name__ == '__main__':
    import os
    run_voice_cli()
