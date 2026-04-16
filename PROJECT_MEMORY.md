# ALOS — Project Memory
> Single source of truth. Update at the end of every session.
> Copy this file to D:\ALOS\PROJECT_MEMORY.md after every update.

---

## Project Identity
- **System Name:** ALOS (Personal & Professional AI System)
- **Developer:** Sandy Bollavram
- **Email:** sandybollavram@gmail.com
- **Started:** April 4, 2026
- **Project folder:** `D:\ALOS`
- **Ollama models folder:** `D:\ollama\models` (env: `OLLAMA_MODELS=D:\ollama\models`)

---

## Project Summary
ALOS is a fully local, API-key-free AI system running on PC (Windows + Ubuntu) paired
with a custom ESP32 hardware device. Voice-driven, emotionally aware, smart-home capable,
and completely self-contained — no cloud, no subscriptions, no API keys ever.

---

## All Key Decisions Made

| Decision | Choice | Reason |
|----------|--------|--------|
| System name | ALOS | Sandy's choice |
| AI backend | Ollama (local) | No API keys |
| Default model | llama3.2:1b | Fast on CPU (~3-5s) |
| Fallback model | llama3 (8B) | Higher quality when speed not critical |
| STT | faster-whisper | No PyTorch/CUDA issues on Windows |
| TTS | pyttsx3 → Piper (Phase 3) | Offline, works on Windows + Ubuntu |
| GUI framework | PyQt6 (Phase 1 Week 6) | Best Python desktop UI |
| CLI interface | Rich library | Clean colored terminal like Claude Code |
| Database | SQLite | Local, no server needed |
| Hardware MCU | ESP32 WROOM 32 | WiFi built-in, cheap, powerful |
| Display | 3.2" ILI9341 touch screen | Good size, SPI, well supported |
| Camera | OV2640 | Works with ESP32-CAM |
| Hardware GUI | LVGL | Best embedded UI library |
| PCB | EasyEDA → JLCPCB | Free design tool, $15 for 5 boards |
| Packaging | PyInstaller (.exe) + AppImage | Windows + Ubuntu production builds |
| Budget | Under $100 hardware | Sandy's constraint |
| Timeline | 10-14 months | April 2026 → August 2027 |

---

## Problems Solved (Session Log)

### Session 1 — April 4, 2026
- Project idea discussed and validated
- 10-14 month production roadmap created
- Saved as Word document: `D:\budiso\outputs\AI_OS_Production_Roadmap.docx`

### Session 2 — April 4, 2026
- Project named originally AIOS, all Week 1 code written
- Files: engine.py, voice_input.py, voice_output.py, pipeline.py, main.py, logger.py
- setup.bat / setup.sh, requirements.txt, tests/test_week1.py

