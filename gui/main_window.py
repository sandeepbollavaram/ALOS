"""
ALOS GUI v2 — Main Window
Professional AI assistant interface: Sidebar + Chat + Context Panel.
Claude Code-inspired layout with full dark theme, MCP/skills support.
"""

from __future__ import annotations
import threading
from datetime import datetime

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QPushButton, QComboBox, QLabel, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot, QSize
from PyQt6.QtGui import QKeySequence, QShortcut, QFont, QIcon, QPixmap, QPainter, QColor

from gui.styles      import QSS, P, SIDEBAR_W, CONTEXT_W, TOOLBAR_H
from gui.sidebar     import ALOSSidebar
from gui.chat_panel  import ChatPanel
from gui.input_bar   import InputBar
from gui.context_panel   import ContextPanel
from gui.command_palette import CommandPalette
from gui.toast_manager   import ToastManager
from gui.worker      import AIWorker


# ── Toolbar ───────────────────────────────────────────────────────────────────

class _Toolbar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("toolbar")
        self.setFixedHeight(TOOLBAR_H)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 12, 0)
        lay.setSpacing(8)

        self.model_picker = QComboBox()
        self.model_picker.setObjectName("modelPicker")
        self.model_picker.addItems(["llama3.2:1b", "llama3", "mistral", "codellama"])

        self.screen_btn = QPushButton("◫ Screen")
        self.screen_btn.setObjectName("toolbarBtn")
        self.screen_btn.setCheckable(True)

        self.hw_btn = QPushButton("⬡ Bridge")
        self.hw_btn.setObjectName("toolbarBtn")
        self.hw_btn.setCheckable(True)

        self.cmd_btn = QPushButton("⌘ Commands")
        self.cmd_btn.setObjectName("toolbarBtn")

        self.settings_btn = QPushButton("⊛")
        self.settings_btn.setObjectName("iconBtn")
        self.settings_btn.setFixedSize(28, 28)
        self.settings_btn.setToolTip("Settings")

        self.ctx_btn = QPushButton("◀")
        self.ctx_btn.setObjectName("iconBtn")
        self.ctx_btn.setFixedSize(24, 24)
        self.ctx_btn.setToolTip("Toggle context panel")

        lay.addWidget(self.model_picker)
        lay.addWidget(self.screen_btn)
        lay.addWidget(self.hw_btn)
        lay.addWidget(self.cmd_btn)
        lay.addStretch(1)
        lay.addWidget(self.ctx_btn)
        lay.addWidget(self.settings_btn)


# ── Main Window ───────────────────────────────────────────────────────────────

