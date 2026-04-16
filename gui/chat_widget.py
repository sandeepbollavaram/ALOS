"""
ALOS — Chat Widget  (Week 6)
Scrollable chat panel with Sandy (right) and ALOS (left) message bubbles.

Usage:
    chat = ChatWidget()
    chat.add_message("user",      "What tasks do I have today?")
    chat.add_message("assistant", "You have 3 tasks.", intent="planner")
    chat.add_thinking()     # shows "ALOS is thinking..." placeholder
    chat.clear_thinking()   # removes placeholder before adding real reply
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QFrame, QSizePolicy,
)
from PyQt6.QtCore    import Qt, QTimer
from PyQt6.QtGui     import QFont


# ── Intent icon map ───────────────────────────────────────────────────────────
_INTENT_BADGE = {
    "chat"           : "chat",
    "schedule"       : "schedule",
    "reminder"       : "reminder",
    "health"         : "health",
    "system_command" : "system",
    "smart_home"     : "smart home",
    "code"           : "code",
    "planner"        : "planner",
}


class ChatWidget(QScrollArea):
    """
    Scrollable conversation view.
    Exposes add_message(), add_thinking(), clear_thinking().
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self._container = QWidget()
        self._container.setObjectName("chat_container")
        self._layout = QVBoxLayout(self._container)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._layout.setSpacing(6)
        self._layout.setContentsMargins(12, 12, 12, 12)
        self.setWidget(self._container)

        self._thinking_widget = None

    # ── Public API ────────────────────────────────────────────────────────────

    def add_message(self, role: str, text: str,
                    intent: str = None, handler: str = None) -> None:
        """
        Add a message bubble.
        role: "user" | "assistant"
        """
        is_user = (role == "user")
        outer   = QWidget()
        h_lay   = QHBoxLayout(outer)
        h_lay.setContentsMargins(0, 0, 0, 0)
        h_lay.setSpacing(0)

        # Build the bubble (possibly with intent label below)
        bubble_wrap  = QWidget()
        bubble_vlay  = QVBoxLayout(bubble_wrap)
        bubble_vlay.setContentsMargins(0, 0, 0, 0)
        bubble_vlay.setSpacing(2)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        label.setMaximumWidth(520)
        label.setObjectName("bubble_user" if is_user else "bubble_alos")
        bubble_vlay.addWidget(label)

        if not is_user and intent:
            badge_text = _INTENT_BADGE.get(intent, intent)
            badge = QLabel(f"  {badge_text}  ({handler or ''})")
            badge.setObjectName("intent_badge")
            bubble_vlay.addWidget(badge)

        if is_user:
            h_lay.addStretch()
            h_lay.addWidget(bubble_wrap)
        else:
            h_lay.addWidget(bubble_wrap)
            h_lay.addStretch()

        self._layout.addWidget(outer)
        QTimer.singleShot(30, self._scroll_to_bottom)

    def add_thinking(self) -> None:
        """Show an animated 'ALOS is thinking...' placeholder."""
        if self._thinking_widget:
            return
        outer  = QWidget()
        h_lay  = QHBoxLayout(outer)
        h_lay.setContentsMargins(0, 0, 0, 0)
        label  = QLabel("  ALOS is thinking...")
        label.setObjectName("bubble_thinking")
        h_lay.addWidget(label)
        h_lay.addStretch()
        self._thinking_widget = outer
        self._layout.addWidget(outer)
        QTimer.singleShot(30, self._scroll_to_bottom)

    def clear_thinking(self) -> None:
        """Remove the thinking placeholder."""
        if self._thinking_widget:
            self._layout.removeWidget(self._thinking_widget)
            self._thinking_widget.deleteLater()
            self._thinking_widget = None

    def add_system(self, text: str) -> None:
        """Add a centred system/info line (for briefings, alerts, etc.)."""
        label = QLabel(text)
        label.setObjectName("bubble_system")
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._layout.addWidget(label)
        QTimer.singleShot(30, self._scroll_to_bottom)

    def clear(self) -> None:
        self.clear_thinking()
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _scroll_to_bottom(self) -> None:
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())
