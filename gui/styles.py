"""
ALOS GUI — Design System v2.0
Single source of truth for all colors, sizes, and the QSS stylesheet.
Inspired by Claude Code / professional AI IDE aesthetic.
"""

# ── Color Palette ─────────────────────────────────────────────────────────────

P = {
    # Backgrounds
    "bg_deep"    : "#000C1A",   # Deepest background (window)
    "bg_sidebar" : "#05111F",   # Left sidebar
    "bg_chat"    : "#000E1A",   # Chat panel
    "bg_input"   : "#061525",   # Input area
    "bg_card"    : "#0B1E33",   # Cards, bubbles
    "bg_hover"   : "#102540",   # Hover state
    "bg_active"  : "#163050",   # Active/selected state
    "bg_overlay" : "#000C1A",   # Dialogs, overlays

    # Borders
    "border"       : "#1A3A5C",  # Default border
    "border_bright": "#2A5F8F",  # Focused / active border
    "border_dim"   : "#0D2035",  # Subtle dividers

    # Brand
    "cyan"      : "#00E5FF",    # Primary cyan accent
    "cyan_dim"  : "#007A99",    # Dimmed cyan
    "cyan_glow" : "rgba(0, 229, 255, 0.15)",  # Glow for cards

    # Text
    "text"       : "#D8EEF8",   # Primary text
    "text_muted" : "#4A7A9B",   # Secondary / metadata
    "text_dim"   : "#1E4060",   # Very muted (placeholder)

    # Semantic
    "success" : "#00FF95",
    "warning" : "#FFB347",
    "error"   : "#FF3366",
    "info"    : "#4A90D9",
}

# ── Intent badge colors ───────────────────────────────────────────────────────
# Each intent: (pill_bg, pill_text)

INTENT_STYLE = {
    "chat"          : ("#1A3560", "#4A90D9"),
    "schedule"      : ("#003050", "#00AAFF"),
    "reminder"      : ("#2A0050", "#C084FC"),
    "health"        : ("#003020", "#22C55E"),
    "system_command": ("#1A2035", "#94A3B8"),
    "code"          : ("#2A1500", "#FF8C00"),
    "smart_home"    : ("#002025", "#00E5FF"),
    "planner"       : ("#2A1A00", "#F59E0B"),
    "unknown"       : ("#151F2E", "#4A7A9B"),
}

# ── Sizes ─────────────────────────────────────────────────────────────────────

SIDEBAR_W   = 220
CONTEXT_W   = 280
TOOLBAR_H   = 42
INPUT_H     = 120
BORDER_R    = 8      # Border radius (px) for cards

# ── Main QSS Stylesheet ───────────────────────────────────────────────────────