### Session 3 — April 4, 2026
- **Project renamed from AIOS → ALOS** (Sandy's decision)
- All files rewritten with ALOS branding
- Folder moved: `D:\budiso\AIOS` → `D:\ALOS`
- **Ollama installed** — Exe installed on Windows
- **OLLAMA_MODELS set to D:\ollama\models** to save C drive space
- Port 11434 conflict fixed: `taskkill /f /pid <PID>`
- **llama3 model downloaded** to D:\ollama\models
- **llama3.2:1b downloaded** — much faster (1.3GB, ~3-5s responses)
- **PyTorch CUDA error fixed** — switched from openai-whisper to faster-whisper
  - Error was: `OSError: c10_cuda.dll` — CUDA torch on non-CUDA machine
  - Fix: `pip uninstall torch && pip install faster-whisper`
- **All 4 diagnostics passed**: Ollama ✅ Whisper ✅ TTS ✅ Mic ✅
- **voice_input.py updated** to use `faster_whisper.WhisperModel`
- **First ALOS conversation** achieved in text mode!

### Session 4 — April 4, 2026
- **CLI interface built** using Rich library (inspired by Claude Code style)
- **Streaming responses implemented** — words appear instantly, no waiting
- **INFO logs removed from terminal** — logs go to `D:\ALOS\alos.log` only
- **Duplicate input bug fixed** — Sandy's message no longer shown twice
- Default model changed to `llama3.2:1b` in config.json

### Session 7 — April 5, 2026
- **Weeks 6, 7, 8 all complete** — GUI + Screen Monitor + Hardware Bridge
- **PyQt6 GUI built** (`gui_app.py` launcher):
  - Dark navy/cyan theme (150-line stylesheet), chat bubbles, schedule panel
  - Background AIWorker thread — UI never freezes
  - System tray: minimize-to-tray, balloon notifications, Brief/Exit menu
  - Settings dialog: AI/Voice/Display/About tabs
  - Morning briefing shown at startup, schedule refreshes on planner actions
- **Screen Monitor built** (`core/screen_monitor.py`):
  - mss screenshots + pytesseract OCR in background daemon thread
  - `ctypes.windll` for active window title — no extra packages on Windows
  - Graceful degradation if libraries missing
  - Injects into `engine.screen_context` → `_build_system_prompt()`
- **Hardware Bridge built** (`hardware_bridge/`):
  - Strict JSON protocol: 4 outgoing + 4 incoming message types
  - `ALOSHardwareBridge` — asyncio server in daemon thread, thread-safe send
  - Mock ESP32 client: `hardware_bridge/mock_esp32.py`
- **61 new tests passing** (21 GUI + 14 Screen + 26 Hardware)

### Session 6 — April 4, 2026
- **Week 5 complete** — Day Planner Module
- **`core/planner.py` built** — DayPlanner with:
  - `morning_briefing()` — date, events, tasks, health tip
  - `add_task()`, `complete_task()`, `delete_task()`, `get_all_pending()`
  - `suggest_next()` — sorts by priority (high→medium→low) then due date
  - `end_of_day_summary()` — done/pending + health log
  - Background daemon thread: water (60min), stretch (90min), posture (45min)
- **`core/handlers/planner_handler.py` built** — routes all planner intents
  - Add task checked before suggest_next to avoid "priority" keyword collision
  - Added `"add high"`, `"add low"`, `"add medium"`, `"add urgent"` to `_ADD_KW`
- **`database/schema.py` updated** — tasks table added
- **`core/router.py` updated** — `start_planner()` method, PlannerHandler in map
- **`cli.py` updated** — morning briefing at startup; `/brief`, `/tasks`, `/done`, `/eod`
- **`voice_cli.py` updated** — planner started with shared `_alert` callback; `stop_all()` on exit
- **`tests/test_week5.py` created** — 47 tests, all passing:
  - DayPlanner tasks (add, complete, delete, pending)
  - Suggest next (priority ordering, remaining count)
  - Morning briefing (greeting, date, health tip, task list)
  - End of day (completed/pending/health)
  - PlannerHandler (all intents, no-planner fallback)
  - Priority ordering, health check-in interval/message checks

### Session 5 — April 4, 2026
- **Week 2 complete** — Intent Detection + Voice edge case handling
- **`core/intent_detector.py` built** — classifies every message into 7 intents:
  - `chat`, `schedule`, `reminder`, `health`, `system_command`, `smart_home`, `code`
  - Keyword matching first (fast, deterministic, high-confidence)
  - LLM fallback for ambiguous inputs (calls Ollama with focused classify prompt)
  - Returns `IntentResult(intent, confidence, matched_keywords, raw_input)`
- **`core/voice_input.py` improved:**
  - Added `min_words` check (default: 3) — too-short transcriptions → retry, return ""
  - Better logging for silence vs. short speech vs. valid input
  - `min_words` configurable in `config.json`
- **`core/pipeline.py` updated:**
  - Integrated `IntentDetector` — every message gets classified before going to engine
  - Added `on_intent` callback for future GUI integration
  - `run_once()` now returns `(user_text, ai_response, IntentResult)`
  - Voice mode: when transcription too short → ALOS says "could you say that again?"
- **`cli.py` updated:**
  - Intent label shown after every ALOS response (colored by category)
  - `/intent <text>` command — test intent detection on any phrase
  - `/status` shows Intent Detector status
  - `/help` updated with new command
- **`config.json` updated:** added `min_words: 1`, `silence_threshold: 0.005`
- **TTS fixed for Windows:** pyttsx3 runs silently on Windows (no audio). Replaced with PowerShell `System.Speech.Synthesis.SpeechSynthesizer` — uses Windows default audio device, always works
- **`voice_cli.py` created** — full voice interface with Rich UI: Listening spinner, live transcription display, Thinking spinner, spoken + printed responses
- **`tests/test_week2.py` created** — 7 test categories, 50+ test cases:
  - Intent keyword tests (35 cases, no Ollama needed)
  - Intent LLM fallback tests (5 ambiguous cases)
  - Empty/edge input tests
  - Voice min-word filter simulation
  - Silence detection with synthetic numpy arrays
  - History trim test
  - Week 1 regression spot-check

---

## Current File Structure

```
D:\ALOS\
├── PROJECT_MEMORY.md       ← This file
├── config.json             ← All settings (model: llama3.2:1b, min_words: 3)
├── requirements.txt        ← Python dependencies
├── setup.bat               ← Windows one-click install
├── setup.sh                ← Ubuntu one-click install
├── main.py                 ← Entry point (--text / --test / --model)
├── cli.py                  ← Rich CLI — intent labels, /intent cmd ← MAIN LAUNCHER
├── alos.log                ← Full debug log (auto-created)
├── core\
│   ├── __init__.py
│   ├── engine.py           ← ALOSEngine — Ollama streaming + blocking
│   ├── intent_detector.py  ← IntentDetector — keyword + LLM classify (Week 2)
│   ├── voice_input.py      ← faster-whisper STT + min_words check (Week 2)
│   ├── voice_output.py     ← pyttsx3 TTS
│   └── pipeline.py         ← ALOSPipeline — intent wired in (Week 2)
├── database\
│   └── __init__.py         ← SQLite coming Week 3
├── hardware_bridge\
│   └── __init__.py         ← WebSocket server coming Week 8
├── tests\
│   ├── __init__.py
│   ├── test_week1.py       ← 21 test prompts
│   └── test_week2.py       ← Intent + voice edge case tests (Week 2)
└── utils\
    ├── __init__.py
    └── logger.py           ← Console=WARNING only, File=DEBUG+
```

---

## Current Status

| Item | Status |
|------|--------|
| Phase | 1 — Core AI Brain |
| Current Week | **8 — COMPLETE** |
| Next Week | **Week 9 — Phase 2: ESP32 + Display** |
| ALOS talking | ✅ Yes — text mode + voice mode |
| Streaming responses | ✅ Yes |
| Clean CLI | ✅ Yes — Rich terminal UI |
| Intent Detection | ✅ Yes — keyword + LLM, 8 categories |
| Voice mode (mic) | ✅ Yes — faster-whisper + PowerShell TTS |
| SQLite memory | ✅ Yes — sessions, facts, resume |
| Day planner | ✅ Yes — tasks, briefing, health check-ins |
| PyQt6 GUI | ✅ Yes — chat + schedule panels, system tray |
| Screen Monitor | ✅ Yes — OCR + active window context injection |
| Hardware Bridge | ✅ Yes — WebSocket server + ESP32 protocol |
| ESP32 hardware | ⏳ Phase 2 (Week 9+) |

---

## How to Launch ALOS

```powershell
cd D:\ALOS
python cli.py
```

### CLI Commands inside ALOS:
| Command | Action |
|---------|--------|
| `/help` | Show all commands |
| `/models` | List available Ollama models |
| `/model llama3.2:1b` | Switch to fast model |
| `/model llama3` | Switch to quality model |
| `/clear` | Clear conversation memory |
| `/status` | Show system status |
| `exit` or `quit` | Shut down ALOS |

---

## Phase 1 — Weekly Plan (Months 1–2)

### ✅ Week 1 — Core AI Engine (COMPLETE)

- [x] Ollama installed and configured on D drive
- [x] llama3 + llama3.2:1b models downloaded
- [x] faster-whisper installed (PyTorch CUDA issue resolved)
- [x] ALOSEngine with streaming responses
- [x] VoiceInput with silence detection and retry
- [x] VoiceOutput with pyttsx3 TTS
- [x] ALOSPipeline (voice + text mode)
- [x] Rich CLI — clean terminal interface
- [x] All 4 diagnostics passing
- [x] First ALOS conversation achieved

---

### ✅ Week 2 — Voice Mode + Intent Detection (COMPLETE)
**Goal:** ALOS listens to your real voice and classifies what you want.

Tasks:
- [x] Build `core/intent_detector.py` — 7-category keyword + LLM classifier
- [x] Add edge case handling in voice_input.py (min_words, silence retry)
- [x] Wire IntentDetector into pipeline + CLI
- [x] Added `/intent <text>` command to CLI for testing
- [x] Intent label shown after every ALOS response in CLI
- [x] `tests/test_week2.py` — 50+ tests, 7 categories
- [x] History trim test added
- [ ] Test VoiceInput with real microphone — run `python main.py` (do this manually)

Files created:
- `core/intent_detector.py`
- `tests/test_week2.py`

---

### 🔨 Week 3 — Memory Manager (SQLite)
**Goal:** ALOS remembers everything across sessions — conversations, preferences, facts.

Tasks:
- [ ] Build `database/schema.py` — create all SQLite tables:
  - `conversations` (id, timestamp, role, content, session_id)
  - `memory` (id, key, value, category, timestamp) — long-term facts
  - `schedule` (id, title, datetime, reminder_mins, done)
  - `preferences` (id, key, value) — user settings
  - `health_log` (id, timestamp, type, value, note)
- [ ] Build `database/manager.py` — MemoryManager class:
  - `save_conversation(role, content)` — auto-save every message
  - `get_recent_history(n=10)` — load last N messages on startup
  - `remember(key, value)` — store a fact ("Sandy's birthday is April 5")
  - `recall(key)` — retrieve a fact
  - `save_schedule(title, datetime, reminder_mins)` — add event
  - `get_today_schedule()` — return today's events
- [ ] Connect MemoryManager to ALOSEngine — load history on startup
- [ ] ALOS now remembers conversations even after restarting

Files to create:
- `database/schema.py`
- `database/manager.py`

---

### 🔨 Week 4 — Intent Routing System
**Goal:** ALOS routes every request to the right handler automatically.

Tasks:
- [ ] Build `core/router.py` — IntentRouter class:
  - Takes intent from IntentDetector
  - Routes to correct handler: ChatHandler, ScheduleHandler, ReminderHandler, HealthHandler, SystemHandler
- [ ] Build `core/handlers/chat_handler.py` — general conversation
- [ ] Build `core/handlers/schedule_handler.py` — add/view/delete schedule items
- [ ] Build `core/handlers/reminder_handler.py` — set reminders with countdown
- [ ] Build `core/handlers/health_handler.py` — log health data
- [ ] Wire router into ALOSPipeline — every message goes through router

Files to create:
- `core/router.py`
- `core/handlers/__init__.py`
- `core/handlers/chat_handler.py`
- `core/handlers/schedule_handler.py`
- `core/handlers/reminder_handler.py`
- `core/handlers/health_handler.py`

---

### ✅ Week 8 — Hardware Bridge WebSocket Server (COMPLETE)
**Goal:** PC and ESP32 communicate in real time over WiFi.

Tasks:
- [x] Build `hardware_bridge/protocol.py` — message schema + validation:
  - Outgoing: `display`, `relay`, `led`, `ping`
  - Incoming: `button`, `sensor`, `status`, `pong`
  - `validate()` / `parse()` — strict type-checked JSON validation
  - Builder helpers: `build_display()`, `build_relay()`, `build_led()`, `build_ping()`
- [x] Build `hardware_bridge/server.py` — `ALOSHardwareBridge`:
  - asyncio WebSocket server in daemon thread (port 8765)
  - `start()` / `stop()` lifecycle
  - `send_display()`, `send_relay()`, `send_led()`, `send_ping()` — thread-safe broadcast
  - `on_message` callback for ESP32 → PC messages
  - Invalid messages logged, server never crashes
- [x] Build `hardware_bridge/mock_esp32.py` — test client:
  - Sends demo message sequence
  - `--interactive` flag for manual testing
- [x] `tests/test_week8.py` — 26 tests passing:
  - Protocol validate (valid/invalid/missing fields/wrong types)
  - Parse (valid/invalid/None return)
  - Builders (display/relay/led/ping + LED clamping)
  - Live server integration (accept client, broadcast, bad-message handling)

Files created:
- `hardware_bridge/protocol.py`
- `hardware_bridge/server.py`
- `hardware_bridge/mock_esp32.py`
- `tests/test_week8.py`

---

### ✅ Week 7 — Screen Monitor (COMPLETE)
**Goal:** ALOS knows what you're working on and provides context-aware help.

Tasks:
- [x] Build `core/screen_monitor.py` — `ScreenMonitor` class:
  - Background daemon thread, configurable interval (default 30s)
  - Screenshots via `mss` library
  - OCR via `pytesseract` (text capped at 500 chars, downscaled for speed)
  - Active window title: `ctypes.windll.user32` on Windows (no extra packages)
  - Graceful degradation: missing `mss`/`pytesseract` → monitor disabled, no crash
  - `start()` / `stop()` / `get_context()` / `get_active_window()` / `is_available()`
- [x] Updated `core/engine.py` — added `screen_context` attribute:
  - `engine.screen_context = ""` — set by ScreenMonitor
  - `_build_system_prompt()` injects context when non-empty
- [x] `tests/test_week7.py` — 14 tests passing:
  - Helper function mocking (no-mss, no-tesseract, None input)
  - Lifecycle (start/stop/initial state/is_available)
  - Context injection into engine system prompt

Files created:
- `core/screen_monitor.py`
- `tests/test_week7.py`

---

### ✅ Week 6 — PyQt6 GUI (COMPLETE)
**Goal:** ALOS gets a proper desktop window with chat, schedule, and settings panels.

Tasks:
- [x] Build `gui/worker.py` — `AIWorker(QThread)`:
  - Detects intent + routes message on background thread
  - Emits `response_ready(response, handler, intent)` + `error_occurred(msg)`
- [x] Build `gui/chat_widget.py` — `ChatWidget(QScrollArea)`:
  - Sandy messages: right-aligned dark-navy bubbles
  - ALOS messages: left-aligned cyan-bordered bubbles + intent badge
  - `add_thinking()` / `clear_thinking()` / `add_system()` / `clear()`
- [x] Build `gui/schedule_widget.py` — `ScheduleWidget(QWidget)`:
  - Tasks section with priority badges [!]/[ ]/[-] and checkboxes
  - Events section from schedule DB
  - Add-task QLineEdit + Refresh button
  - Emits `task_completed(title)` and `task_added(title)`
- [x] Build `gui/settings_dialog.py` — `SettingsDialog(QDialog)`:
  - 4 tabs: AI (model/history/system prompt), Voice, Display, About
  - `_apply()` writes back to engine
- [x] Build `gui/tray_icon.py` — `ALOSTrayIcon(QObject)`:
  - Programmatic 32×32 cyan "A" icon (no external image file)
  - Context menu: Open, Morning Briefing, Exit
  - Left-click: show/hide window; balloon notifications
- [x] Build `gui/main_window.py` — `ALOSMainWindow(QMainWindow)`:
  - Full dark navy/cyan stylesheet (~150 lines)
  - Toolbar: model selector, Mic toggle, Brief button, Settings
  - Splitter: chat panel (3 parts) + schedule panel (1 part)
  - Input bar: QLineEdit + Send button
  - AI backend lazy-init (100ms deferred) so window renders first
  - Minimize-to-tray on close; `_quit()` for full exit
- [x] `gui_app.py` — entry point, HiDPI scaling, `app.setQuitOnLastWindowClosed(False)`
- [x] `tests/test_week6.py` — 21 tests passing:
  - AIWorker signal tests (response, error, intent, handler)
  - ChatWidget state tests (add/clear/thinking)
  - ScheduleWidget (refresh/tasks/add/empty)
  - SettingsDialog (tabs, apply)
  - TrayIcon (icon generation, instantiation)

Files created:
- `gui/__init__.py`
- `gui/worker.py`
- `gui/chat_widget.py`
- `gui/schedule_widget.py`
- `gui/settings_dialog.py`
- `gui/tray_icon.py`
- `gui/main_window.py`
- `gui_app.py`
- `tests/test_week6.py`

---

### ✅ Week 5 — Day Planner Module (COMPLETE)
**Goal:** ALOS plans your full day, gives morning briefings, and tracks goals.

Tasks:
- [x] Build `core/planner.py` — DayPlanner class:
  - `morning_briefing()` — date, today's events, tasks by priority, health tip
  - `add_task(title, priority, due)` — add a task to today's list
  - `complete_task(title)` — mark task done (partial title match)
  - `delete_task(title)` — remove a task
  - `suggest_next()` — ALOS recommends what to work on next (high priority first)
  - `end_of_day_summary()` — done/pending tasks + health log
- [x] Health check-in daemon thread: water (60min), stretch (90min), posture (45min)
- [x] Build `core/handlers/planner_handler.py` — routes all planning intents
- [x] Add `tasks` table to `database/schema.py`
- [x] Wire PlannerHandler into `core/router.py` with `start_planner()` method
- [x] CLI (`cli.py`) shows morning briefing at startup; adds `/brief`, `/tasks`, `/done`, `/eod`
- [x] Voice CLI (`voice_cli.py`) starts planner with shared alert callback
- [x] `tests/test_week5.py` — 47 tests, all passing

Files created:
- `core/planner.py`
- `core/handlers/planner_handler.py`
- `tests/test_week5.py`

---

### ✅ Week 6 — PyQt6 GUI (COMPLETE — see Session 7 above)
**Goal:** ALOS gets a proper desktop window with chat, schedule, and settings panels.

Tasks:
- [ ] Build `gui/main_window.py` — main ALOS window:
  - Chat panel (left) — conversation history with colored bubbles
  - Schedule panel (right) — today's tasks and upcoming events
  - System tray icon — ALOS runs in background, click to open
  - Dark theme matching the CLI color scheme (navy + cyan)
- [ ] Build `gui/chat_widget.py` — chat display with streaming text
- [ ] Build `gui/schedule_widget.py` — schedule list with checkboxes
- [ ] Build `gui/settings_dialog.py` — model selection, voice settings, theme
- [ ] Connect GUI to ALOSPipeline — GUI calls pipeline, pipeline calls GUI callbacks
- [ ] CLI still works alongside GUI (both modes supported)

Files to create:
- `gui/__init__.py`
- `gui/main_window.py`
- `gui/chat_widget.py`
- `gui/schedule_widget.py`
- `gui/settings_dialog.py`

---

### ✅ Week 7 — Screen Monitor (COMPLETE — see Session 7 above)
**Goal:** ALOS knows what you're working on and provides context-aware help.

Tasks:
- [ ] Build `core/screen_monitor.py` — ScreenMonitor class:
  - Takes screenshot every 30 seconds using `mss`
  - OCR with `pytesseract` to extract visible text
  - Detects active application window title
  - Feeds context to ALOS: "Sandy is currently working in VS Code on Python"
- [ ] Install Tesseract OCR binary on Windows (required for pytesseract)
  - Download: https://github.com/UB-Mannheim/tesseract/wiki
- [ ] Context injection: ALOS system prompt updated every 30s with what Sandy is doing
- [ ] Screen monitor runs in background thread — doesn't block conversations

Files to create:
- `core/screen_monitor.py`

---

### ✅ Week 8 — Hardware Bridge (COMPLETE — see Session 7 above)
**Goal:** PC and ESP32 device communicate in real time over WiFi.

Tasks:
- [ ] Build `hardware_bridge/server.py` — WebSocket server:
  - Listens on port 8765
  - Accepts connections from ESP32 device
  - Receives commands from ESP32 (e.g., relay toggle, button press)
  - Sends commands to ESP32 (e.g., display text, trigger relay)
  - JSON protocol: `{"type": "command", "action": "relay_on", "id": 1}`
- [ ] Build `hardware_bridge/protocol.py` — message schema definitions
- [ ] Test with mock client (Python script simulating ESP32)
- [ ] End of Phase 1 — software side complete, ready for Phase 2 hardware

Files to create:
- `hardware_bridge/server.py`
- `hardware_bridge/protocol.py`

---

## Phase 2 — Hardware Foundation (Month 3–4)

### Week 9-10 — ESP32 + Display Setup
- Wire ESP32 WROOM 32 + ILI9341 3.2" touch screen on breadboard (SPI)
- Install Arduino IDE + ESP32 board support + TFT_eSPI library
- Display "ALOS" text with correct colors and orientation
- Install LVGL library — render animated eyes (oval shapes that blink)

### Week 11-12 — Touch Menu + WiFi
- Build touch-responsive settings menu in LVGL (Home, Smart Home, Settings, Status)
- Connect ESP32 to home WiFi
- WebSocket client on ESP32 connects to PC server (hardware_bridge/server.py)
- Test JSON message exchange between PC and ESP32

### Week 13-14 — Smart Home + Camera
- Wire 4-channel relay module to ESP32
- Voice command on PC → relay toggles on ESP32 (turns light on/off)
- Integrate OV2640 camera — stream JPEG to PC
- Basic face detection using OpenCV on PC side

### Week 15-16 — Bidirectional Control + PCB Design
- Control PC functions from ESP32 touch screen (volume, open app, lock screen)
- Design PCB schematic in EasyEDA — all components from breadboard prototype
- Export Gerber files → order from JLCPCB (~$15 for 5 boards, ~2 week lead time)

---

## Phase 3 — Intelligence Layer (Month 5–6)

### Week 17-18 — Emotional Engine
- Load HuggingFace sentiment model locally (distilbert-sentiment)
- Analyze every message: positive / negative / neutral + intensity
- ALOS adjusts tone: calming when stressed, enthusiastic when energized

### Week 19-20 — Long-Term Memory + Internet
- FAISS vector similarity search for memory retrieval
- ALOS remembers facts across weeks and months
- Playwright headless browser for local internet search (no API)

### Week 21-22 — Health Tracking + Notifications
- Voice log: meals, water, mood, sleep
- Daily health summary spoken every morning
- Proactive reminders: water, stretch, posture, breaks

### Week 23-24 — PCB Assembly + Full Integration
- Assemble custom PCB (received from JLCPCB)
- Solder all components, flash firmware, test
- Full PC ↔ ESP32 integration test

---

## Phase 4 — Advanced Features (Month 7–9)

### Week 25-28 — Auto-Coding Assistant
- ALOS generates code from plain English description
- Writes directly to file, runs it in sandbox, fixes errors
- Supports Python, JavaScript, C/C++

### Week 29-32 — Full Control System
- Control laptop from ESP32 touch screen (open apps, type, media control)
- Complete smart home scenes (Study Mode, Sleep Mode, Movie Mode)
- Full settings UI on both PC and ESP32

### Week 33-36 — Full Software Integration
- ALOS reads emails, summarizes documents, suggests replies (all local via OCR)
- Works with any visible application on screen

---

## Phase 5 — Production Polish (Month 10–14)

### Week 37-44 — Testing + Optimization
- 200+ test scenarios across all features
- Target: voice response under 3 seconds
- 24-hour stress test

### Week 45-52 — Production Builds
- Windows: PyInstaller .exe with NSIS installer
- Ubuntu: AppImage + .deb package
- Test on fresh machines (no dev tools)

### Week 53-56 — Final Hardware + Documentation
- PCB version 2 with improvements
- 3D printable enclosure (FreeCAD)
- Full user manual + quick start guide
- Final integration test — install from scratch, everything works

---

## Hardware Budget (~$79 total)
| Component | Cost |
|-----------|------|
| ESP32 WROOM 32 | $7 |
| 3.2" ILI9341 Touch Screen | $11 |
| OV2640 Camera | $6 |
| 4-ch Relay Module | $4 |
| Breadboard + Jumper Wires | $8 |
| Resistors/Caps/LEDs | $10 |
| USB-C Power Supply | $6 |
| JLCPCB PCB (5 boards) | $15 |
| Misc (solder, pins) | $12 |
| **TOTAL** | **~$79** |

---

## Python Dependencies Installed
```
requests          — Ollama API calls
faster-whisper    — Speech-to-text (no PyTorch needed)
sounddevice       — Microphone input
soundfile         — Audio file I/O
numpy             — Audio array processing
pyttsx3           — Text-to-speech (offline)
PyQt6             — Desktop GUI (Week 6)
mss               — Screen capture (Week 7)
pytesseract       — OCR (Week 7)
Pillow            — Image processing
websockets        — Hardware bridge (Week 8)
rich              — CLI terminal interface
torch (CPU only)  — Installed with: pip install torch --index-url https://download.pytorch.org/whl/cpu
```

---

## Milestone Summary
| Month | Milestone |
|-------|-----------|
| Month 2 | Full voice AI on PC — no API keys |
| Month 4 | ESP32 hardware working, PCB ordered |
| Month 6 | Emotional AI, long memory, local internet, custom PCB assembled |
| Month 9 | Auto-code, full laptop control, complete smart home |
| Month 14 | Production .exe + AppImage, hardware in enclosure, fully tested |

---

### Session 8 — April 5, 2026
**Advanced AI Improvements Pass**

All Phase 1 handlers audited and upgraded:

- **`config.json`** — New system prompt: explicit "NEVER fabricate calendar/task data" rule, full capabilities list, date/time always injected into every prompt
- **`core/engine.py`** — `_build_system_prompt()` always injects current date/time + Sandy's facts + live screen context
- **`core/intent_detector.py`** — Full "planner" KEYWORD_RULES entry (was missing), false-positive keywords removed ("have today", "today" alone, "tomorrow" alone), reminder view/delete keywords added, LLM prompt updated with all 8 categories and descriptions
- **`core/handlers/reminder_handler.py`** — Complete rewrite: fixed "tomorrow at 9am" parser bug (tomorrow before at-X), added view/delete reminders with countdowns, `_friendly_when()` helper
- **`core/handlers/schedule_handler.py`** — Complete rewrite: today-specific/week-specific/upcoming separate code paths, tighter _VIEW keywords, better title extraction
- **`core/handlers/health_handler.py`** — Word boundaries on `_check_feeling()` and `_extract_value()`, 8 new feelings added (overwhelmed/frustrated/foggy/focused/energized/irritable/nervous/bored), feelings now logged to DB as "mood" type even when htype was "general"
- **`core/handlers/code_handler.py`** — Uses `_ask_llm()` instead of prepending code prefix to `engine.chat()` — conversation history no longer polluted with "You are a coding assistant…" text
- **`core/handlers/system_handler.py`** — `/status` now shows: current datetime, model + online/offline, pending reminders count, upcoming events count, pending tasks count, message history count
- **`core/handlers/smart_home_handler.py`** — Word-boundary action detection (prevents "conditioning" false-matching "on"), wired to hardware bridge with `send_relay()`/`send_display()` when ESP32 is connected, `bridge` constructor parameter
- **`core/handlers/planner_handler.py`** — Expanded complete/delete patterns ("wrapped up", "took care of", "finished the/my", etc.), `_extract_complete_title()` strips leading articles
- **`core/router.py`** — `bridge` constructor param passed to SmartHomeHandler, `set_bridge()` method for late injection

All 98 existing tests continue to pass after improvements.

---

## Next Session — Start Here

**Continuing from:** Week 9 — Phase 2: ESP32 + Display Setup

Steps for next session:
1. Flash `esp32/alos_firmware/alos_firmware.ino` to ESP32 WROOM 32
2. Copy `esp32/User_Setup.h` to Arduino TFT_eSPI library folder
3. Wire ILI9341 display (see pin table in `esp32/alos_firmware/config.h`)
4. Update `WIFI_SSID`, `WIFI_PASS`, `ALOS_SERVER_IP` in `config.h`
5. Upload and watch animated ALOS eyes on the display
