"""
ALOS GUI v2 — Sidebar
Left navigation panel: logo, nav sections, connection status dot.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSizePolicy, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from gui.styles import P, SIDEBAR_W

# Nav items: (id, icon_char, label)
_NAV_ITEMS = [
    ("chat",       "◈",  "Chat"),
    ("planner",    "☑",  "Planner"),
    ("health",     "♥",  "Health"),
    ("smart_home", "⌂",  "Smart Home"),
    ("skills",     "⚙",  "Skills"),
    ("mcp",        "⬡",  "MCP Servers"),
    ("settings",   "⊛",  "Settings"),
]


class _Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet(f"background: {P['border_dim']}; border: none;")


class ALOSSidebar(QWidget):
    """
    Left navigation sidebar.
    Emits nav_changed(section_id) when user clicks a nav item.
    """
    nav_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(SIDEBAR_W)
        self._active   = "chat"
        self._nav_btns = {}
        self._ollama_ok = False
        self._build()
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._refresh_status)
        self._status_timer.start(8000)   # Refresh every 8s

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Logo block
        logo_block = QWidget()
        lb = QVBoxLayout(logo_block)
        lb.setContentsMargins(14, 12, 14, 10)
        lb.setSpacing(0)

        logo = QLabel("ALOS")
        logo.setObjectName("sidebarLogo")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ver = QLabel("v2.0 · Local AI")
        ver.setObjectName("sidebarVersion")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lb.addWidget(logo)
        lb.addWidget(ver)
        layout.addWidget(logo_block)
        layout.addWidget(_Divider())

        # Navigation buttons
        nav_block = QWidget()
        nb = QVBoxLayout(nav_block)
        nb.setContentsMargins(8, 10, 8, 10)
        nb.setSpacing(2)

        for nav_id, icon, label in _NAV_ITEMS:
            btn = QPushButton(f"  {icon}  {label}")
            btn.setObjectName("navBtn")
            btn.setFixedHeight(36)
            btn.setProperty("active", nav_id == self._active)
            btn.clicked.connect(lambda _, nid=nav_id: self._on_nav(nid))
            self._nav_btns[nav_id] = btn
            nb.addWidget(btn)
            if nav_id == "smart_home":
                nb.addWidget(_Divider())
                nb.addSpacing(4)

        layout.addWidget(nav_block)
        layout.addStretch(1)
        layout.addWidget(_Divider())

        # Status bar
        self._status_label = QLabel("  ● Ollama offline")
        self._status_label.setObjectName("statusDot")
        self._status_label.setStyleSheet(f"color: {P['error']};")
        layout.addWidget(self._status_label)
        layout.addSpacing(6)

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_nav(self, nav_id: str):
        if nav_id == self._active:
            return
        old = self._nav_btns.get(self._active)
        if old:
            old.setProperty("active", False)
            old.setStyle(old.style())
        self._active = nav_id
        btn = self._nav_btns.get(nav_id)
        if btn:
            btn.setProperty("active", True)
            btn.setStyle(btn.style())
        self.nav_changed.emit(nav_id)

    def _refresh_status(self):
        # Called periodically — caller should connect to set_ollama_status
        pass

    # ── Public API ────────────────────────────────────────────────────────────

    def set_active(self, nav_id: str):
        self._on_nav(nav_id)

    def set_ollama_status(self, online: bool):
        self._ollama_ok = online
        if online:
            self._status_label.setText("  ● Ollama online")
            self._status_label.setStyleSheet(
                f"color: {P['success']}; font-size: 9px; padding: 6px 12px;"
            )
        else:
            self._status_label.setText("  ● Ollama offline")
            self._status_label.setStyleSheet(
                f"color: {P['error']}; font-size: 9px; padding: 6px 12px;"
            )

    def set_hardware_status(self, clients: int):
        extra = f" · {clients} ESP32" if clients else ""
        if self._ollama_ok:
            self._status_label.setText(f"  ● Ollama online{extra}")
