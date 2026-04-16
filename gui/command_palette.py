"""
ALOS GUI v2 — Command Palette
Ctrl+P overlay with fuzzy search across commands, skills, and MCP tools.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QWidget, QHBoxLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QKeyEvent
from gui.styles import P


# ── Default built-in commands ─────────────────────────────────────────────────

_BUILTIN = [
    ("/clear",          "Clear chat history",                "system"),
    ("/status",         "Show ALOS system status",           "system"),
    ("/brief",          "Morning briefing",                  "planner"),
    ("/tasks",          "Show pending tasks",                "planner"),
    ("/eod",            "End of day summary",                "planner"),
    ("/models",         "Switch Ollama model",               "system"),
    ("/health",         "Show health log",                   "health"),
    ("/reminders",      "Show pending reminders",            "reminder"),
    ("/skills",         "Open Skills panel",                 "skills"),
    ("/mcp",            "Open MCP Servers panel",            "mcp"),
    ("/settings",       "Open settings dialog",              "system"),
    ("/screen",         "Toggle screen monitor",             "system"),
    ("/hardware",       "Toggle hardware bridge",            "system"),
    ("/voice",          "Switch to voice input",             "voice"),
]


class _CmdItem(QWidget):
    """Custom list item widget showing command + description."""
    def __init__(self, command: str, description: str, category: str, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 5, 10, 5)
        lay.setSpacing(12)

        cmd_lbl = QLabel(command)
        cmd_lbl.setStyleSheet(
            f"color: {P['cyan']}; font-family: 'Consolas', monospace; "
            f"font-size: 12px; font-weight: 600; min-width: 140px;"
        )

        desc_lbl = QLabel(description)
        desc_lbl.setStyleSheet(f"color: {P['text_muted']}; font-size: 11px;")

        cat_lbl = QLabel(category)
        cat_lbl.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 9px; "
            f"border: 1px solid {P['border_dim']}; border-radius: 8px; "
            f"padding: 1px 6px;"
        )

        lay.addWidget(cmd_lbl)
        lay.addWidget(desc_lbl, 1)
        lay.addWidget(cat_lbl)


class CommandPalette(QDialog):
    """
    Floating command palette overlay (similar to VS Code Ctrl+P).
    Emits command_selected(command_str) when user picks an item.
    command_str is the raw command text (e.g. "/brief").
    """
    command_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumWidth(560)
        self.setMaximumHeight(420)
        self._commands = list(_BUILTIN)
        self._build()

    def _build(self):
        self.setObjectName("cmdPalette")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Search bar
        self._search = QLineEdit()
        self._search.setObjectName("cmdSearch")
        self._search.setPlaceholderText("  Type a command or search…")
        self._search.textChanged.connect(self._filter)
        lay.addWidget(self._search)

        # Results list
        self._list = QListWidget()
        self._list.setObjectName("cmdList")
        self._list.itemActivated.connect(self._select)
        lay.addWidget(self._list)

        hint = QLabel("  ↑↓ navigate   Enter select   Esc close")
        hint.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 10px; padding: 6px 12px; "
            f"border-top: 1px solid {P['border_dim']};"
        )
        lay.addWidget(hint)

        self._populate(self._commands)

    def _populate(self, items: list[tuple]):
        self._list.clear()
        for cmd, desc, cat in items:
            item = QListWidgetItem(self._list)
            w    = _CmdItem(cmd, desc, cat)
            item.setData(Qt.ItemDataRole.UserRole, cmd)
            item.setSizeHint(w.sizeHint())
            self._list.addItem(item)
            self._list.setItemWidget(item, w)

        if self._list.count() > 0:
            self._list.setCurrentRow(0)

    def _filter(self, text: str):
        q = text.lower().strip()
        if not q:
            self._populate(self._commands)
            return
        filtered = [
            c for c in self._commands
            if q in c[0].lower() or q in c[1].lower() or q in c[2].lower()
        ]
        self._populate(filtered)

    def _select(self, item: QListWidgetItem):
        cmd = item.data(Qt.ItemDataRole.UserRole)
        if cmd:
            self.command_selected.emit(cmd)
        self.close()

    def keyPressEvent(self, e: QKeyEvent):
        if e.key() == Qt.Key.Key_Escape:
            self.close()
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            item = self._list.currentItem()
            if item:
                self._select(item)
        elif e.key() == Qt.Key.Key_Up:
            row = max(0, self._list.currentRow() - 1)
            self._list.setCurrentRow(row)
        elif e.key() == Qt.Key.Key_Down:
            row = min(self._list.count() - 1, self._list.currentRow() + 1)
            self._list.setCurrentRow(row)
        else:
            super().keyPressEvent(e)

    # ── Public API ────────────────────────────────────────────────────────────

    def add_skill_commands(self, skills: list[tuple[str, str]]):
        """skills = [(id, description), ...]"""
        for sid, desc in skills:
            self._commands.append((f"/skill:{sid}", desc, "skill"))

    def add_mcp_commands(self, tools: list[tuple[str, str]]):
        """tools = [(tool_name, description), ...]"""
        for name, desc in tools:
            self._commands.append((f"@{name}", desc, "mcp"))

    def show_at(self, parent_widget: QWidget):
        """Centre the palette over the parent window."""
        if parent_widget:
            pr = parent_widget.rect()
            x  = parent_widget.mapToGlobal(pr.topLeft()).x() + (pr.width() - self.width()) // 2
            y  = parent_widget.mapToGlobal(pr.topLeft()).y() + 80
            self.move(x, y)
        self._search.clear()
        self._populate(self._commands)
        self.show()
        self._search.setFocus()
