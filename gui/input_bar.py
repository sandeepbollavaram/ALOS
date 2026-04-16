"""
ALOS GUI v2 — Input Bar
Multi-tab input (Chat / Voice / Code) with active skill chips row.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLabel,
    QPushButton, QTabWidget, QSizePolicy, QScrollArea, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QKeyEvent, QFont
from gui.styles import P


# ── Auto-resize text edit ─────────────────────────────────────────────────────

class _AutoTextEdit(QTextEdit):
    """QTextEdit that emits submit_requested on Ctrl+Enter / Shift+Enter=newline."""
    submit_requested = pyqtSignal()

    def __init__(self, placeholder: str, obj_name: str, parent=None):
        super().__init__(parent)
        self.setObjectName(obj_name)
        self.setPlaceholderText(placeholder)
        self.setAcceptRichText(False)
        self.setMinimumHeight(60)
        self.setMaximumHeight(120)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.document().contentsChanged.connect(self._resize)

    def keyPressEvent(self, e: QKeyEvent):
        # Ctrl+Enter or just Enter (without shift) submits
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(e)   # Shift+Enter = newline
            else:
                self.submit_requested.emit()
            return
        super().keyPressEvent(e)

    def _resize(self):
        doc_h = int(self.document().size().height())
        self.setFixedHeight(min(120, max(60, doc_h + 16)))


# ── Voice tab ────────────────────────────────────────────────────────────────

class _VoiceTab(QWidget):
    mic_toggled = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listening = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._btn = QPushButton("  ◉  Hold to Speak")
        self._btn.setObjectName("sendBtn")
        self._btn.setFixedSize(180, 44)
        self._btn.clicked.connect(self._toggle)

        self._status = QLabel("Click the button or press Space to start listening")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setStyleSheet(
            f"color: {P['text_muted']}; font-size: 11px; padding-top: 8px;"
        )

        lay.addWidget(self._btn, 0, Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._status)

    def _toggle(self):
        self._listening = not self._listening
        if self._listening:
            self._btn.setText("  ■  Listening...")
            self._btn.setStyleSheet(
                f"background: {P['error']}; color: white; border-radius: 6px; "
                f"padding: 8px 20px; font-size: 12px; font-weight: 700;"
            )
            self._status.setText("Listening — speak now")
        else:
            self._btn.setText("  ◉  Hold to Speak")
            self._btn.setStyleSheet("")   # Reset to QSS default
            self._status.setText("Click the button or press Space to start listening")
        self.mic_toggled.emit(self._listening)

    def set_listening(self, state: bool):
        if state != self._listening:
            self._toggle()


# ── Skill chips row ───────────────────────────────────────────────────────────

class SkillChipsBar(QWidget):
    """Horizontal scroll area of active skill/MCP chip buttons."""

    chip_toggled = pyqtSignal(str, bool)   # (skill_id, active)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._chips: dict[str, QPushButton] = {}
        self._states: dict[str, bool] = {}

        outer = QHBoxLayout(self)
        outer.setContentsMargins(10, 4, 10, 4)
        outer.setSpacing(0)

        lbl = QLabel("Tools:")
        lbl.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 10px; padding-right: 6px;"
        )
        outer.addWidget(lbl)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFixedHeight(30)
        self._scroll.setStyleSheet("background: transparent; border: none;")

        self._chip_container = QWidget()
        self._chip_container.setStyleSheet("background: transparent;")
        self._chip_layout = QHBoxLayout(self._chip_container)
        self._chip_layout.setContentsMargins(0, 0, 0, 0)
        self._chip_layout.setSpacing(5)
        self._chip_layout.addStretch(1)

        self._scroll.setWidget(self._chip_container)
        outer.addWidget(self._scroll, 1)

    def set_skills(self, skills: list[tuple[str, str, bool]]):
        """
        skills = [(id, label, active), ...]
        """
        # Clear old chips
        for c in self._chips.values():
            c.deleteLater()
        self._chips.clear()
        self._states.clear()

        # Remove stretch, re-add chips, then stretch
        while self._chip_layout.count():
            self._chip_layout.takeAt(0)

        for skill_id, label, active in skills:
            btn = QPushButton(label)
            btn.setObjectName("skillChip")
            btn.setProperty("active", active)
            btn.setCheckable(True)
            btn.setChecked(active)
            btn.clicked.connect(lambda checked, sid=skill_id: self._on_chip(sid, checked))
            self._chip_layout.addWidget(btn)
            self._chips[skill_id] = btn
            self._states[skill_id] = active

        self._chip_layout.addStretch(1)

    def _on_chip(self, skill_id: str, checked: bool):
        btn = self._chips.get(skill_id)
        if btn:
            btn.setProperty("active", checked)
            btn.setStyle(btn.style())
        self.chip_toggled.emit(skill_id, checked)


# ── Input Bar ─────────────────────────────────────────────────────────────────

class InputBar(QWidget):
    """
    Bottom input area with three tabs: Chat, Voice, Code.
    Signals:
        message_submitted(text, mode)   — user submitted input
        mic_toggled(bool)               — mic on/off
        chip_toggled(skill_id, active)  — skill chip toggled
    """
    message_submitted = pyqtSignal(str, str)   # (text, mode: "chat"|"code")
    mic_toggled       = pyqtSignal(bool)
    chip_toggled      = pyqtSignal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("inputArea")
        self._busy = False
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Skill chips row
        self._chips = SkillChipsBar()
        self._chips.chip_toggled.connect(self.chip_toggled)
        layout.addWidget(self._chips)

        # Tabs
        self._tabs = QTabWidget()
        self._tabs.setObjectName("inputTabs")
        self._tabs.tabBar().setExpanding(False)

        layout.addWidget(self._tabs)

        # ── Chat tab ──────────────────────────────────────────────────────────
        chat_tab = QWidget()
        ct_lay = QHBoxLayout(chat_tab)
        ct_lay.setContentsMargins(10, 8, 10, 10)
        ct_lay.setSpacing(8)

        self._chat_input = _AutoTextEdit(
            "Ask ALOS anything… (Enter to send, Shift+Enter for newline)",
            "chatInput"
        )
        self._chat_input.submit_requested.connect(lambda: self._submit("chat"))

        self._send_btn = QPushButton("Send  ⏎")
        self._send_btn.setObjectName("sendBtn")
        self._send_btn.setFixedSize(90, 44)
        self._send_btn.clicked.connect(lambda: self._submit("chat"))

        ct_lay.addWidget(self._chat_input)
        ct_lay.addWidget(self._send_btn, 0, Qt.AlignmentFlag.AlignBottom)
        self._tabs.addTab(chat_tab, "  Chat  ")

        # ── Voice tab ─────────────────────────────────────────────────────────
        self._voice_tab = _VoiceTab()
        self._voice_tab.mic_toggled.connect(self.mic_toggled)
        self._tabs.addTab(self._voice_tab, "  Voice  ")

        # ── Code tab ──────────────────────────────────────────────────────────
        code_tab = QWidget()
        co_lay = QHBoxLayout(code_tab)
        co_lay.setContentsMargins(10, 8, 10, 10)
        co_lay.setSpacing(8)

        self._code_input = _AutoTextEdit(
            "Describe the code you want ALOS to write…",
            "codeInput"
        )
        self._code_input.submit_requested.connect(lambda: self._submit("code"))

        code_btn = QPushButton("Run  ▶")
        code_btn.setObjectName("sendBtn")
        code_btn.setFixedSize(90, 44)
        code_btn.clicked.connect(lambda: self._submit("code"))

        co_lay.addWidget(self._code_input)
        co_lay.addWidget(code_btn, 0, Qt.AlignmentFlag.AlignBottom)
        self._tabs.addTab(code_tab, "  Code  ")

    # ── Submit ────────────────────────────────────────────────────────────────

    def _submit(self, mode: str):
        if self._busy:
            return
        if mode == "code":
            text = self._code_input.toPlainText().strip()
            self._code_input.clear()
        else:
            text = self._chat_input.toPlainText().strip()
            self._chat_input.clear()

        if not text:
            return
        self.message_submitted.emit(text, mode)

    # ── Public API ────────────────────────────────────────────────────────────

    def set_busy(self, busy: bool):
        self._busy = busy
        self._send_btn.setEnabled(not busy)
        self._send_btn.setText("…" if busy else "Send  ⏎")

    def set_skills(self, skills: list[tuple[str, str, bool]]):
        self._chips.set_skills(skills)

    def set_voice_listening(self, state: bool):
        self._voice_tab.set_listening(state)