class ALOSMainWindow(QMainWindow):
    """
    Three-panel layout:
      [ Sidebar 220px ] | [ Chat + Input (flex) ] | [ Context 280px ]

    Integrates: router, memory, planner, screen monitor, hardware bridge.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ALOS — Advanced Local Operating System")
        self.setMinimumSize(1100, 680)
        self.resize(1280, 800)

        self.engine  = None
        self.memory  = None
        self.router  = None
        self.planner = None
        self.screen_monitor = None
        self.bridge  = None
        self._worker: AIWorker | None = None

        self.setStyleSheet(QSS)
        self._build_ui()
        self._connect_signals()
        self._setup_shortcuts()
        QTimer.singleShot(150, self._init_backend)

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # Toolbar
        self._toolbar = _Toolbar()
        root_lay.addWidget(self._toolbar)

        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {P['border_dim']}; border: none;")
        root_lay.addWidget(div)

        # Body
        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 0, 0)
        body_lay.setSpacing(0)

        self._sidebar = ALOSSidebar()
        body_lay.addWidget(self._sidebar)

        center = QWidget()
        center.setObjectName("chatPanel")
        center_lay = QVBoxLayout(center)
        center_lay.setContentsMargins(0, 0, 0, 0)
        center_lay.setSpacing(0)
        self._chat  = ChatPanel()
        self._input = InputBar()
        center_lay.addWidget(self._chat, 1)
        center_lay.addWidget(self._input)
        body_lay.addWidget(center, 1)

        self._ctx = ContextPanel()
        body_lay.addWidget(self._ctx)

        root_lay.addWidget(body, 1)

        self._palette = CommandPalette(self)
        self._toasts  = ToastManager(self)

    # ── Signals ───────────────────────────────────────────────────────────────

    def _connect_signals(self):
        self._input.message_submitted.connect(self._on_submit)
        self._input.mic_toggled.connect(self._on_mic)
        self._sidebar.nav_changed.connect(self._on_nav)
        self._toolbar.model_picker.currentTextChanged.connect(self._on_model_change)
        self._toolbar.screen_btn.toggled.connect(self._on_screen_toggle)
        self._toolbar.hw_btn.toggled.connect(self._on_hw_toggle)
        self._toolbar.cmd_btn.clicked.connect(self._show_palette)
        self._toolbar.settings_btn.clicked.connect(self._show_settings)
        self._toolbar.ctx_btn.clicked.connect(self._toggle_ctx)
        self._palette.command_selected.connect(self._on_command)
        self._ctx.toggle_requested.connect(self._on_ctx_toggle)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+P"), self, self._show_palette)
        QShortcut(QKeySequence("Ctrl+L"), self, self._chat.clear)
        QShortcut(QKeySequence("Ctrl+,"), self, self._show_settings)

    # ── Backend init ──────────────────────────────────────────────────────────

    def _init_backend(self):
        try:
            import json, os
            cfg_path = os.path.join(os.path.dirname(__file__), "..", "config.json")
            with open(cfg_path) as f:
                config = json.load(f)

            from core.engine import ALOSEngine
            from database.manager import MemoryManager
            from core.router import IntentRouter

            self.memory = MemoryManager()
            self.memory.new_session()
            self.engine = ALOSEngine(config=config, memory=self.memory)
            self.router = IntentRouter(engine=self.engine, memory=self.memory)
            self.router.start_reminder_service(alert_callback=self._reminder_alert)
            self.planner = self.router.start_planner(alert_callback=self._health_alert)

            # Populate model picker
            try:
                import requests
                r = requests.get("http://localhost:11434/api/tags", timeout=3)
                if r.ok:
                    names = [m["name"] for m in r.json().get("models", [])]
                    if names:
                        self._toolbar.model_picker.clear()
                        self._toolbar.model_picker.addItems(names)
                        cur = getattr(self.engine, "model", names[0])
                        idx = self._toolbar.model_picker.findText(cur)
                        if idx >= 0:
                            self._toolbar.model_picker.setCurrentIndex(idx)
            except Exception:
                pass

            self._sidebar.set_ollama_status(self.engine.is_available())

            # Morning briefing
            if self.planner:
                brief = self.planner.morning_briefing()
                self._chat.add_system("Morning Briefing")
                self._chat.add_alos_message(brief, "planner")
                self._refresh_context()

            self._update_skill_chips()

        except Exception as e:
            self._chat.add_system(f"Backend error: {e}")

    # ── Slots ─────────────────────────────────────────────────────────────────

    @pyqtSlot(str, str)
    def _on_submit(self, text: str, mode: str):
        if not self.router:
            self._chat.add_system("Backend not ready.")
            return
        if mode == "code":
            text = f"Write code for: {text}"
        self._chat.add_user_message(text)
        self._chat.add_thinking()
        self._input.set_busy(True)
        self._worker = AIWorker(user_message=text, router=self.router, engine=self.engine)
        self._worker.response_ready.connect(self._on_response)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.start()

    @pyqtSlot(str, str, str)
    def _on_response(self, response: str, handler: str, intent: str):
        self._chat.add_alos_message(response, intent)
        self._input.set_busy(False)
        self._refresh_context()

    @pyqtSlot(str)
    def _on_error(self, error: str):
        self._chat.add_system(f"Error: {error}")
        self._input.set_busy(False)

    @pyqtSlot(bool)
    def _on_mic(self, active: bool):
        if active:
            self._start_voice_listen()

    @pyqtSlot(str)
    def _on_nav(self, section: str):
        if section == "settings":
            self._show_settings()
        elif section == "skills":
            self._show_skills()
        elif section == "mcp":
            self._show_mcp()

    @pyqtSlot(str)
    def _on_model_change(self, model: str):
        if self.engine and model:
            self.engine.model = model

    @pyqtSlot(bool)
    def _on_screen_toggle(self, active: bool):
        (self._start_screen_monitor if active else self._stop_screen_monitor)()
        self._toolbar.screen_btn.setProperty("active", active)
        self._toolbar.screen_btn.setStyle(self._toolbar.screen_btn.style())

    @pyqtSlot(bool)
    def _on_hw_toggle(self, active: bool):
        (self._start_bridge if active else self._stop_bridge)()

    @pyqtSlot(str)
    def _on_command(self, cmd: str):
        if cmd == "/clear":
            self._chat.clear()
            if self.engine:
                self.engine.clear_history()
        elif cmd == "/settings":
            self._show_settings()
        elif cmd == "/skills":
            self._show_skills()
        elif cmd == "/mcp":
            self._show_mcp()
        elif cmd == "/screen":
            active = not self._toolbar.screen_btn.isChecked()
            self._toolbar.screen_btn.setChecked(active)
        elif cmd == "/hardware":
            active = not self._toolbar.hw_btn.isChecked()
            self._toolbar.hw_btn.setChecked(active)
        elif cmd == "/voice":
            self._input._tabs.setCurrentIndex(1)
        else:
            self._on_submit(cmd, "chat")

    def _show_palette(self):
        self._palette.show_at(self)

    def _show_settings(self):
        try:
            from gui.settings_dialog import SettingsDialog
            SettingsDialog(self.engine, memory=self.memory, parent=self).exec()
        except Exception as e:
            self._toasts.show("Settings", str(e), kind="error")

    def _show_skills(self):
        try:
            from gui.skills_panel import SkillsPanel
            dlg = SkillsPanel(parent=self)
            dlg.skill_toggled.connect(self._on_skill_toggle)
            dlg.exec()
            self._update_skill_chips()
        except Exception as e:
            self._toasts.show("Skills", str(e), kind="error")

    def _show_mcp(self):
        try:
            from gui.mcp_panel import MCPPanel
            dlg = MCPPanel(parent=self)
            dlg.exec()
        except Exception as e:
            self._toasts.show("MCP Servers", str(e), kind="error")

    @pyqtSlot(str, bool)
    def _on_skill_toggle(self, skill_id: str, enabled: bool):
        try:
            from core.skills.registry import SkillRegistry
            if enabled:
                SkillRegistry.enable(skill_id)
            else:
                SkillRegistry.disable(skill_id)
        except Exception:
            pass

    def _toggle_ctx(self):
        vis = not self._ctx.isVisible()
        self._ctx.setVisible(vis)
        self._toolbar.ctx_btn.setText("◀" if vis else "▶")

    def _on_ctx_toggle(self, visible: bool):
        self._toolbar.ctx_btn.setText("◀" if visible else "▶")

    # ── Background services ───────────────────────────────────────────────────

    def _start_screen_monitor(self):
        if self.screen_monitor:
            return
        try:
            from core.screen_monitor import ScreenMonitor
            self.screen_monitor = ScreenMonitor(engine=self.engine)
            self.screen_monitor.start()
            self._toasts.show("Screen Monitor", "Started — context-aware help enabled", kind="success")
        except Exception as e:
            self._toasts.show("Screen Monitor", f"Failed: {e}", kind="error")

    def _stop_screen_monitor(self):
        if self.screen_monitor:
            self.screen_monitor.stop()
            self.screen_monitor = None

    def _start_bridge(self):
        if self.bridge:
            return
        try:
            from hardware_bridge.server import ALOSHardwareBridge
            self.bridge = ALOSHardwareBridge(on_message=self._on_esp32_msg)
            self.bridge.start()
            if self.router:
                self.router.set_bridge(self.bridge)
            self._toolbar.hw_btn.setProperty("active", True)
            self._toolbar.hw_btn.setStyle(self._toolbar.hw_btn.style())
            self._toasts.show("Hardware Bridge", "ws://0.0.0.0:8765 — waiting for ESP32", kind="success")
        except Exception as e:
            self._toasts.show("Hardware Bridge", f"Failed: {e}", kind="error")

    def _stop_bridge(self):
        if self.bridge:
            self.bridge.stop()
            self.bridge = None

    def _on_esp32_msg(self, msg: dict):
        if msg.get("type") == "status":
            c = self.bridge.client_count if self.bridge else 0
            self._sidebar.set_hardware_status(c)
            self._ctx.set_hw_status(c)
        elif msg.get("type") == "button":
            self._toasts.show(
                "ESP32 Button",
                f"Button {msg.get('id')} pressed",
                kind="info", duration_ms=3000
            )

    def _start_voice_listen(self):
        def _run():
            try:
                from core.voice_input import VoiceInput
                vi = VoiceInput()
                text = vi.listen()
                if text:
                    from PyQt6.QtCore import QMetaObject, Q_ARG
                    QMetaObject.invokeMethod(
                        self, "_on_submit",
                        Qt.ConnectionType.QueuedConnection,
                        Q_ARG(str, text), Q_ARG(str, "chat"),
                    )
                self._input.set_voice_listening(False)
            except Exception as e:
                self._toasts.show("Voice Error", str(e), kind="error")
        threading.Thread(target=_run, daemon=True).start()

    # ── Alerts (called from worker threads) ───────────────────────────────────

    def _reminder_alert(self, label: str):
        self._toasts.show_reminder(label)

    def _health_alert(self, message: str):
        self._toasts.show_health(message)

    # ── Context refresh ───────────────────────────────────────────────────────

    def _refresh_context(self):
        try:
            if self.planner:
                self._ctx.refresh_tasks(self.planner.get_all_pending())
            if self.memory:
                today = datetime.now().strftime("%Y-%m-%d")
                rows = self.memory._conn.execute(
                    "SELECT title, datetime FROM schedule "
                    "WHERE datetime LIKE ? AND done=0",
                    (f"{today}%",)
                ).fetchall()
                self._ctx.refresh_events(
                    [{"title": r["title"], "datetime": r["datetime"]} for r in rows]
                )
            if self.screen_monitor:
                self._ctx.set_screen_ctx(self.screen_monitor.get_active_window())
            if self.bridge:
                self._ctx.set_hw_status(self.bridge.client_count)
        except Exception:
            pass

    def _update_skill_chips(self):
        try:
            from core.skills.registry import SkillRegistry
            chips = [(s.name, s.name.replace("_", " ").title(), s.enabled)
                     for s in SkillRegistry.all()]
            self._input.set_skills(chips)
        except Exception:
            self._input.set_skills([
                ("planner",    "Planner",    True),
                ("health",     "Health",     True),
                ("smart_home", "Smart Home", True),
                ("code",       "Code",       True),
                ("filesystem", "Filesystem", False),
                ("mcp",        "MCP",        False),
            ])

    # ── Window events ─────────────────────────────────────────────────────────

    def closeEvent(self, event):
        self._stop_screen_monitor()
        self._stop_bridge()
        if self.router:
            self.router.stop_all()
        event.accept()
