"""
ALOS GUI v2 — Toast Notification Manager
Non-intrusive bottom-right floating toasts for reminders and alerts.
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint, pyqtProperty
from PyQt6.QtGui import QColor
from gui.styles import P

_TOAST_W  = 300
_TOAST_GAP = 10
_TOAST_MARGIN = 20


class Toast(QWidget):
    """Single floating toast notification."""

    def __init__(self, title: str, body: str, kind: str = "info",
                 duration_ms: int = 5000, parent=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(_TOAST_W)

        kind_colors = {
            "info"    : P["cyan"],
            "reminder": P["warning"],
            "success" : P["success"],
            "error"   : P["error"],
        }
        accent = kind_colors.get(kind, P["cyan"])

        self._build(title, body, accent)
        self._anim_opacity = 255

        # Auto-dismiss
        if duration_ms > 0:
            QTimer.singleShot(duration_ms, self._dismiss)

    def _build(self, title: str, body: str, accent: str):
        frame = QWidget(self)
        frame.setObjectName("toast")
        frame.setStyleSheet(
            f"QWidget#toast {{ "
            f"background: {P['bg_card']}; "
            f"border: 1px solid {P['border_bright']}; "
            f"border-left: 3px solid {accent}; "
            f"border-radius: 8px; padding: 10px 14px; }}"
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)

        lay = QVBoxLayout(frame)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(3)

        # Header row
        hdr = QHBoxLayout()
        title_lbl = QLabel(title)
        title_lbl.setObjectName("toastTitle")
        title_lbl.setStyleSheet(
            f"color: {P['text']}; font-weight: 600; font-size: 12px;"
        )

        close_btn = QPushButton("✕")
        close_btn.setStyleSheet(
            f"background: transparent; color: {P['text_muted']}; "
            f"border: none; font-size: 11px; padding: 0 2px;"
        )
        close_btn.setFixedSize(18, 18)
        close_btn.clicked.connect(self._dismiss)

        hdr.addWidget(title_lbl)
        hdr.addStretch(1)
        hdr.addWidget(close_btn)
        lay.addLayout(hdr)

        # Body
        if body:
            body_lbl = QLabel(body)
            body_lbl.setObjectName("toastBody")
            body_lbl.setStyleSheet(
                f"color: {P['text_muted']}; font-size: 11px;"
            )
            body_lbl.setWordWrap(True)
            lay.addWidget(body_lbl)

        self.adjustSize()

    def _dismiss(self):
        self.hide()
        self.deleteLater()


# ── Toast Manager ─────────────────────────────────────────────────────────────

class ToastManager:
    """
    Manages a stack of toast notifications anchored to the bottom-right
    of the given parent window.

    Usage:
        manager = ToastManager(main_window)
        manager.show("Reminder", "Team meeting in 5 minutes", kind="reminder")
    """

    def __init__(self, parent: QWidget):
        self._parent = parent
        self._toasts: list[Toast] = []
        # Periodic cleanup — remove hidden/deleted toasts without signal lambdas
        self._cleanup_timer = QTimer(parent)
        self._cleanup_timer.timeout.connect(self._cleanup)
        self._cleanup_timer.start(1000)

    def show(self, title: str, body: str = "",
             kind: str = "info", duration_ms: int = 5000):
        t = Toast(title, body, kind, duration_ms, parent=None)
        self._toasts.append(t)
        self._reposition()
        t.show()

    def _remove(self, toast: Toast):
        if toast in self._toasts:
            self._toasts.remove(toast)
        self._reposition()

    def _cleanup(self):
        self._toasts = [t for t in self._toasts if t.isVisible()]
        if self._toasts:
            self._reposition()

    def _reposition(self):
        # Clean up destroyed toasts
        self._toasts = [t for t in self._toasts if t.isVisible()]

        parent_geom = self._parent.frameGeometry()
        base_x = parent_geom.right()  - _TOAST_W - _TOAST_MARGIN
        base_y = parent_geom.bottom() - _TOAST_MARGIN

        for i, toast in enumerate(reversed(self._toasts)):
            toast.adjustSize()
            y = base_y - toast.height() - i * (toast.height() + _TOAST_GAP)
            toast.move(base_x, y)

    def show_reminder(self, label: str, when: str = ""):
        body = f"Due: {when}" if when else ""
        self.show(f"⏰ {label}", body, kind="reminder", duration_ms=10000)

    def show_health(self, message: str):
        self.show("ALOS Health Check-in", message, kind="info", duration_ms=8000)
