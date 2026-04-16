"""
ALOS GUI v2 — MCP Servers Panel
Browse connected MCP servers, add new ones, view available tools.
Opens as a modal dialog from the sidebar or Ctrl+P → /mcp.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QWidget, QFrame, QLineEdit, QComboBox,
    QFormLayout, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from gui.styles import P


class _ServerCard(QFrame):
    """Card showing one MCP server with its status and tools."""
    disconnect_requested = pyqtSignal(str)
    connect_requested    = pyqtSignal(str)

    def __init__(self, name: str, srv, parent=None):
        super().__init__(parent)
        self.srv_name = name
        self.srv      = srv
        self.setStyleSheet(
            f"QFrame {{ background: {P['bg_card']}; border: 1px solid {P['border']}; "
            f"border-radius: 8px; margin: 4px 0; }}"
        )
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        # Header
        hdr = QHBoxLayout()
        name_lbl = QLabel(self.srv_name)
        name_lbl.setStyleSheet(
            f"color: {P['text']}; font-size: 13px; font-weight: 700;"
        )

        connected = getattr(self.srv, "connected", False)
        dot_color = P["success"] if connected else P["error"]
        dot       = QLabel("●")
        dot.setStyleSheet(f"color: {dot_color}; font-size: 12px;")

        status = QLabel("connected" if connected else "disconnected")
        status.setStyleSheet(f"color: {dot_color}; font-size: 10px;")

        if connected:
            act_btn = QPushButton("Disconnect")
            act_btn.clicked.connect(lambda: self.disconnect_requested.emit(self.srv_name))
        else:
            act_btn = QPushButton("Connect")
            act_btn.clicked.connect(lambda: self.connect_requested.emit(self.srv_name))

        act_btn.setFixedSize(88, 26)
        act_btn.setStyleSheet(
            f"background: {P['bg_hover']}; color: {P['text']}; "
            f"border: 1px solid {P['border']}; border-radius: 5px; font-size: 10px;"
        )

        hdr.addWidget(dot)
        hdr.addWidget(name_lbl)
        hdr.addWidget(status)
        hdr.addStretch(1)
        hdr.addWidget(act_btn)
        lay.addLayout(hdr)

        # Transport type
        kind = "stdio" if hasattr(self.srv, "_command") else "http"
        kind_lbl = QLabel(f"Transport: {kind}")
        kind_lbl.setStyleSheet(f"color: {P['text_dim']}; font-size: 10px;")
        lay.addWidget(kind_lbl)

        # Tools list
        tools = getattr(self.srv, "_tools", [])
        if tools:
            t_names = "  ·  ".join(
                f"<span style='color:{P[\"cyan_dim\"]}'>{t.get('name','?')}</span>"
                for t in tools[:8]
            )
            if len(tools) > 8:
                t_names += f"  <span style='color:{P[\"text_dim\"]}'>+{len(tools)-8} more</span>"
            tools_lbl = QLabel(f"Tools ({len(tools)}): " + t_names)
            tools_lbl.setStyleSheet(f"color: {P['text_muted']}; font-size: 10px;")
            tools_lbl.setTextFormat(Qt.TextFormat.RichText)
            tools_lbl.setWordWrap(True)
            lay.addWidget(tools_lbl)
        elif connected:
            lay.addWidget(QLabel(
                "<i>No tools exposed</i>"
            ).setStyleSheet(f"color: {P['text_dim']}; font-size: 10px;") or QLabel())


# ── Add Server dialog ─────────────────────────────────────────────────────────

class _AddServerDialog(QDialog):
    """Inline form to add a new stdio or HTTP MCP server."""
    server_added = pyqtSignal(str, str, str)   # (name, type, command_or_url)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add MCP Server")
        self.setMinimumWidth(420)
        self.setModal(True)
        self.setStyleSheet(
            f"QDialog {{ background: {P['bg_card']}; color: {P['text']}; }}"
            f"QLabel {{ color: {P['text']}; }}"
            f"QLineEdit {{ background: {P['bg_input']}; color: {P['text']}; "
            f"border: 1px solid {P['border']}; border-radius: 4px; padding: 4px 8px; }}"
            f"QComboBox {{ background: {P['bg_input']}; color: {P['text']}; "
            f"border: 1px solid {P['border']}; border-radius: 4px; padding: 4px 8px; }}"
        )
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        title = QLabel("Add MCP Server")
        title.setStyleSheet(
            f"color: {P['cyan']}; font-size: 14px; font-weight: 700;"
        )
        root.addWidget(title)

        form = QFormLayout()
        form.setVerticalSpacing(10)

        self._name = QLineEdit()
        self._name.setPlaceholderText("e.g. filesystem")
        form.addRow("Name:", self._name)

        self._type = QComboBox()
        self._type.addItems(["stdio", "http"])
        self._type.currentTextChanged.connect(self._on_type_change)
        form.addRow("Type:", self._type)

        self._cmd = QLineEdit()
        self._cmd.setPlaceholderText("npx -y @modelcontextprotocol/server-filesystem /path")
        form.addRow("Command:", self._cmd)

        self._url = QLineEdit()
        self._url.setPlaceholderText("http://localhost:3001")
        self._url.setVisible(False)
        self._url_lbl = QLabel("URL:")
        self._url_lbl.setVisible(False)
        form.addRow(self._url_lbl, self._url)

        root.addLayout(form)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        cancel = QPushButton("Cancel")
        cancel.setFixedSize(80, 30)
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)

        add = QPushButton("Add")
        add.setFixedSize(80, 30)
        add.setStyleSheet(
            f"background: {P['cyan']}; color: #000; font-weight: 700; "
            f"border-radius: 5px; border: none;"
        )
        add.clicked.connect(self._on_add)
        btn_row.addWidget(add)
        root.addLayout(btn_row)

    def _on_type_change(self, t: str):
        is_stdio = t == "stdio"
        self._cmd.setVisible(is_stdio)
        form = self.layout().itemAt(1).layout()
        for i in range(form.rowCount()):
            lbl = form.itemAt(i, QFormLayout.ItemRole.LabelRole)
            fld = form.itemAt(i, QFormLayout.ItemRole.FieldRole)
            if lbl and "Command" in lbl.widget().text():
                lbl.widget().setVisible(is_stdio)
        self._url.setVisible(not is_stdio)
        self._url_lbl.setVisible(not is_stdio)

    def _on_add(self):
        name = self._name.text().strip()
        t    = self._type.currentText()
        val  = self._cmd.text().strip() if t == "stdio" else self._url.text().strip()
        if not name or not val:
            return
        self.server_added.emit(name, t, val)
        self.accept()


# ── Main MCP Panel ────────────────────────────────────────────────────────────

class MCPPanel(QDialog):
    """
    Modal dialog showing all registered MCP servers.
    Allows connecting, disconnecting, and adding new servers.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ALOS — MCP Servers")
        self.setMinimumSize(600, 500)
        self.setModal(True)
        self.setStyleSheet(
            f"QDialog {{ background: {P['bg_deep']}; color: {P['text']}; "
            f"font-family: 'Segoe UI', sans-serif; }}"
        )
        self._build()
        self._refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        hdr = QWidget()
        hdr.setStyleSheet(f"background: {P['bg_sidebar']};")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(20, 14, 20, 14)

        title = QLabel("⬡  MCP Servers")
        title.setStyleSheet(
            f"color: {P['text']}; font-size: 15px; font-weight: 700;"
        )

        add_btn = QPushButton("+ Add Server")
        add_btn.setFixedSize(110, 30)
        add_btn.setStyleSheet(
            f"background: {P['cyan']}; color: #000; font-weight: 700; "
            f"border-radius: 5px; border: none; font-size: 11px;"
        )
        add_btn.clicked.connect(self._on_add)

        hdr_lay.addWidget(title)
        hdr_lay.addStretch(1)
        hdr_lay.addWidget(add_btn)
        root.addWidget(hdr)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {P['border_dim']}; border: none;")
        root.addWidget(div)

        # Info bar
        self._info_bar = QLabel(
            "  MCP (Model Context Protocol) servers extend ALOS with external tools."
        )
        self._info_bar.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 10px; "
            f"background: {P['bg_input']}; padding: 6px 20px; "
            f"border-bottom: 1px solid {P['border_dim']};"
        )
        root.addWidget(self._info_bar)

        # Scroll area for server cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._content = QWidget()
        self._content.setStyleSheet(f"background: {P['bg_deep']};")
        self._cards_lay = QVBoxLayout(self._content)
        self._cards_lay.setContentsMargins(16, 12, 16, 16)
        self._cards_lay.setSpacing(0)
        self._cards_lay.addStretch(1)

        scroll.setWidget(self._content)
        root.addWidget(scroll, 1)

        # Footer
        footer = QWidget()
        footer.setStyleSheet(f"background: {P['bg_sidebar']};")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(16, 10, 16, 10)

        self._status_lbl = QLabel("")
        self._status_lbl.setStyleSheet(f"color: {P['text_muted']}; font-size: 10px;")
        footer_lay.addWidget(self._status_lbl)
        footer_lay.addStretch(1)

        refresh_btn = QPushButton("↻ Refresh")
        refresh_btn.setFixedSize(80, 28)
        refresh_btn.setStyleSheet(
            f"background: {P['bg_hover']}; color: {P['cyan']}; "
            f"border: 1px solid {P['border']}; border-radius: 5px; font-size: 10px;"
        )
        refresh_btn.clicked.connect(self._refresh)
        footer_lay.addWidget(refresh_btn)

        close_btn = QPushButton("Close")
        close_btn.setFixedSize(70, 28)
        close_btn.setStyleSheet(
            f"background: {P['bg_hover']}; color: {P['text']}; "
            f"border: 1px solid {P['border']}; border-radius: 5px; font-size: 10px;"
        )
        close_btn.clicked.connect(self.accept)
        footer_lay.addWidget(close_btn)
        root.addWidget(footer)

    # ── Refresh ───────────────────────────────────────────────────────────────

    def _refresh(self):
        # Remove old cards (keep the trailing stretch)
        while self._cards_lay.count() > 1:
            item = self._cards_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        try:
            from core.mcp.registry import MCPRegistry
            servers = MCPRegistry._servers
        except Exception:
            servers = {}

        if not servers:
            empty = QLabel(
                "No MCP servers configured.\n\n"
                "Click '+ Add Server' to connect to an MCP server.\n\n"
                "Example: npx -y @modelcontextprotocol/server-filesystem D:\\"
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f"color: {P['text_dim']}; font-size: 12px; padding: 40px;"
            )
            self._cards_lay.insertWidget(0, empty)
            self._status_lbl.setText("No servers registered")
            return

        connected = 0
        for i, (name, srv) in enumerate(servers.items()):
            card = _ServerCard(name, srv)
            card.connect_requested.connect(self._on_connect)
            card.disconnect_requested.connect(self._on_disconnect)
            self._cards_lay.insertWidget(i, card)
            if getattr(srv, "connected", False):
                connected += 1

        total = len(servers)
        self._status_lbl.setText(
            f"{total} server{'s' if total != 1 else ''}  ·  {connected} connected"
        )

    # ── Actions ───────────────────────────────────────────────────────────────

    def _on_add(self):
        dlg = _AddServerDialog(self)
        dlg.server_added.connect(self._add_server)
        dlg.exec()

    def _add_server(self, name: str, kind: str, value: str):
        try:
            from core.mcp.registry import MCPRegistry
            if kind == "stdio":
                MCPRegistry.add_stdio(name, value.split())
            else:
                MCPRegistry.add_http(name, value)
            QTimer.singleShot(300, self._refresh)
        except Exception as e:
            pass

    def _on_connect(self, name: str):
        try:
            from core.mcp.registry import MCPRegistry
            import threading
            threading.Thread(
                target=MCPRegistry.connect, args=(name,),
                daemon=True
            ).start()
            QTimer.singleShot(2000, self._refresh)
        except Exception:
            pass

    def _on_disconnect(self, name: str):
        try:
            from core.mcp.registry import MCPRegistry
            MCPRegistry.disconnect(name)
            self._refresh()
        except Exception:
            pass
