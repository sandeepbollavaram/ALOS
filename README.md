# ALOS — Advanced Local Operating System

> **Fully offline personal AI assistant** — no API keys, no cloud, no subscription.  
> Powered by [Ollama](https://ollama.ai) local LLMs · PyQt6 GUI · ESP32 hardware · MCP servers · Skills system.

![ALOS v2 Screenshot](docs/screenshot.png)

---

## What is ALOS?

ALOS is an open-source, privacy-first AI assistant that runs **100% on your own PC**.  
Think of it as a merge of **Claude Code** (powerful AI tooling) + **Claude Desktop** (professional GUI) — but fully local, fully free, and fully yours.

### Key features

| Feature | Description |
|---|---|
| **Local LLM** | Runs any Ollama model (llama3.2, mistral, codellama, …) — no API key |
| **Professional GUI** | Claude Code-style dark theme: sidebar + chat + context panel |
| **Voice I/O** | Speech-to-text (faster-whisper) + TTS (Windows SAPI / Linux pyttsx3) |
| **8 AI Handlers** | Chat, Schedule, Reminders, Health, Code, Smart Home, Planner, System |
| **Skills System** | Enable/disable Python tool modules at runtime (Filesystem, PC Control, Web Search) |
| **MCP Servers** | Connect to any Model Context Protocol server (stdio or HTTP) |
| **Smart Home** | Control ESP32 relays, display, and sensors over WebSocket |
| **Day Planner** | Task management, morning briefing, proactive health check-ins |
| **SQLite Memory** | Every conversation, task, event, and health log persisted locally |
| **Command Palette** | Ctrl+P overlay with fuzzy search across all commands |

---

## Quick Start

### Prerequisites

| Requirement | Install |
|---|---|
| Python 3.10+ | [python.org](https://python.org) |
| Ollama | [ollama.ai](https://ollama.ai) |
| Git | [git-scm.com](https://git-scm.com) |

### 1. Clone

```bash
git clone https://github.com/sandy001-kki/ALOS.git
cd ALOS
```

### 2. Install Python dependencies

**Windows:**
```bash
setup.bat
```

**Linux / macOS:**
```bash
bash setup.sh
```

Or manually:
```bash
pip install -r requirements.txt
```

### 3. Start Ollama and pull a model

```bash
# Start the Ollama server (keep this running)
ollama serve

# In another terminal, pull the default model
ollama pull llama3.2:1b
```

### 4. Launch ALOS

```bash
# Full GUI (recommended)
python gui_app.py

# CLI (text only, no GUI needed)
python cli.py

# Voice CLI (microphone + speaker)
python voice_cli.py
```

---

## GUI Overview

```
┌─────────────────────────────────────────────────────────────────┐
│  Toolbar: [Model ▼] [◫ Screen] [⬡ Bridge] [⌘ Commands]   [◀] ⊛ │
├──────────┬──────────────────────────────────────┬───────────────┤
│ Sidebar  │          Chat Panel                  │ Context Panel │
│          │                                      │               │
│ ◈ Chat   │  ALOS  [schedule]  10:32            │  TASKS        │
│ ☑ Planner│  ┌──────────────────────────────┐   │  ⚑ Fix bug   │
│ ♥ Health │  │ Good morning Sandy! Today     │   │  · Review PR │
│ ⌂ Smart  │  │ is Thursday, April 17.        │   │               │
│   Home   │  └──────────────────────────────┘   │  TODAY'S EVTS │
│ ⚙ Skills │                                      │  10:00 Meeting│
│ ⬡ MCP    │  You  ──────────────────────  09:01 │               │
│ ⊛ Settings│  ┌──────────────────────────────┐  │  HARDWARE     │
│          │  │ What should I focus on?       │  │  ○ not conn.  │
│          │  └──────────────────────────────┘  │               │
│  ● Ollama│                                      │               │
│  online  ├──────────────────────────────────────┤               │
│          │ [Chat][Voice][Code]  Tools: Planner ▸ │               │
│          │ Ask ALOS anything… (Enter to send)    │               │
└──────────┴──────────────────────────────────────┴───────────────┘
```

### Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+P` | Command Palette |
| `Ctrl+L` | Clear chat |
| `Ctrl+,` | Settings |
| `Enter` | Send message |
| `Shift+Enter` | New line in input |

---

## Configuration

Edit `config.json` to change models, voice settings, and more:

```json
{
  "ai": {
    "model": "llama3.2:1b",
    "ollama_host": "http://localhost:11434",
    "max_history": 20
  },
  "voice": {
    "whisper_model": "base",
    "tts_rate": 175
  },
  "hardware": {
    "enabled": false,
    "websocket_port": 8765
  },
  "mcp_servers": [
    {
      "name": "filesystem",
      "type": "stdio",
      "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "D:\\"]
    }
  ]
}
```

---

## Skills System

ALOS has a modular **Skills** system. Each skill adds tools the AI can call.

### Built-in Skills (off by default)

| Skill | Tools | Enable |
|---|---|---|
| **Filesystem** | Read files, list directories, find files | GUI → Skills panel |
| **PC Control** | Set volume, open apps, lock screen, media | GUI → Skills panel |
| **Web Search** | DuckDuckGo search, open URLs | GUI → Skills panel |

### Enable via GUI

1. Click **⚙ Skills** in the sidebar
2. Toggle a skill ON/OFF
3. The skill's tools become available to the LLM instantly

### Write your own skill

```python
# core/skills/my_skill.py
from core.skills.base_skill import BaseSkill, tool

class MySkill(BaseSkill):
    name        = "my_skill"
    description = "Does something useful"
    version     = "1.0.0"

    @tool("Get the current weather for a city")
    def get_weather(self, city: str) -> str:
        return f"It's sunny in {city}!"

# Register in core/skills/builtin.py → register_all()
```

---

## MCP Servers

ALOS supports **Model Context Protocol** servers — the open standard from Anthropic for connecting AI to external tools.

### Add via GUI

1. Click **⬡ MCP Servers** in the sidebar
2. Click **+ Add Server**
3. Enter name, type (`stdio` or `http`), and command/URL

### Add via config.json

```json
"mcp_servers": [
  {
    "name": "filesystem",
    "type": "stdio",
    "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/home"]
  },
  {
    "name": "remote-tools",
    "type": "http",
    "url": "http://localhost:3001"
  }
]
```

### Popular MCP servers

```bash
# Filesystem access
npx -y @modelcontextprotocol/server-filesystem /your/path

# Git operations
uvx mcp-server-git

# GitHub integration
npx -y @modelcontextprotocol/server-github
```

---

## ESP32 Hardware Integration

ALOS can control physical hardware via an **ESP32 microcontroller** over WebSocket.

### Hardware features

- **4 relay outputs** — control lights, fan, AC, heater
- **ILI9341 TFT display** (320×240) with LVGL GUI — 5 screens
- **XPT2046 touchscreen** — navigate LVGL UI by touch
- **Animated eyes** — ALOS visual feedback
- **Sensor input** — temperature, humidity

### Setup

1. Flash the ESP32 firmware from `esp32/alos_firmware/`
2. Set your WiFi credentials in `esp32/alos_firmware/config.h`
3. Enable the bridge in ALOS: click **⬡ Bridge** in the toolbar
4. ESP32 connects to `ws://<PC_IP>:8765` automatically

### Voice commands (with ESP32 connected)

```
"Turn on the lights"      → Relay 1 ON
"Turn off the fan"        → Relay 2 OFF
"Switch on AC"            → Relay 3 ON
"Turn off the heater"     → Relay 4 OFF
```

---

## Project Structure

```
ALOS/
├── gui_app.py              # GUI launcher (python gui_app.py)
├── cli.py                  # CLI launcher
├── voice_cli.py            # Voice CLI launcher
├── config.json             # All configuration
├── requirements.txt        # Python dependencies
│
├── core/
│   ├── engine.py           # Ollama LLM wrapper
│   ├── intent_detector.py  # 8-category intent classifier
│   ├── router.py           # Routes messages to handlers
│   ├── planner.py          # Day planner + health check-ins
│   ├── handlers/           # 8 domain handlers
│   ├── skills/             # @tool decorator, SkillRegistry, built-ins
│   └── mcp/                # MCP client (stdio + HTTP)
│
├── gui/
│   ├── main_window.py      # 3-panel main window
│   ├── sidebar.py          # Navigation sidebar
│   ├── chat_panel.py       # Message bubbles + intent badges
│   ├── input_bar.py        # Chat/Voice/Code tabs + skill chips
│   ├── context_panel.py    # Right panel (tasks/events/hardware)
│   ├── command_palette.py  # Ctrl+P command overlay
│   ├── skills_panel.py     # Skills browser dialog
│   ├── mcp_panel.py        # MCP servers manager dialog
│   ├── toast_manager.py    # Floating notifications
│   ├── settings_dialog.py  # Settings
│   └── styles.py           # Design system (colors, QSS)
│
├── database/
│   ├── schema.py           # SQLite schema (7 tables)
│   └── manager.py          # MemoryManager
│
├── hardware_bridge/
│   ├── server.py           # WebSocket server for ESP32
│   └── protocol.py         # JSON message protocol
│
├── esp32/
│   └── alos_firmware/      # Arduino firmware for ESP32
│       ├── alos_firmware.ino
│       ├── lvgl_ui.h       # 5-screen LVGL GUI
│       ├── animated_eyes.h
│       └── config.h
│
└── tests/                  # 161 passing tests
```

---

## What ALOS Understands

ALOS classifies every message into one of 8 intents automatically:

| Intent | Example phrases |
|---|---|
| **chat** | "Hello", "What's machine learning?", "Tell me a joke" |
| **schedule** | "Schedule dentist on Friday at 3pm", "What do I have today?" |
| **reminder** | "Remind me to call mom at 5pm", "Set a reminder in 30 minutes" |
| **health** | "I drank 2 glasses of water", "I feel tired", "Log my mood" |
| **planner** | "Add task: finish report", "Show my tasks", "Morning briefing" |
| **code** | "Write a Python function to sort a list", "Debug this error" |
| **smart_home** | "Turn on the lights", "Turn off the fan" |
| **system_command** | "/status", "/clear", "Switch model", "Clear history" |

---

## Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific week
python -m pytest tests/test_week4.py tests/test_week9.py -v

# Quick check (no Ollama needed)
python -m pytest tests/test_week4.py tests/test_week5.py tests/test_week8.py tests/test_week9.py -q
```

> **Note:** `test_week1.py` and `test_week2.py` require Ollama running (`ollama serve`).

---

## Install & Release Packages

### Download a release (easiest)

1. Go to the [**Releases** page](https://github.com/sandy001-kki/ALOS/releases)
2. Download the latest `ALOS-vX.X.X-windows.zip`
3. Extract and run `ALOS.exe`

> **Note:** Releases include Ollama bundled — no separate install needed.

### Build from source (Windows)

```bash
# Install build tools
pip install pyinstaller

# Build executable
pyinstaller --noconfirm --onedir --windowed --name ALOS gui_app.py

# Output in dist/ALOS/
```

---

## Troubleshooting

**"Ollama is not running"**
```bash
ollama serve          # Start Ollama server
ollama pull llama3.2:1b  # Pull a model if not done yet
```

**GUI doesn't open**
```bash
pip install PyQt6     # Install if missing
python gui_app.py     # Try launching directly
```

**Voice input not working**
```bash
pip install faster-whisper sounddevice soundfile
```

**ESP32 not connecting**
- Check the IP/port in `config.json` → `hardware.esp32_ip`
- Make sure PC firewall allows port 8765
- Check `config.h` in the firmware has the correct WiFi credentials

---

## Contributing

ALOS is **open to contributions** from developers, researchers, and enthusiasts worldwide!

Whether you want to add a new skill, improve a handler, build a connector, or fix a bug — all PRs are welcome.

### How to contribute

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes and run the tests: `python -m pytest tests/ -q`
4. Push and open a Pull Request with a clear description

### Good first issues

- Add a new built-in skill (e.g., Calendar, Notes, Clipboard)
- Improve intent detection accuracy
- Add a new MCP server connector
- Write more tests
- Improve ESP32 firmware features
- Add Linux / macOS compatibility fixes

### Contribution ideas

- **Connectors** — Gmail, Google Calendar, Slack, Notion integrations as Skills
- **New handlers** — Finance tracker, News reader, Weather
- **UI improvements** — Themes, animations, accessibility
- **Model support** — Add support for custom model backends

---

## Roadmap

See [FUTURE_PLAN.md](FUTURE_PLAN.md) for the full vision — including plans to build a **custom ALOS language model** to replace Ollama entirely.

---

## License

MIT License — see [LICENSE](LICENSE) file.

---

## Developer

**Sandeep Kumar Bollavaram**

B.Tech Computer Science & Engineering · SCSVMV University, Kanchipuram (Batch 2028)  
Building at the intersection of AI, robotics, and the web.

- Portfolio: [sandeepkumarbollavaram.in](https://sandeepkumarbollavaram.in)
- GitHub: [github.com/sandy001-kki](https://github.com/sandy001-kki)
- LinkedIn: [linkedin.com/in/sandeepbollavaram](https://linkedin.com/in/sandeepbollavaram)

*Open to internships, research collaborations, and project partnerships.*
