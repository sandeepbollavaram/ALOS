"""
ALOS — System Tray Icon  (Week 6)
Sits in the Windows/Linux system tray.
Left-click  → show / hide main window
Right-click → context menu (Open, Brief, ----, Exit)
"""

from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui     import QIcon, QPixmap, QPainter, QColor, QFont
from PyQt6.QtCore    import Qt, pyqtSignal, QObject


class ALOSTrayIcon(QObject):
    """Wraps QSystemTrayIcon with an ALOS-branded icon and useful menu."""

    show_window = pyqtSignal()
    brief       = pyqtSignal()
    exit_app    = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tray = QSystemTrayIcon(self._make_icon(), parent)
        self._tray.setToolTip("ALOS — Personal AI System")

        # ── Context menu ──────────────────────────────────────────────────────
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background: #1a1f2e;
                color: #e0e6f0;
                border: 1px solid #2a3a5a;
                font-size: 11pt;
            }
            QMenu::item:selected {
                background: #00bcd4;
                color: #0d1117;
            }
        """)

        open_act  = menu.addAction("Open ALOS")
        brief_act = menu.addAction("Morning Briefing")
        menu.addSeparator()
        exit_act  = menu.addAction("Exit")

        open_act.triggered.connect(self.show_window)
        brief_act.triggered.connect(self.brief)
        exit_act.triggered.connect(self.exit_app)

        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)

    def show(self):
        self._tray.show()

    def hide(self):
        self._tray.hide()

    def notify(self, title: str, msg: str, duration_ms: int = 4000) -> None:
        """Show a system tray balloon notification."""
        self._tray.showMessage(
            title, msg,
            QSystemTrayIcon.MessageIcon.Information,
            duration_ms
        )

    # ── Internal ──────────────────────────────────────────────────────────────

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:   # left click
            self.show_window.emit()

    @staticmethod
    def _make_icon() -> QIcon:
        """
        Programmatically generate a 32×32 cyan 'A' icon.
        No external image file required.
        """
        size = 32
        px   = QPixmap(size, size)
        px.fill(Qt.GlobalColor.transparent)

        p = QPainter(px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background circle — navy
        p.setBrush(QColor("#1a1f2e"))
        p.setPen(QColor("#00bcd4"))
        p.drawEllipse(1, 1, size - 2, size - 2)

        # Letter "A" in cyan
        font = QFont("Arial", 16, QFont.Weight.Bold)
        p.setFont(font)
        p.setPen(QColor("#00bcd4"))
        p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, "A")
        p.end()

        return QIcon(px)
