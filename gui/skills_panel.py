"""
ALOS GUI v2 — Skills Panel
Browse, enable/disable, and view details of all registered skills.
Opens as a modal dialog from the sidebar or Ctrl+P → /skills.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QWidget, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from gui.styles import P


class _SkillCard(QFrame):
    """One skill card: name, description, tool list, enable/disable toggle."""
    toggled = pyqtSignal(str, bool)   # (skill_id, enabled)

    def __init__(self, skill, parent=None):
        super().__init__(parent)
        self.skill = skill
        self.setObjectName("contextCard")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet(
            f"QFrame {{ background: {P['bg_card']}; border: 1px solid {P['border']}; "
            f"border-radius: 8px; padding: 0; margin: 4px 0; }}"
        )
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        # Header row
        hdr = QHBoxLayout()
        name_lbl = QLabel(self.skill.name.replace("_", " ").title())
        name_lbl.setStyleSheet(
            f"color: {P['cyan']}; font-size: 13px; font-weight: 700;"
        )

        ver_lbl = QLabel(f"v{self.skill.version}")
        ver_lbl.setStyleSheet(
            f"color: {P['text_dim']}; font-size: 10px; "
            f"border: 1px solid {P['border_dim']}; border-radius: 8px; "
            f"padding: 1px 6px;"
        )

        self._toggle_btn = QPushButton(
            "Enabled" if self.skill.enabled else "Disabled"
        )
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.setChecked(self.skill.enabled)
        self._toggle_btn.setFixedSize(80, 26)
        self._toggle_btn.setStyleSheet(self._btn_style(self.skill.enabled))
        self._toggle_btn.clicked.connect(self._on_toggle)

        hdr.addWidget(name_lbl)
        hdr.addWidget(ver_lbl)
        hdr.addStretch(1)
        hdr.addWidget(self._toggle_btn)
        lay.addLayout(hdr)

        # Description
        desc = QLabel(self.skill.description)
        desc.setStyleSheet(f"color: {P['text_muted']}; font-size: 11px;")
        desc.setWordWrap(True)
        lay.addWidget(desc)

        # Tools
        tools = list(self.skill._tools.values()) if hasattr(self.skill, "_tools") else []
        if tools:
            tools_lbl = QLabel(
                "Tools: " + "  ·  ".join(
                    f"<span style='color:{P[\"cyan_dim\"]}'>{t.name}</span>"
                    for t in tools
                )
            )
            tools_lbl.setStyleSheet(f"color: {P['text_muted']}; font-size: 10px;")
            tools_lbl.setTextFormat(Qt.TextFormat.RichText)
            tools_lbl.setWordWrap(True)
            lay.addWidget(tools_lbl)

    def _on_toggle(self, checked: bool):
        self.skill.enabled = checked
        self._toggle_btn.setText("Enabled" if checked else "Disabled")
        self._toggle_btn.setStyleSheet(self._btn_style(checked))
        self.toggled.emit(self.skill.name, checked)

    @staticmethod
    def _btn_style(enabled: bool) -> str:
        if enabled:
            return (
                f"background: {P['cyan']}; color: #000; border-radius: 5px; "
                f"font-size: 10px; font-weight: 700; border: none;"
            )
        return (
            f"background: {P['bg_hover']}; color: {P['text_muted']}; "
            f"border-radius: 5px; font-size: 10px; border: 1px solid {P['border']};"
        )


class SkillsPanel(QDialog):
    """
    Modal dialog listing all registered ALOS skills.
    Emits skill_toggled(skill_id, enabled) when user enables/disables a skill.
    """
    skill_toggled = pyqtSignal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ALOS — Skills")
        self.setMinimumSize(560, 480)
        self.setModal(True)
        self.setStyleSheet(
            f"QDialog {{ background: {P['bg_deep']}; color: {P['text']}; "
            f"font-family: 'Segoe UI', sans-serif; }}"
        )
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        hdr = QWidget()
        hdr.setStyleSheet(f"background: {P['bg_sidebar']};")
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(20, 14, 20, 14)

        title = QLabel("⚙  Skills")
        title.setStyleSheet(
            f"color: {P['text']}; font-size: 15px; font-weight: 700;"
        )
        subtitle = QLabel("Enable or disable ALOS tool modules")
        subtitle.setStyleSheet(f"color: {P['text_muted']}; font-size: 11px;")

        hdr_lay.addWidget(title)
        hdr_lay.addStretch(1)
        hdr_lay.addWidget(subtitle)
        root.addWidget(hdr)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {P['border_dim']}; border: none;")
        root.addWidget(div)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setStyleSheet(f"background: {P['bg_deep']};")
        self._cards_lay = QVBoxLayout(content)
        self._cards_lay.setContentsMargins(16, 12, 16, 16)
        self._cards_lay.setSpacing(0)

        self._load_skills()

        self._cards_lay.addStretch(1)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        # Footer
        footer = QWidget()
        footer.setStyleSheet(f"background: {P['bg_sidebar']};")
        footer_lay = QHBoxLayout(footer)
        footer_lay.setContentsMargins(16, 10, 16, 10)

        self._status_lbl = QLabel("")
        self._status_lbl.setStyleSheet(
            f"color: {P['text_muted']}; font-size: 10px;"
        )
        footer_lay.addWidget(self._status_lbl)
        footer_lay.addStretch(1)

        close_btn = QPushButton("Close")
        close_btn.setFixedSize(80, 30)
        close_btn.setStyleSheet(
            f"background: {P['bg_hover']}; color: {P['text']}; "
            f"border: 1px solid {P['border']}; border-radius: 5px; "
            f"font-size: 11px;"
        )
        close_btn.clicked.connect(self.accept)
        footer_lay.addWidget(close_btn)
        root.addWidget(footer)

    def _load_skills(self):
        try:
            from core.skills.registry import SkillRegistry
            skills = SkillRegistry.all()
        except Exception:
            skills = []

        if not skills:
            empty = QLabel(
                "No skills registered yet.\n\n"
                "Skills are loaded from core/skills/builtin.py at startup."
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f"color: {P['text_dim']}; font-size: 12px; padding: 40px;"
            )
            self._cards_lay.addWidget(empty)
            self._status_lbl.setText("0 skills loaded")
            return

        for skill in skills:
            card = _SkillCard(skill)
            card.toggled.connect(self.skill_toggled)
            self._cards_lay.addWidget(card)

        enabled = sum(1 for s in skills if s.enabled)
        self._status_lbl.setText(
            f"{len(skills)} skill{'s' if len(skills) != 1 else ''} loaded  ·  {enabled} enabled"
        )
