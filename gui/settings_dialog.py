"""
ALOS — Settings Dialog  (Week 6)
Tabbed dialog for AI, Voice, and Display settings.

Usage:
    dlg = SettingsDialog(engine=engine, parent=window)
    dlg.exec()
"""

from PyQt6.QtWidgets import (
    QDialog, QTabWidget, QWidget, QFormLayout, QVBoxLayout,
    QHBoxLayout, QLabel, QComboBox, QSlider, QCheckBox,
    QPushButton, QDialogButtonBox, QLineEdit, QSpinBox,
)
from PyQt6.QtCore import Qt


class SettingsDialog(QDialog):
    """Tabbed settings dialog. Changes are applied immediately on OK."""

    def __init__(self, engine=None, memory=None, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.memory = memory

        self.setWindowTitle("ALOS Settings")
        self.setMinimumWidth(420)
        self.setModal(True)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.addTab(self._ai_tab(),      "AI")
        tabs.addTab(self._voice_tab(),   "Voice")
        tabs.addTab(self._display_tab(), "Display")
        tabs.addTab(self._about_tab(),   "About")
        root.addWidget(tabs)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._apply)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    # ── AI tab ────────────────────────────────────────────────────────────────

    def _ai_tab(self) -> QWidget:
        w    = QWidget()
        form = QFormLayout(w)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        form.setVerticalSpacing(12)

        # Model selector
        self._model_combo = QComboBox()
        self._model_combo.setObjectName("settings_combo")
        if self.engine:
            models = self.engine.list_models()
            self._model_combo.addItems(models if models else ["llama3.2:1b", "llama3"])
            idx = self._model_combo.findText(self.engine.model)
            if idx >= 0:
                self._model_combo.setCurrentIndex(idx)
        else:
            self._model_combo.addItems(["llama3.2:1b", "llama3"])
        form.addRow("Model:", self._model_combo)

        # Max history
        self._history_spin = QSpinBox()
        self._history_spin.setRange(5, 100)
        self._history_spin.setValue(
            self.engine.max_history if self.engine else 20
        )
        form.addRow("History (messages):", self._history_spin)

        # System prompt
        self._sys_prompt = QLineEdit()
        self._sys_prompt.setPlaceholderText("System prompt…")
        if self.engine:
            self._sys_prompt.setText(self.engine.system_prompt)
        form.addRow("System prompt:", self._sys_prompt)

        return w

    # ── Voice tab ─────────────────────────────────────────────────────────────

    def _voice_tab(self) -> QWidget:
        w    = QWidget()
        form = QFormLayout(w)
        form.setVerticalSpacing(12)

        self._voice_enabled = QCheckBox("Enable voice input / output")
        self._voice_enabled.setChecked(True)
        form.addRow(self._voice_enabled)

        self._record_dur = QSpinBox()
        self._record_dur.setRange(2, 30)
        self._record_dur.setValue(6)
        self._record_dur.setSuffix("  seconds")
        form.addRow("Record duration:", self._record_dur)

        self._min_words = QSpinBox()
        self._min_words.setRange(1, 10)
        self._min_words.setValue(1)
        form.addRow("Min words:", self._min_words)

        self._tts_rate = QSlider(Qt.Orientation.Horizontal)
        self._tts_rate.setRange(100, 300)
        self._tts_rate.setValue(175)
        self._tts_label = QLabel("175 wpm")
        self._tts_rate.valueChanged.connect(
            lambda v: self._tts_label.setText(f"{v} wpm")
        )
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(self._tts_rate)
        rl.addWidget(self._tts_label)
        form.addRow("TTS speed:", row)

        return w

    # ── Display tab ───────────────────────────────────────────────────────────

    def _display_tab(self) -> QWidget:
        w    = QWidget()
        form = QFormLayout(w)
        form.setVerticalSpacing(12)

        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["Dark Navy (default)", "Dark Gray", "AMOLED Black"])
        form.addRow("Theme:", self._theme_combo)

        self._font_size = QSpinBox()
        self._font_size.setRange(9, 20)
        self._font_size.setValue(11)
        self._font_size.setSuffix("  pt")
        form.addRow("Font size:", self._font_size)

        self._show_intent = QCheckBox("Show intent badge on ALOS messages")
        self._show_intent.setChecked(True)
        form.addRow(self._show_intent)

        return w

    # ── About tab ─────────────────────────────────────────────────────────────

    def _about_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        info = """
<b>ALOS</b> — Advanced Local Operating System<br>
Version: v2.0.0<br>
Developer: Sandy Bollavram<br><br>
Fully local. No API keys. No cloud.<br>
Powered by Ollama + faster-whisper + PyQt6.<br><br>
Features: AI Chat · Planner · Health · Smart Home<br>
MCP Servers · Skills System · ESP32 Hardware Bridge
        """.strip()

        lbl = QLabel(info)
        lbl.setWordWrap(True)
        lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lay.addWidget(lbl)
        return w

    # ── Apply ─────────────────────────────────────────────────────────────────

    def _apply(self) -> None:
        if self.engine:
            chosen_model = self._model_combo.currentText()
            if chosen_model:
                self.engine.set_model(chosen_model)
            sp = self._sys_prompt.text().strip()
            if sp:
                self.engine.system_prompt = sp
            self.engine.max_history = self._history_spin.value()
        self.accept()
