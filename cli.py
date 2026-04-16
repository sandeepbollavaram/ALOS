"""
ALOS — CLI Interface
Run: python cli.py

Features:
  - Type / to get a command dropdown with autocomplete
  - Arrow keys to navigate, Tab or Enter to select
  - Up/Down arrow = history
  - All Week 1-3 features: streaming, intent, memory, sessions, facts
"""

import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

# ── Rich (output) ─────────────────────────────────────────────────────────────
from rich.console import Console
from rich.text import Text
from rich.table import Table
from rich.live import Live
from rich.spinner import Spinner
from rich.rule import Rule
from rich.theme import Theme
from rich import box

# ── prompt_toolkit (input with dropdown) ─────────────────────────────────────
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.styles import Style as PTStyle
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.formatted_text import HTML

# ── Theme ─────────────────────────────────────────────────────────────────────
theme = Theme({
    "alos"    : "bold cyan",
    "sandy"   : "bold white",
    "dim"     : "dim white",
    "success" : "bold green",
    "error"   : "bold red",
    "warn"    : "bold yellow",
    "label"   : "bold blue",
    "accent"  : "cyan",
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

BANNER = """
 █████╗ ██╗      ██████╗ ███████╗
██╔══██╗██║     ██╔═══██╗██╔════╝
███████║██║     ██║   ██║███████╗
██╔══██║██║     ██║   ██║╚════██║
██║  ██║███████╗╚██████╔╝███████║
╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚══════╝"""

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

# ── All slash commands with descriptions ──────────────────────────────────────
SLASH_COMMANDS: dict[str, str] = {
    "/help"     : "Show all commands",
    "/brief"    : "Morning briefing — today's schedule + tasks + health tip",
    "/tasks"    : "Show all pending tasks",
    "/done"     : "Mark a task complete:  /done <task name>",
    "/eod"      : "End of day summary",
    "/sessions" : "List recent conversations",
    "/history"  : "Show messages in this session",
    "/remember" : "Store a fact:  /remember <key> <value>",
    "/recall"   : "Retrieve a fact:  /recall <key>",
    "/memories" : "List all stored facts",
    "/forget"   : "Delete a fact:  /forget <key>",
    "/intent"   : "Test intent detection:  /intent <text>",
    "/model"    : "Switch model",
    "/models"   : "List available Ollama models",
    "/status"   : "Show system status",
    "/clear"    : "Clear in-memory conversation history",
}


# ── prompt_toolkit completer ──────────────────────────────────────────────────

class ALOSCompleter(Completer):
    """
    Shows a dropdown when the user types /.
    Also completes fact keys after /recall and /forget.
    """
    def __init__(self, memory=None):
        self._memory = memory

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor

        # ── /recall <key>  and  /forget <key>  → complete stored fact keys ──
        for prefix in ("/recall ", "/forget "):
            if text.lower().startswith(prefix):
                typed = text[len(prefix):]
                if self._memory:
                    for f in self._memory.list_memories():
                        k = f["key"]
                        if k.startswith(typed):
                            yield Completion(
                                k[len(typed):],
                                display=k,
                                display_meta=f["value"][:40],
                            )
                return

        # ── Any /... → complete command names ────────────────────────────────
        if text.startswith("/"):
            for cmd, desc in SLASH_COMMANDS.items():
                if cmd.startswith(text):
                    yield Completion(
                        cmd[len(text):],   # only the missing suffix
                        display=HTML(f"<b>{cmd}</b>"),
                        display_meta=desc,
                    )


# ── prompt_toolkit style (matches ALOS colour theme) ─────────────────────────
PT_STYLE = PTStyle.from_dict({
    "prompt"            : "bold #ffffff",
    "completion-menu.completion"         : "bg:#1a1a2e #aaaaaa",
    "completion-menu.completion.current" : "bg:#00bcd4 #000000 bold",
    "completion-menu.meta.current"       : "bg:#007a8a #ffffff",
    "completion-menu.meta"               : "bg:#111122 #666666",
    "scrollbar.background"               : "bg:#1a1a2e",
    "scrollbar.button"                   : "bg:#00bcd4",
})


# ── Helpers ───────────────────────────────────────────────────────────────────

def _time_ago(iso_str: str) -> str:
    if not iso_str:
        return "unknown"
    try:
        dt = datetime.fromisoformat(iso_str)
        s  = int((datetime.now() - dt).total_seconds())
        if s < 60:     return f"{s}s ago"
        if s < 3600:   return f"{s//60}m ago"
        if s < 86400:  return f"{s//3600}h ago"
        return f"{s//86400}d ago"
    except Exception:
        return iso_str


def show_banner():
    console.print(f"[alos]{BANNER}[/alos]")
    console.print()
    console.print("  [accent]A L O S[/accent]  —  Personal & Professional AI System")
    console.print("  [dim]Phase 1 · Week 8  ·  Sandy Bollavram  ·  No API Keys[/dim]")
    console.print()
    console.rule(style="cyan")
    console.print()


def show_resume_banner(memory) -> bool:
    last_id = memory.get_last_session_id()
    if not last_id:
        return False
    info = memory.get_session_info(last_id)
    if not info:
        return False
    msgs    = memory.get_session_history(last_id, limit=4)
    count   = info.get("message_count", 0)
    when    = _time_ago(info.get("started_at", ""))
    console.print(f"  [success]Resuming last conversation[/success]  [dim]({when}  ·  {count} messages)[/dim]")
    console.print()
    for m in msgs[-4:]:
        text = m["content"][:88] + ("..." if len(m["content"]) > 88 else "")
        if m["role"] == "user":
            console.print(f"  [dim]  Sandy ›[/dim] [dim]{text}[/dim]")
        else:
            console.print(f"  [dim]  ALOS  ›[/dim] [dim]{text}[/dim]")
    console.print()
    console.rule(style="dim")
    console.print()
    return True


def show_status(engine, memory=None):
    s = memory.stats() if memory else {}
    console.print(f"  [dim]Model          :[/dim] [accent]{engine.model}[/accent]")
    console.print(f"  [dim]Ollama         :[/dim] [success]online[/success]")
    console.print(f"  [dim]Intent Detector:[/dim] [success]online[/success]")
    console.print(f"  [dim]Memory (SQLite):[/dim] [success]online[/success]  "
                  f"[dim]{s.get('total_messages',0)} messages · "
                  f"{s.get('total_sessions',0)} sessions · "
                  f"{s.get('total_facts',0)} facts[/dim]")
    console.print(f"  [dim]Input          :[/dim] [accent]/ for commands  (dropdown)[/accent]")
    console.print()
    console.rule(style="dim")
    console.print()
    console.print("  [dim]Type your message or [accent]/[/accent] to see commands.  Ctrl+C to exit.[/dim]")
    console.print()


def show_sessions(memory, limit=10):
    rows = memory.list_sessions(limit=limit)
    if not rows:
        console.print("  [dim]No previous sessions.[/dim]\n")
        return
    t = Table(box=box.SIMPLE, show_header=True, header_style="label")
    t.add_column("#",        style="dim",    width=3)
    t.add_column("Session",  style="accent", width=22)
    t.add_column("When",     style="dim",    width=12)
    t.add_column("Messages", style="dim",    width=9)
    t.add_column("Status",   style="dim",    width=8)
    for i, s in enumerate(rows, 1):
        active = not s.get("ended_at")
        t.add_row(str(i), s["id"], _time_ago(s.get("started_at","")),
                  str(s.get("message_count",0)),
                  "[success]active[/success]" if active else "[dim]done[/dim]")
    console.print()
    console.print("  [label]Recent Sessions[/label]")
    console.print(t)


def show_history(memory, session_id, limit=20):
    msgs = memory.get_session_history(session_id, limit=limit)
    if not msgs:
        console.print("  [dim]No messages yet.[/dim]\n")
        return
    console.print()
    console.rule(style="dim")
    for m in msgs:
        ts = m.get("timestamp","")[-8:]
        if m["role"] == "user":
            console.print(f"  [dim]{ts}[/dim]  [sandy]Sandy ›[/sandy] {m['content']}")
        else:
            console.print(f"  [dim]{ts}[/dim]  [alos]ALOS  ›[/alos] {m['content']}")
    console.rule(style="dim")
    console.print()


def print_intent(r):
    icon  = INTENT_ICONS.get(r.intent, r.intent)
    style = f"intent.{r.intent}"
    console.print(f"  [{style}]intent: {icon}  ({r.confidence})[/{style}]")
    console.print()


# ── Main CLI loop ─────────────────────────────────────────────────────────────

def run_cli():
    show_banner()

    from core.engine import ALOSEngine
    from core.intent_detector import IntentDetector
    from core.router import IntentRouter
    from database.manager import MemoryManager

    memory   = MemoryManager()
    memory.new_session()
    engine   = ALOSEngine(memory_manager=memory)
    detector = IntentDetector(engine=engine)
    router   = IntentRouter(engine=engine, memory=memory)

    if not engine.is_available():
        console.print("[error]  Ollama is not running![/error]")
        console.print("  Run: [accent]ollama serve[/accent]")
        memory.close()
        sys.exit(1)

    # Alert callback — used by both reminder service and health check-ins
    def _alert(msg: str):
        console.print(f"\n  [warn]ALOS >[/warn] [accent]{msg}[/accent]\n")

    router.start_reminder_service(alert_callback=_alert)

    # Week 5: start day planner + health check-ins
    planner = router.start_planner(alert_callback=_alert)

    # Build input session with autocomplete
    completer = ALOSCompleter(memory=memory)
    session   = PromptSession(
        history    = InMemoryHistory(),
        completer  = completer,
        style      = PT_STYLE,
        complete_while_typing = True,
    )

    # Morning briefing on startup
    briefing = planner.morning_briefing()
    console.print(f"[alos]  ALOS  ›[/alos] {briefing}\n")
    console.print("  [dim]Type your message or [accent]/[/accent] for commands.  Ctrl+C to exit.[/dim]\n")

    try:
        while True:
            # ── Prompt with dropdown support ──────────────────────────────
            try:
                user_input = session.prompt("  Sandy › ").strip()
            except (EOFError, KeyboardInterrupt):
                raise KeyboardInterrupt

            if not user_input:
                continue

            cmd = user_input.lower().strip()

            # ── Unknown / command → warn instead of sending to AI ─────────
            if cmd.startswith("/") and not any(
                cmd == c or cmd.startswith(c + " ")
                for c in SLASH_COMMANDS
            ) and cmd not in ("exit", "quit", "stop", "bye", "goodbye",
                               "clear", "clear history", "forget everything"):
                console.print(f"  [warn]Unknown command '{cmd}'.  Type [accent]/[/accent] to see all commands.[/warn]\n")
                continue

            # ── Exit ──────────────────────────────────────────────────────
            if cmd in ("exit", "quit", "stop", "bye", "goodbye"):
                console.print(f"\n[alos]  ALOS  ›[/alos] Goodbye Sandy. ALOS going offline.\n")
                console.rule(style="dim")
                break

            # ── /clear ────────────────────────────────────────────────────
            if cmd in ("/clear", "clear", "clear history", "forget everything"):
                engine.clear_history()
                console.print(f"[alos]  ALOS  ›[/alos] [dim]In-memory history cleared.[/dim]\n")
                continue

            # ── /brief ───────────────────────────────────────────────────
            if cmd == "/brief":
                briefing = planner.morning_briefing()
                console.print(f"\n[alos]  ALOS  ›[/alos] {briefing}\n")
                continue

            # ── /tasks ───────────────────────────────────────────────────
            if cmd == "/tasks":
                tasks = planner.get_all_pending()
                if not tasks:
                    console.print("  [dim]No pending tasks. Say 'add task: <title>' to add one.[/dim]\n")
                else:
                    console.print()
                    console.print("  [label]Pending Tasks:[/label]")
                    for t in tasks:
                        badge = {"high": "[!]", "medium": "[ ]", "low": "[-]"}.get(t.get("priority","medium"), "[ ]")
                        due = f"  [dim](due {t['due_date']})[/dim]" if t.get("due_date") else ""
                        pri_style = "error" if t.get("priority") == "high" else "dim"
                        console.print(f"  [accent]{badge}[/accent] {t['title']}{due}")
                    console.print()
                continue

            # ── /done <task> ──────────────────────────────────────────────
            if cmd.startswith("/done"):
                title_frag = user_input[5:].strip()
                if not title_frag:
                    console.print("  [warn]Usage: /done <task name>[/warn]\n")
                else:
                    msg = planner.complete_task(title_frag)
                    console.print(f"[alos]  ALOS  ›[/alos] {msg}\n")
                continue

            # ── /eod ─────────────────────────────────────────────────────
            if cmd == "/eod":
                summary = planner.end_of_day_summary()
                console.print(f"\n[alos]  ALOS  ›[/alos] {summary}\n")
                continue

            # ── /help ─────────────────────────────────────────────────────
            if cmd == "/help":
                console.print()
                console.print("  [label]Commands  (type / for dropdown):[/label]")
                for c, desc in SLASH_COMMANDS.items():
                    console.print(f"  [accent]{c:<20}[/accent] [dim]{desc}[/dim]")
                console.print()
                continue

            # ── /sessions → interactive picker ───────────────────────────
            if cmd == "/sessions":
                from core.picker import pick
                rows = memory.list_sessions(limit=20)
                if not rows:
                    console.print("  [dim]No previous sessions.[/dim]\n")
                    continue
                items = []
                for s in rows:
                    active = not s.get("ended_at")
                    label  = s["id"]
                    meta   = f"{'ACTIVE' if active else 'done'}  ·  {_time_ago(s['started_at'])}  ·  {s['message_count']} msgs"
                    items.append((s["id"], label, meta))
                chosen = pick("Sessions  (Enter = resume & chat)", items)
                if chosen:
                    # Show the session's history
                    console.print(f"\n  [label]Session:[/label] [accent]{chosen[1]}[/accent]")
                    show_history(memory, chosen[0], limit=50)
                    # Immediately load into engine — resume chatting from here
                    msgs = memory.get_session_history(chosen[0])
                    engine.history = [{"role": m["role"], "content": m["content"]} for m in msgs]
                    engine._trim_history()
                    console.print(f"  [success]Resumed — {len(engine.history)} messages loaded. Continue chatting below.[/success]\n")
                continue

            # ── /history [n] ──────────────────────────────────────────────
            if cmd.startswith("/history"):
                parts = cmd.split()
                limit = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 20
                show_history(memory, memory.session_id, limit=limit)
                continue

            # ── /remember <key> <value> ───────────────────────────────────
            if user_input.lower().startswith("/remember "):
                rest  = user_input[10:].strip()
                parts = rest.split(" ", 1)
                if len(parts) < 2:
                    console.print("  [warn]Usage: /remember <key> <value>[/warn]")
                    console.print("  [dim]Example: /remember sandy_birthday April 5[/dim]\n")
                else:
                    memory.remember(parts[0], parts[1])
                    console.print(f"[alos]  ALOS  ›[/alos] [dim]Remembered:[/dim] "
                                  f"[accent]{parts[0]}[/accent] = {parts[1]}\n")
                continue

            # ── /recall <key> ─────────────────────────────────────────────
            if user_input.lower().startswith("/recall "):
                key = user_input[8:].strip()
                val = memory.recall(key)
                if val:
                    console.print(f"[alos]  ALOS  ›[/alos] [dim]{key}:[/dim] [accent]{val}[/accent]\n")
                else:
                    console.print(f"  [warn]No fact found for '{key}'.[/warn]\n")
                continue

            # ── /memories → interactive picker ───────────────────────────
            if cmd == "/memories":
                from core.picker import pick
                facts = memory.list_memories()
                if not facts:
                    console.print("  [dim]No facts stored yet. Use /remember <key> <value>[/dim]\n")
                    continue
                items = [(f["key"], f["key"], f["value"]) for f in facts]
                chosen = pick("Stored Facts  (Enter = view  ·  D = delete)", items, allow_delete=True)
                if chosen:
                    if chosen[0] == "__delete__":
                        memory.forget(chosen[1])
                        console.print(f"  [warn]Deleted:[/warn] [accent]{chosen[1]}[/accent]\n")
                    else:
                        console.print(f"\n  [accent]{chosen[1]}[/accent] [dim]=[/dim] {chosen[2]}\n")
                continue

            # ── /forget <key> ─────────────────────────────────────────────
            if user_input.lower().startswith("/forget "):
                key = user_input[8:].strip()
                if memory.forget(key):
                    console.print(f"[alos]  ALOS  ›[/alos] [dim]Forgot:[/dim] [accent]{key}[/accent]\n")
                else:
                    console.print(f"  [warn]No fact '{key}' found.[/warn]\n")
                continue

            # ── /models → interactive picker ─────────────────────────────
            if cmd in ("/models", "/model"):
                from core.picker import pick
                models = engine.list_models()
                if not models:
                    console.print("  [warn]No models found. Run: ollama pull llama3.2:1b[/warn]\n")
                    continue
                items = [(m, m, "current" if m == engine.model else "") for m in models]
                chosen = pick(f"Models  (current: {engine.model})", items)
                if chosen:
                    engine.set_model(chosen[0])
                    console.print(f"  [success]Switched to:[/success] [accent]{chosen[0]}[/accent]\n")
                continue

            # ── /status ───────────────────────────────────────────────────
            if cmd == "/status":
                show_status(engine, memory)
                continue

            # ── /model <name> → redirect to picker ───────────────────────
            if cmd.startswith("/model "):
                from core.picker import pick
                models = engine.list_models()
                if not models:
                    console.print("  [warn]No models found. Run: ollama pull llama3.2:1b[/warn]\n")
                    continue
                items = [(m, m, "current" if m == engine.model else "") for m in models]
                chosen = pick(f"Models  (current: {engine.model})", items)
                if chosen:
                    engine.set_model(chosen[0])
                    console.print(f"  [success]Switched to:[/success] [accent]{chosen[0]}[/accent]\n")
                continue

            # ── /intent <text> ────────────────────────────────────────────
            if user_input.lower().startswith("/intent"):
                test_text = user_input[7:].strip()
                if not test_text:
                    console.print("  [warn]Usage: /intent <text>[/warn]\n")
                    continue
                with Live(Spinner("dots", text=Text("  Detecting intent...", style="dim")),
                          console=console, refresh_per_second=10, transient=True):
                    result = detector.detect(test_text)
                style = f"intent.{result.intent}"
                console.print()
                console.print(f"  [label]Input     :[/label] {test_text}")
                console.print(f"  [label]Intent    :[/label] [{style}]{INTENT_ICONS.get(result.intent, result.intent)}[/{style}]")
                console.print(f"  [label]Confidence:[/label] {result.confidence}")
                if result.matched_keywords:
                    console.print(f"  [label]Keywords  :[/label] [dim]{', '.join(result.matched_keywords)}[/dim]")
                console.print()
                continue

            # ── Detect intent → route → handler → response ────────────────
            ir     = None
            result = None
            with Live(Spinner("dots", text=Text("  ALOS is thinking...", style="dim")),
                      console=console, refresh_per_second=10, transient=True):
                ir     = detector.detect(user_input)
                start  = time.time()
                result = router.route(user_input, ir)
                elapsed = time.time() - start

            console.print(f"\n[alos]  ALOS  ›[/alos] {result.response}")
            console.print(f"  [dim]({elapsed:.1f}s  ·  {result.handler})[/dim]\n")
            print_intent(ir)

    except KeyboardInterrupt:
        console.print(f"\n[alos]  ALOS  ›[/alos] ALOS going offline. Goodbye Sandy.\n")
        console.rule(style="dim")
    except Exception as e:
        console.print(f"[error]  Error: {e}[/error]\n")
    finally:
        router.stop_all()
        memory.close()


if __name__ == "__main__":
    run_cli()
