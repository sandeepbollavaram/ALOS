"""
ALOS — Schedule / Task Side Panel  (Week 6)
Shows today's pending tasks (with checkboxes) and today's scheduled events.

Usage:
    panel = ScheduleWidget(planner=planner, memory=memory)
    panel.refresh()          # reload from DB
"""

from datetime import date, datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QCheckBox, QFrame, QPushButton,
    QLineEdit, QSizePolicy,
)
from PyQt6.QtCore    import Qt, pyqtSignal


class ScheduleWidget(QWidget):
    """
    Side panel: tasks + events for today.
    Emits task_completed(title) when a checkbox is ticked.
    """

    task_completed  = pyqtSignal(str)   # title of completed task
    task_added      = pyqtSignal(str)   # title of newly added task

    def __init__(self, planner=None, memory=None, parent=None):
        super().__init__(parent)
        self.planner = planner
        self.memory  = memory
        self._build_ui()
        self.refresh()

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # ── Header ────────────────────────────────────────────────────────────
        hdr = QLabel("TODAY")
        hdr.setObjectName("panel_header")
        root.addWidget(hdr)

        # ── Scrollable content area ───────────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._content_layout.setSpacing(4)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(self._content)
        root.addWidget(scroll, stretch=1)

        # ── Add task input ────────────────────────────────────────────────────
        add_row = QHBoxLayout()
        self._task_input = QLineEdit()
        self._task_input.setPlaceholderText("Add task...")
        self._task_input.setObjectName("task_input")
        self._task_input.returnPressed.connect(self._on_add_task)
        add_btn = QPushButton("+")
        add_btn.setObjectName("add_task_btn")
        add_btn.setFixedWidth(32)
        add_btn.clicked.connect(self._on_add_task)
        add_row.addWidget(self._task_input)
        add_row.addWidget(add_btn)
        root.addLayout(add_row)

        # ── Refresh button ────────────────────────────────────────────────────
        ref_btn = QPushButton("Refresh")
        ref_btn.setObjectName("refresh_btn")
        ref_btn.clicked.connect(self.refresh)
        root.addWidget(ref_btn)

    # ── Public API ────────────────────────────────────────────────────────────

    def refresh(self) -> None:
        """Clear and reload tasks + events from DB."""
        self._clear_content()
        self._load_tasks()
        self._load_events()

    def set_planner(self, planner) -> None:
        self.planner = planner
        self.refresh()

    # ── Internal loaders ──────────────────────────────────────────────────────

    def _clear_content(self):
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _load_tasks(self):
        self._add_section_label("Tasks")

        if not self.planner:
            self._add_info("Planner not available.")
            return

        tasks = self.planner.get_all_pending()
        if not tasks:
            self._add_info("No pending tasks.")
            return

        for task in tasks:
            self._add_task_row(task)

    def _load_events(self):
        self._add_section_label("Events")
        if not self.memory:
            self._add_info("No database.")
            return

        today = str(date.today())
        try:
            rows = self.memory._conn.execute(
                """SELECT title, event_datetime FROM schedule
                   WHERE event_datetime LIKE ? AND done=0
                   ORDER BY event_datetime ASC""",
                (f"{today}%",)
            ).fetchall()
        except Exception:
            rows = []

        if not rows:
            self._add_info("No events today.")
            return

        for row in rows:
            try:
                t = datetime.fromisoformat(row["event_datetime"]).strftime("%I:%M %p")
            except Exception:
                t = row["event_datetime"]
            label = QLabel(f"  {t}  —  {row['title']}")
            label.setObjectName("event_item")
            self._content_layout.addWidget(label)

    def _add_section_label(self, text: str):
        sep = QFrame()
        sep.setObjectName("section_sep")
        sep.setFrameShape(QFrame.Shape.HLine)
        self._content_layout.addWidget(sep)

        lbl = QLabel(text)
        lbl.setObjectName("section_label")
        self._content_layout.addWidget(lbl)

    def _add_info(self, text: str):
        lbl = QLabel(f"  {text}")
        lbl.setObjectName("info_label")
        self._content_layout.addWidget(lbl)

    def _add_task_row(self, task: dict):
        row    = QWidget()
        h_lay  = QHBoxLayout(row)
        h_lay.setContentsMargins(4, 2, 4, 2)
        h_lay.setSpacing(4)

        # Priority badge
        badge_map = {"high": "[!]", "medium": "[ ]", "low": "[-]"}
        badge_text = badge_map.get(task.get("priority", "medium"), "[ ]")
        badge_style_map = {"high": "task_badge_high", "medium": "task_badge_med", "low": "task_badge_low"}
        badge_style = badge_style_map.get(task.get("priority", "medium"), "task_badge_med")

        badge = QLabel(badge_text)
        badge.setObjectName(badge_style)
        badge.setFixedWidth(28)

        cb = QCheckBox(task["title"])
        cb.setObjectName("task_checkbox")
        cb.setProperty("task_title", task["title"])
        cb.stateChanged.connect(self._on_task_checked)

        h_lay.addWidget(badge)
        h_lay.addWidget(cb, stretch=1)
        self._content_layout.addWidget(row)

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_task_checked(self, state: int):
        if state == 2:   # Qt.CheckState.Checked
            cb = self.sender()
            title = cb.property("task_title")
            if title and self.planner:
                self.planner.complete_task(title)
                self.task_completed.emit(title)
                QTimer = __import__("PyQt6.QtCore", fromlist=["QTimer"]).QTimer
                QTimer.singleShot(600, self.refresh)

    def _on_add_task(self):
        title = self._task_input.text().strip()
        if not title:
            return
        if self.planner:
            self.planner.add_task(title)
        self._task_input.clear()
        self.task_added.emit(title)
        self.refresh()
