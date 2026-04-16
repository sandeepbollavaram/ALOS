"""
ALOS GUI v2 — Chat Panel
Professional message bubbles with intent badges and animated thinking dots.
"""

import re
import time
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QSizePolicy, QTextEdit,
)
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QColor, QPalette, QFont, QTextCursor
from gui.styles import P, INTENT_STYLE


# ── Intent Badge ──────────────────────────────────────────────────────────────

class IntentBadge(QLabel):
    """Colored pill showing the handler intent."""
    def __init__(self, intent: str, parent=None):
        super().__init__(parent)
        bg, fg = INTENT_STYLE.get(intent, INTENT_STYLE["unknown"])
        label = intent.replace("_", " ").title()
        self.setText(f" {label} ")
        self.setStyleSheet(
            f"background: {bg}; color: {fg}; border-radius: 8px; "
            f"font-size: 9px; font-weight: 700; letter-spacing: 0.5px; "
            f"padding: 2px 6px;"
        )
        self.setFixedHeight(16)


# ── Thinking Animation ────────────────────────────────────────────────────────

class ThinkingDots(QLabel):
    """Three animated dots: ●  ●  ●"""
    def __init__(self, parent=None):
        super().__init__("●  ●  ●", parent)
        self.setStyleSheet(
            f"color: {P['cyan_dim']}; font-size: 18px; "
            f"padding: 4px 2px; letter-spacing: 4px;"
        )
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(400)

    def _tick(self):
        frames = ["●  ○  ○", "○  ●  ○", "○  ○  ●", "○  ●  ○"]
        self._frame = (self._frame + 1) % len(frames)
        self.setText(frames[self._frame])

    def stop(self):
        self._timer.stop()


# ── Code block renderer ───────────────────────────────────────────────────────

def _render_text(raw: str) -> str:
    """Convert markdown code fences to styled HTML for QTextEdit."""
    # Escape HTML entities first
    raw = raw.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Replace ``` code blocks
    raw = re.sub(
        r"```(\w*)\n(.*?)```",
        lambda m: (
            f'<pre style="background:{P["bg_sidebar"]};color:#FFB347;'
            f'border:1px solid {P["border"]};border-radius:4px;'
            f'padding:8px;font-family:Consolas,monospace;font-size:11px;'
            f'white-space:pre-wrap;">'
            f'<span style="color:{P["text_muted"]};font-size:9px;">{m.group(1)}</span>\n'
            f'{m.group(2)}</pre>'
        ),
        raw,
        flags=re.DOTALL,
    )
    # Replace `inline code`
    raw = re.sub(
        r"`([^`]+)`",
        f'<code style="background:{P["bg_sidebar"]};color:#FFB347;'
        f'font-family:Consolas,monospace;padding:1px 4px;border-radius:3px;">'
        r'\1</code>',
        raw,
    )
    # Newlines → <br>
    raw = raw.replace("\n", "<br>")
    return raw


# ── Single message widget ─────────────────────────────────────────────────────

class MessageWidget(QFrame):
    """
    One chat message bubble.
    role = "user" | "alos"
    intent = intent string (shown as badge on alos messages)
    """
    def __init__(self, role: str, text: str, intent: str = "", parent=None):
        super().__init__(parent)
        self.role   = role
        self.intent = intent
        self._build(text)

    def _build(self, text: str):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 4, 10, 4)
        outer.setSpacing(3)

        # Meta row (timestamp + intent badge for ALOS)
        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)

        ts = QLabel(time.strftime("%H:%M"))
        ts.setObjectName("msgMeta")

        if self.role == "alos":
            sender = QLabel("ALOS")
            sender.setStyleSheet(
                f"color: {P['cyan_dim']}; font-size: 10px; font-weight: 600;"
            )
            meta_row.addWidget(sender)
            if self.intent:
                meta_row.addWidget(IntentBadge(self.intent))
            meta_row.addStretch(1)
            meta_row.addWidget(ts)
        else:
            meta_row.addStretch(1)
            sender = QLabel("You")
            sender.setStyleSheet(
                f"color: {P['text_muted']}; font-size: 10px;"
            )
            meta_row.addWidget(sender)
            meta_row.addWidget(ts)

        outer.addLayout(meta_row)

        # Bubble alignment wrapper
        align_row = QHBoxLayout()
        align_row.setSpacing(0)

        bubble = QTextEdit()
        bubble.setReadOnly(True)
        bubble.setObjectName("msgAlos" if self.role == "alos" else "msgUser")
        bubble.setHtml(f"<div style='color:{P['text']};'>{_render_text(text)}</div>")
        bubble.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        bubble.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        bubble.setMaximumWidth(620)
        bubble.document().setDocumentMargin(0)
        # Auto-fit height
        bubble.document().contentsChanged.connect(lambda: self._fit(bubble))
        self._fit(bubble)

        if self.role == "user":
            align_row.addStretch(1)
        align_row.addWidget(bubble)
        if self.role == "alos":
            align_row.addStretch(1)

        outer.addLayout(align_row)

    @staticmethod
    def _fit(edit: QTextEdit):
        doc_h = int(edit.document().size().height())
        edit.setFixedHeight(max(40, doc_h + 18))


# ── Thinking bubble ───────────────────────────────────────────────────────────

class ThinkingBubble(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("msgThinking")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        self._dots = ThinkingDots(self)
        label = QLabel("Thinking  ")
        label.setStyleSheet(f"color: {P['text_muted']}; font-size: 11px; font-style: italic;")
        lay.addWidget(label)
        lay.addWidget(self._dots)
        lay.addStretch(1)
        # Outer alignment
        outer = QHBoxLayout()
        outer.setContentsMargins(10, 4, 10, 4)
        outer.addWidget(self)
        outer.addStretch(1)

    def stop_and_remove(self):
        self._dots.stop()
        self.deleteLater()


# ── System message ────────────────────────────────────────────────────────────

class SystemMessage(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(f"─── {text} ───", parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 10px; padding: 8px; "
            f"letter-spacing: 0.5px;"
        )


# ── Main Chat Panel ───────────────────────────────────────────────────────────

class ChatPanel(QWidget):
    """
    Scrollable message list. Main area of the ALOS window.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("chatPanel")
        self._thinking: ThinkingBubble | None = None
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("chatScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._container.setObjectName("chatPanel")
        self._msg_layout = QVBoxLayout(self._container)
        self._msg_layout.setContentsMargins(0, 12, 0, 12)
        self._msg_layout.setSpacing(0)
        self._msg_layout.addStretch(1)

        self._scroll.setWidget(self._container)
        layout.addWidget(self._scroll)

    # ── Public API ────────────────────────────────────────────────────────────

    def add_user_message(self, text: str):
        self._add_widget(MessageWidget("user", text))

    def add_alos_message(self, text: str, intent: str = "chat"):
        self._clear_thinking()
        self._add_widget(MessageWidget("alos", text, intent))

    def add_thinking(self):
        self._clear_thinking()
        self._thinking = ThinkingBubble()
        self._add_widget(self._thinking)

    def add_system(self, text: str):
        self._add_widget(SystemMessage(text))

    def clear(self):
        self._clear_thinking()
        # Remove all message widgets (keep the stretch at index 0)
        while self._msg_layout.count() > 1:
            item = self._msg_layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _add_widget(self, w: QWidget):
        self._msg_layout.addWidget(w)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _clear_thinking(self):
        if self._thinking:
            self._thinking.stop_and_remove()
            self._thinking = None

    def _scroll_to_bottom(self):
        sb = self._scroll.verticalScrollBar()
        sb.setValue(sb.maximum())
