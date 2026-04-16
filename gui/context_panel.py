"""
ALOS GUI v2 — Context Panel
Collapsible right panel: tasks, today's events, screen context, hardware status.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from gui.styles import P, CONTEXT_W


class _SectionTitle(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text.upper(), parent)
        self.setObjectName("contextTitle")


class _Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("contextCard")
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(2)

    def content_layout(self):
        return self._lay

    def clear(self):
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()


class ContextPanel(QWidget):
    """
    Right-side context panel. Collapsible.
    Call refresh_tasks(), refresh_events(), set_screen_ctx(), set_hw_status()
    to update content.
    """
    toggle_requested = pyqtSignal(bool)   # True = now visible

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("contextPanel")
        self.setFixedWidth(CONTEXT_W)
        self._visible = True
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header
        hdr = QWidget()
        hdr.setStyleSheet(f"background: {P['bg_sidebar']};")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(12, 8, 8, 8)
        title = QLabel("Context")
        title.setStyleSheet(
            f"color: {P['text_muted']}; font-size: 10px; font-weight: 700; letter-spacing: 2px;"
        )
        close_btn = QPushButton("✕")
        close_btn.setObjectName("iconBtn")
        close_btn.setFixedSize(22, 22)
        close_btn.clicked.connect(self._toggle)
        hdr_lay.addWidget(title)
        hdr_lay.addStretch(1)
        hdr_lay.addWidget(close_btn)
        outer.addWidget(hdr)

        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("background: transparent; border: none;")

        content = QWidget()
        content.setStyleSheet(f"background: {P['bg_sidebar']};")
        self._content_lay = QVBoxLayout(content)
        self._content_lay.setContentsMargins(0, 0, 0, 12)
        self._content_lay.setSpacing(0)

        # ── Tasks ──────────────────────────────────────────────────────────
        self._content_lay.addWidget(_SectionTitle("  Tasks"))
        self._tasks_card = _Card()
        self._content_lay.addWidget(self._tasks_card)

        # ── Events ─────────────────────────────────────────────────────────
        self._content_lay.addWidget(_SectionTitle("  Today's Events"))
        self._events_card = _Card()
        self._content_lay.addWidget(self._events_card)

        # ── Screen Context ─────────────────────────────────────────────────
        self._content_lay.addWidget(_SectionTitle("  Active Window"))
        self._screen_card = _Card()
        self._content_lay.addWidget(self._screen_card)

        # ── Hardware ───────────────────────────────────────────────────────
        self._content_lay.addWidget(_SectionTitle("  Hardware"))
        self._hw_card = _Card()
        self._content_lay.addWidget(self._hw_card)

        self._content_lay.addStretch(1)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

    # ── Public API ────────────────────────────────────────────────────────────

    def refresh_tasks(self, tasks: list[dict]):
        """tasks = [{"title": str, "priority": "high|medium|low"}, ...]"""
        self._tasks_card.clear()
        lay = self._tasks_card.content_layout()
        if not tasks:
            empty = QLabel("  No pending tasks")
            empty.setStyleSheet(f"color: {P['text_dim']}; font-size: 11px; padding: 4px 0;")
            lay.addWidget(empty)
            return
        for t in tasks[:8]:
            priority = t.get("priority", "medium")
            icon = {"high": "⚑ ", "medium": "· ", "low": "○ "}.get(priority, "· ")
            obj  = "taskItemHigh" if priority == "high" else "taskItem"
            lbl  = QLabel(f"  {icon}{t['title'][:28]}")
            lbl.setObjectName(obj)
            lay.addWidget(lbl)

    def refresh_events(self, events: list[dict]):
        """events = [{"title": str, "datetime": str}, ...]"""
        self._events_card.clear()
        lay = self._events_card.content_layout()
        if not events:
            empty = QLabel("  No events today")
            empty.setStyleSheet(f"color: {P['text_dim']}; font-size: 11px; padding: 4px 0;")
            lay.addWidget(empty)
            return
        for e in events[:5]:
            dt    = e.get("datetime", "")[:16].split("T")[-1][:5]
            title = e["title"][:24]
            lbl   = QLabel(f"  {dt}  {title}")
            lbl.setStyleSheet(f"color: {P['text']}; font-size: 11px; padding: 2px 0;")
            lay.addWidget(lbl)

    def set_screen_ctx(self, window_title: str):
        self._screen_card.clear()
        lbl = QLabel(f"  {window_title[:32] or 'Unknown'}")
        lbl.setStyleSheet(
            f"color: {P['text_muted']}; font-size: 11px; padding: 4px 0; "
            f"font-style: italic;"
        )
        lbl.setWordWrap(True)
        self._screen_card.content_layout().addWidget(lbl)

    def set_hw_status(self, clients: int, relays: dict[int, bool] | None = None):
        self._hw_card.clear()
        lay = self._hw_card.content_layout()

        conn_color = P["success"] if clients > 0 else P["text_dim"]
        conn_lbl = QLabel(
            f"  ESP32: {'● ' + str(clients) + ' connected' if clients else '○ not connected'}"
        )
        conn_lbl.setStyleSheet(f"color: {conn_color}; font-size: 11px; padding: 2px 0;")
        lay.addWidget(conn_lbl)

        if relays:
            for rid, state in relays.items():
                name = {1: "Light", 2: "Fan", 3: "AC", 4: "Heater"}.get(rid, f"Relay {rid}")
                col  = P["cyan"] if state else P["text_dim"]
                r_lbl = QLabel(f"  {name}: {'ON' if state else 'off'}")
                r_lbl.setStyleSheet(f"color: {col}; font-size: 10px; padding: 1px 0;")
                lay.addWidget(r_lbl)

    # ── Toggle ────────────────────────────────────────────────────────────────

    def _toggle(self):
        self._visible = not self._visible
        self.setVisible(self._visible)
        self.toggle_requested.emit(self._visible)