QSS = f"""
/* ── Window & Global ───────────────────────────────────────────────────── */
QMainWindow, QDialog {{
    background: {P['bg_deep']};
    color: {P['text']};
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}}

QWidget {{
    background: transparent;
    color: {P['text']};
}}

QSplitter::handle {{
    background: {P['border_dim']};
    width: 1px;
    height: 1px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {P['border']};
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {P['cyan_dim']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
}}
QScrollBar::handle:horizontal {{
    background: {P['border']};
    border-radius: 3px;
}}

/* ── Sidebar ────────────────────────────────────────────────────────────── */
#sidebar {{
    background: {P['bg_sidebar']};
    border-right: 1px solid {P['border_dim']};
}}

#sidebarLogo {{
    color: {P['cyan']};
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 4px;
    padding: 18px 0 4px 0;
    font-family: "Consolas", "Courier New", monospace;
}}

#sidebarVersion {{
    color: {P['text_muted']};
    font-size: 9px;
    letter-spacing: 1px;
    padding-bottom: 16px;
}}

QPushButton#navBtn {{
    background: transparent;
    color: {P['text_muted']};
    border: none;
    border-radius: 6px;
    text-align: left;
    padding: 9px 14px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#navBtn:hover {{
    background: {P['bg_hover']};
    color: {P['text']};
}}
QPushButton#navBtn[active="true"] {{
    background: {P['bg_active']};
    color: {P['cyan']};
    border-left: 2px solid {P['cyan']};
}}

#statusDot {{
    font-size: 9px;
    padding: 6px 12px;
    color: {P['text_muted']};
}}

/* ── Toolbar ────────────────────────────────────────────────────────────── */
#toolbar {{
    background: {P['bg_deep']};
    border-bottom: 1px solid {P['border_dim']};
    min-height: {TOOLBAR_H}px;
    max-height: {TOOLBAR_H}px;
}}

#toolbarBtn {{
    background: transparent;
    color: {P['text_muted']};
    border: 1px solid transparent;
    border-radius: 5px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 500;
}}
#toolbarBtn:hover {{
    background: {P['bg_hover']};
    color: {P['text']};
    border-color: {P['border']};
}}
#toolbarBtn[active="true"] {{
    color: {P['cyan']};
    border-color: {P['cyan_dim']};
}}

QComboBox#modelPicker {{
    background: {P['bg_card']};
    color: {P['text']};
    border: 1px solid {P['border']};
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 11px;
    min-width: 140px;
}}
QComboBox#modelPicker::drop-down {{
    border: none;
    width: 20px;
}}
QComboBox#modelPicker QAbstractItemView {{
    background: {P['bg_card']};
    color: {P['text']};
    border: 1px solid {P['border']};
    selection-background-color: {P['bg_active']};
}}

/* ── Chat Panel ─────────────────────────────────────────────────────────── */
#chatPanel {{
    background: {P['bg_chat']};
}}

#chatScroll {{
    background: {P['bg_chat']};
    border: none;
}}

/* User bubble */
#msgUser {{
    background: {P['bg_active']};
    border: 1px solid {P['border']};
    border-radius: {BORDER_R}px;
    border-bottom-right-radius: 2px;
    padding: 10px 14px;
    color: {P['text']};
    font-size: 13px;
    max-width: 520px;
}}

/* ALOS bubble */
#msgAlos {{
    background: {P['bg_card']};
    border: 1px solid {P['border']};
    border-left: 2px solid {P['cyan_dim']};
    border-radius: {BORDER_R}px;
    border-bottom-left-radius: 2px;
    padding: 10px 14px;
    color: {P['text']};
    font-size: 13px;
}}

/* Thinking bubble */
#msgThinking {{
    background: {P['bg_card']};
    border: 1px solid {P['border_dim']};
    border-radius: {BORDER_R}px;
    padding: 10px 14px;
}}

/* Meta line (timestamp, intent) */
#msgMeta {{
    color: {P['text_dim']};
    font-size: 10px;
    padding: 2px 4px;
}}

/* ── Input Bar ──────────────────────────────────────────────────────────── */
#inputArea {{
    background: {P['bg_input']};
    border-top: 1px solid {P['border_dim']};
}}

QTabWidget#inputTabs::pane {{
    background: {P['bg_input']};
    border: none;
}}
QTabWidget#inputTabs QTabBar::tab {{
    background: transparent;
    color: {P['text_muted']};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 5px 16px;
    font-size: 11px;
    font-weight: 500;
}}
QTabWidget#inputTabs QTabBar::tab:selected {{
    color: {P['cyan']};
    border-bottom: 2px solid {P['cyan']};
}}
QTabWidget#inputTabs QTabBar::tab:hover {{
    color: {P['text']};
}}

QTextEdit#chatInput, QTextEdit#codeInput {{
    background: {P['bg_card']};
    color: {P['text']};
    border: 1px solid {P['border']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: {P['bg_active']};
}}
QTextEdit#chatInput:focus, QTextEdit#codeInput:focus {{
    border-color: {P['cyan_dim']};
}}
QTextEdit#codeInput {{
    font-family: "Consolas", "JetBrains Mono", "Courier New", monospace;
    font-size: 12px;
}}

QPushButton#sendBtn {{
    background: {P['cyan']};
    color: #000C1A;
    border: none;
    border-radius: 6px;
    padding: 8px 20px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}
QPushButton#sendBtn:hover {{
    background: #33EEFF;
}}
QPushButton#sendBtn:pressed {{
    background: {P['cyan_dim']};
}}
QPushButton#sendBtn:disabled {{
    background: {P['border']};
    color: {P['text_muted']};
}}

/* Skill chip */
QPushButton#skillChip {{
    background: {P['bg_card']};
    color: {P['text_muted']};
    border: 1px solid {P['border']};
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 10px;
}}
QPushButton#skillChip:hover {{
    border-color: {P['cyan_dim']};
    color: {P['cyan']};
}}
QPushButton#skillChip[active="true"] {{
    border-color: {P['cyan']};
    color: {P['cyan']};
    background: rgba(0,229,255,0.08);
}}

/* ── Context Panel ──────────────────────────────────────────────────────── */
#contextPanel {{
    background: {P['bg_sidebar']};
    border-left: 1px solid {P['border_dim']};
}}

#contextTitle {{
    color: {P['text_muted']};
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    padding: 14px 12px 6px 12px;
}}

#contextCard {{
    background: {P['bg_card']};
    border: 1px solid {P['border_dim']};
    border-radius: 6px;
    margin: 0 8px 6px 8px;
    padding: 8px 10px;
}}

#taskItem {{
    color: {P['text']};
    font-size: 11px;
    padding: 3px 0;
}}
#taskItemHigh {{
    color: {P['warning']};
    font-size: 11px;
    font-weight: 600;
    padding: 3px 0;
}}

/* ── Command Palette ────────────────────────────────────────────────────── */
#cmdPalette {{
    background: {P['bg_card']};
    border: 1px solid {P['border_bright']};
    border-radius: 10px;
}}

QLineEdit#cmdSearch {{
    background: transparent;
    color: {P['text']};
    border: none;
    border-bottom: 1px solid {P['border']};
    padding: 12px 16px;
    font-size: 14px;
}}
QLineEdit#cmdSearch:focus {{
    border-bottom-color: {P['cyan']};
}}

QListWidget#cmdList {{
    background: transparent;
    border: none;
    padding: 4px;
    font-size: 12px;
}}
QListWidget#cmdList::item {{
    padding: 7px 12px;
    border-radius: 5px;
    color: {P['text']};
}}
QListWidget#cmdList::item:selected {{
    background: {P['bg_active']};
    color: {P['cyan']};
}}
QListWidget#cmdList::item:hover {{
    background: {P['bg_hover']};
}}

/* ── Toast ──────────────────────────────────────────────────────────────── */
#toast {{
    background: {P['bg_card']};
    border: 1px solid {P['border_bright']};
    border-left: 3px solid {P['cyan']};
    border-radius: 8px;
    padding: 10px 14px;
}}
#toastTitle {{
    color: {P['text']};
    font-weight: 600;
    font-size: 12px;
}}
#toastBody {{
    color: {P['text_muted']};
    font-size: 11px;
}}

/* ── MCP / Skills Panel ─────────────────────────────────────────────────── */
#mcpCard {{
    background: {P['bg_card']};
    border: 1px solid {P['border']};
    border-radius: 6px;
    margin: 4px 8px;
    padding: 10px 12px;
}}
#mcpCard:hover {{
    border-color: {P['border_bright']};
}}
#mcpStatus[status="connected"] {{
    color: {P['success']};
    font-size: 10px;
    font-weight: 600;
}}
#mcpStatus[status="disconnected"] {{
    color: {P['text_dim']};
    font-size: 10px;
}}

/* ── General buttons ────────────────────────────────────────────────────── */
QPushButton#iconBtn {{
    background: transparent;
    border: none;
    border-radius: 5px;
    padding: 4px;
    color: {P['text_muted']};
    font-size: 14px;
}}
QPushButton#iconBtn:hover {{
    background: {P['bg_hover']};
    color: {P['text']};
}}

QLabel#sectionHead {{
    color: {P['text_muted']};
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 2px;
}}
"""
