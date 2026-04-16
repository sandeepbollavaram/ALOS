#pragma once
// ============================================================================
// ALOS Firmware — LVGL UI Manager
// Manages all LVGL screens and navigation.
//
// Screens:
//   0 = EYES     — Default animated eyes (idle state)
//   1 = MENU     — Main icon menu (touch to navigate)
//   2 = SETTINGS — WiFi, brightness, relay defaults
//   3 = HARDWARE — Relay control tiles + sensor readings
//   4 = PC CTRL  — Remote PC control (volume, apps, media)
//   5 = STATUS   — Connection status, firmware info
//
// Libraries required:
//   lvgl >= 8.x   (configure lv_conf.h for ILI9341 320x240)
//   TFT_eSPI      (display driver, already configured)
//   XPT2046_Touchscreen  (touch driver for ILI9341 with touch)
//
// Touch pins (standard ESP32 SPI2 / HSPI):
//   T_CLK  → GPIO 25
//   T_CS   → GPIO 33
//   T_DIN  → GPIO 32
//   T_DO   → GPIO 39 (input only)
//   T_IRQ  → GPIO 36 (input only)
// ============================================================================

#include <lvgl.h>
#include <TFT_eSPI.h>
#include "config.h"
#include "display_manager.h"

// ── LVGL config ───────────────────────────────────────────────────────────────
#define LVGL_TICK_MS   5
#define SCR_ROTATE     1     // Landscape

// ── Screen IDs ────────────────────────────────────────────────────────────────
enum ScreenID {
    SCR_EYES     = 0,
    SCR_MENU     = 1,
    SCR_SETTINGS = 2,
    SCR_HARDWARE = 3,
    SCR_PC_CTRL  = 4,
    SCR_STATUS   = 5,
    SCR_COUNT    = 6
};

// ── LVGL color helpers ────────────────────────────────────────────────────────
// Map ALOS palette to LVGL colors
#define LV_ALOS_BG     lv_color_hex(0x000C1A)
#define LV_ALOS_CARD   lv_color_hex(0x0B1E33)
#define LV_ALOS_CYAN   lv_color_hex(0x00E5FF)
#define LV_ALOS_TEXT   lv_color_hex(0xD8EEF8)
#define LV_ALOS_MUTED  lv_color_hex(0x4A7A9B)
#define LV_ALOS_GREEN  lv_color_hex(0x00FF95)
#define LV_ALOS_ORANGE lv_color_hex(0xFFB347)
#define LV_ALOS_RED    lv_color_hex(0xFF3366)

extern TFT_eSPI tft;

// ── Display / touch flush callbacks ──────────────────────────────────────────
static lv_disp_draw_buf_t _drawBuf;
static lv_color_t         _buf1[SCR_W * 20];
static lv_color_t         _buf2[SCR_W * 20];

static void _dispFlush(lv_disp_drv_t* drv, const lv_area_t* area, lv_color_t* color_p) {
    uint32_t w = area->x2 - area->x1 + 1;
    uint32_t h = area->y2 - area->y1 + 1;
    tft.startWrite();
    tft.setAddrWindow(area->x1, area->y1, w, h);
    tft.pushColors((uint16_t*)color_p, w * h, true);
    tft.endWrite();
    lv_disp_flush_ready(drv);
}

// ── State shared across screens ───────────────────────────────────────────────
static ScreenID _currentScreen = SCR_EYES;
static bool     _relayState[4] = {false, false, false, false};
static int      _brightness    = 200;
static bool     _wsConn        = false;
static float    _lastTemp      = 0.0f;
static float    _lastHum       = 0.0f;

// ── Forward declarations ──────────────────────────────────────────────────────
static void _buildMenuScreen();
static void _buildSettingsScreen();
static void _buildHardwareScreen();
static void _buildPCCtrlScreen();
static void _buildStatusScreen();
static lv_obj_t* _screenObjs[SCR_COUNT];

// ── Navigation ────────────────────────────────────────────────────────────────
static void navigateTo(ScreenID id) {
    if (id == _currentScreen) return;
    _currentScreen = id;
    if (id == SCR_EYES) {
        // Eyes screen is drawn via TFT_eSPI directly (not LVGL)
        lv_obj_clean(lv_scr_act());
    } else {
        lv_obj_t* scr = lv_obj_create(NULL);
        lv_obj_set_style_bg_color(scr, LV_ALOS_BG, 0);
        lv_obj_set_style_bg_opa(scr, LV_OPA_COVER, 0);
        switch (id) {
            case SCR_MENU     : _buildMenuScreen();     break;
            case SCR_SETTINGS : _buildSettingsScreen(); break;
            case SCR_HARDWARE : _buildHardwareScreen(); break;
            case SCR_PC_CTRL  : _buildPCCtrlScreen();   break;
            case SCR_STATUS   : _buildStatusScreen();   break;
            default: break;
        }
    }
}

// ── Shared UI builders ────────────────────────────────────────────────────────

static lv_obj_t* _makeHeader(lv_obj_t* parent, const char* title) {
    lv_obj_t* bar = lv_obj_create(parent);
    lv_obj_set_size(bar, SCR_W, 32);
    lv_obj_align(bar, LV_ALIGN_TOP_MID, 0, 0);
    lv_obj_set_style_bg_color(bar, lv_color_hex(0x05111F), 0);
    lv_obj_set_style_bg_opa(bar, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(bar, 0, 0);
    lv_obj_set_style_pad_all(bar, 0, 0);

    lv_obj_t* lbl = lv_label_create(bar);
    lv_label_set_text(lbl, title);
    lv_obj_set_style_text_color(lbl, LV_ALOS_CYAN, 0);
    lv_obj_set_style_text_font(lbl, &lv_font_montserrat_14, 0);
    lv_obj_align(lbl, LV_ALIGN_LEFT_MID, 12, 0);

    // Back button
    lv_obj_t* back = lv_btn_create(bar);
    lv_obj_set_size(back, 40, 28);
    lv_obj_align(back, LV_ALIGN_RIGHT_MID, -4, 0);
    lv_obj_set_style_bg_color(back, lv_color_hex(0x102540), 0);
    lv_obj_set_style_radius(back, 5, 0);
    lv_obj_t* back_lbl = lv_label_create(back);
    lv_label_set_text(back_lbl, LV_SYMBOL_HOME);
    lv_obj_center(back_lbl);
    lv_obj_add_event_cb(back, [](lv_event_t* e){ navigateTo(SCR_MENU); }, LV_EVENT_CLICKED, NULL);

    return bar;
}

// ── MENU screen ───────────────────────────────────────────────────────────────

struct MenuItem { const char* label; const char* icon; ScreenID screen; lv_color_t color; };
static MenuItem _menuItems[] = {
    {"Hardware",  LV_SYMBOL_CHARGE,   SCR_HARDWARE, lv_color_hex(0x00E5FF)},
    {"PC Ctrl",   LV_SYMBOL_DESKTOP,  SCR_PC_CTRL,  lv_color_hex(0xFF8C00)},
    {"Settings",  LV_SYMBOL_SETTINGS, SCR_SETTINGS, lv_color_hex(0xA855F7)},
    {"Status",    LV_SYMBOL_WIFI,     SCR_STATUS,   lv_color_hex(0x22C55E)},
    {"Eyes",      LV_SYMBOL_IMAGE,    SCR_EYES,     lv_color_hex(0x4A90D9)},
};

static void _buildMenuScreen() {
    lv_obj_t* scr = lv_scr_act();
    lv_obj_set_style_bg_color(scr, LV_ALOS_BG, 0);

    // ALOS logo
    lv_obj_t* logo = lv_label_create(scr);
    lv_label_set_text(logo, "ALOS");
    lv_obj_set_style_text_color(logo, LV_ALOS_CYAN, 0);
    lv_obj_set_style_text_font(logo, &lv_font_montserrat_24, 0);
    lv_obj_align(logo, LV_ALIGN_TOP_MID, 0, 6);

    // Grid of menu tiles
    static lv_coord_t colDsc[] = {140, 140, LV_GRID_TEMPLATE_LAST};
    static lv_coord_t rowDsc[] = {70, 70, 70, LV_GRID_TEMPLATE_LAST};

    lv_obj_t* grid = lv_obj_create(scr);
    lv_obj_set_size(grid, SCR_W - 10, SCR_H - 42);
    lv_obj_align(grid, LV_ALIGN_BOTTOM_MID, 0, -4);
    lv_obj_set_style_bg_opa(grid, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(grid, 0, 0);
    lv_obj_set_style_pad_all(grid, 4, 0);
    lv_obj_set_layout(grid, LV_LAYOUT_GRID);
    lv_obj_set_grid_dsc_array(grid, colDsc, rowDsc);

    for (int i = 0; i < 5; i++) {
        int col = i % 2;
        int row = i / 2;
        MenuItem& m = _menuItems[i];

        lv_obj_t* tile = lv_btn_create(grid);
        lv_obj_set_grid_cell(tile, LV_GRID_ALIGN_STRETCH, col, 1, LV_GRID_ALIGN_STRETCH, row, 1);
        lv_obj_set_style_bg_color(tile, lv_color_hex(0x0B1E33), 0);
        lv_obj_set_style_bg_color(tile, lv_color_hex(0x163050), LV_STATE_PRESSED);
        lv_obj_set_style_radius(tile, 8, 0);
        lv_obj_set_style_border_color(tile, lv_color_hex(0x1A3A5C), 0);
        lv_obj_set_style_border_width(tile, 1, 0);

        lv_obj_t* icon = lv_label_create(tile);
        lv_label_set_text(icon, m.icon);
        lv_obj_set_style_text_color(icon, m.color, 0);
        lv_obj_set_style_text_font(icon, &lv_font_montserrat_20, 0);
        lv_obj_align(icon, LV_ALIGN_TOP_MID, 0, 6);

        lv_obj_t* lbl = lv_label_create(tile);
        lv_label_set_text(lbl, m.label);
        lv_obj_set_style_text_color(lbl, LV_ALOS_TEXT, 0);
        lv_obj_set_style_text_font(lbl, &lv_font_montserrat_12, 0);
        lv_obj_align(lbl, LV_ALIGN_BOTTOM_MID, 0, -6);

        ScreenID target = m.screen;
        lv_obj_add_event_cb(tile, [](lv_event_t* e){
            ScreenID* s = (ScreenID*)lv_event_get_user_data(e);
            navigateTo(*s);
        }, LV_EVENT_CLICKED, (void*)&_menuItems[i].screen);
    }
}

// ── HARDWARE screen ───────────────────────────────────────────────────────────

static lv_obj_t* _relayLabels[4];
static lv_obj_t* _relayBtns[4];

static void _buildHardwareScreen() {
    lv_obj_t* scr = lv_scr_act();
    _makeHeader(scr, "Hardware Control");

    const char* relayNames[] = {"Light", "Fan", "AC", "Heater"};

    for (int i = 0; i < 4; i++) {
        int col = i % 2, row = i / 2;
        int x = 8 + col * 154, y = 38 + row * 84;

        lv_obj_t* card = lv_obj_create(scr);
        lv_obj_set_pos(card, x, y);
        lv_obj_set_size(card, 148, 76);
        lv_obj_set_style_bg_color(card, lv_color_hex(0x0B1E33), 0);
        lv_obj_set_style_radius(card, 8, 0);
        lv_obj_set_style_border_color(card, lv_color_hex(0x1A3A5C), 0);
        lv_obj_set_style_border_width(card, 1, 0);
        lv_obj_set_style_pad_all(card, 8, 0);

        lv_obj_t* name_lbl = lv_label_create(card);
        lv_label_set_text(name_lbl, relayNames[i]);
        lv_obj_set_style_text_color(name_lbl, LV_ALOS_TEXT, 0);
        lv_obj_set_style_text_font(name_lbl, &lv_font_montserrat_14, 0);
        lv_obj_align(name_lbl, LV_ALIGN_TOP_LEFT, 0, 0);

        // Status label
        _relayLabels[i] = lv_label_create(card);
        lv_label_set_text(_relayLabels[i], "OFF");
        lv_obj_set_style_text_color(_relayLabels[i], LV_ALOS_MUTED, 0);
        lv_obj_set_style_text_font(_relayLabels[i], &lv_font_montserrat_12, 0);
        lv_obj_align(_relayLabels[i], LV_ALIGN_BOTTOM_LEFT, 0, 0);

        // Toggle switch
        _relayBtns[i] = lv_switch_create(card);
        lv_obj_set_size(_relayBtns[i], 48, 26);
        lv_obj_align(_relayBtns[i], LV_ALIGN_BOTTOM_RIGHT, 0, 0);
        lv_obj_set_style_bg_color(_relayBtns[i], lv_color_hex(0x1A3A5C), LV_PART_MAIN | LV_STATE_DEFAULT);
        lv_obj_set_style_bg_color(_relayBtns[i], LV_ALOS_CYAN, LV_PART_INDICATOR | LV_STATE_CHECKED);

        if (_relayState[i]) lv_obj_add_state(_relayBtns[i], LV_STATE_CHECKED);

        // Capture index for callback
        static int indices[4] = {0,1,2,3};
        lv_obj_add_event_cb(_relayBtns[i], [](lv_event_t* e){
            int idx = *(int*)lv_event_get_user_data(e);
            bool newState = lv_obj_has_state((lv_obj_t*)lv_event_get_target(e), LV_STATE_CHECKED);
            _relayState[idx] = newState;
            // Update label
            lv_label_set_text(_relayLabels[idx], newState ? "ON" : "OFF");
            lv_obj_set_style_text_color(_relayLabels[idx],
                newState ? LV_ALOS_CYAN : LV_ALOS_MUTED, 0);
            // Send via WebSocket (extern from main sketch)
            extern void setRelay(int id, bool on);
            setRelay(idx + 1, newState);
        }, LV_EVENT_VALUE_CHANGED, (void*)&indices[i]);
    }

    // Sensor row at bottom
    lv_obj_t* sensRow = lv_obj_create(scr);
    lv_obj_set_pos(sensRow, 4, 210);
    lv_obj_set_size(sensRow, SCR_W - 8, 26);
    lv_obj_set_style_bg_opa(sensRow, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(sensRow, 0, 0);

    lv_obj_t* temp_lbl = lv_label_create(sensRow);
    char tbuf[32];
    snprintf(tbuf, sizeof(tbuf), LV_SYMBOL_CHARGE " %.1f°C", _lastTemp);
    lv_label_set_text(temp_lbl, tbuf);
    lv_obj_set_style_text_color(temp_lbl, LV_ALOS_MUTED, 0);
    lv_obj_align(temp_lbl, LV_ALIGN_LEFT_MID, 4, 0);

    lv_obj_t* hum_lbl = lv_label_create(sensRow);
    char hbuf[32];
    snprintf(hbuf, sizeof(hbuf), LV_SYMBOL_REFRESH " %.0f%%", _lastHum);
    lv_label_set_text(hum_lbl, hbuf);
    lv_obj_set_style_text_color(hum_lbl, LV_ALOS_MUTED, 0);
    lv_obj_align(hum_lbl, LV_ALIGN_RIGHT_MID, -4, 0);
}

// ── PC CONTROL screen ─────────────────────────────────────────────────────────

typedef struct { const char* label; const char* icon; const char* cmd; } PCBtn;

static PCBtn _pcBtns[] = {
    {"Vol -",    LV_SYMBOL_MINUS,   "vol_down"},
    {"Vol +",    LV_SYMBOL_PLUS,    "vol_up"},
    {"Prev",     LV_SYMBOL_PREV,    "media_prev"},
    {"Play",     LV_SYMBOL_PLAY,    "media_play"},
    {"Next",     LV_SYMBOL_NEXT,    "media_next"},
    {"Mute",     LV_SYMBOL_MUTE,    "mute"},
    {"Lock",     LV_SYMBOL_CLOSE,   "lock_screen"},
    {"Browser",  LV_SYMBOL_WIFI,    "open_browser"},
};

static void _sendPCCmd(const char* cmd) {
    // Send via WebSocket as a button message
    extern void sendButton(int id, bool pressed);
    // Encode command as button ID (16+) to distinguish from physical buttons
    // PC-side maps these to skills/PCControlSkill actions
    extern bool _wsConnected;
    if (!_wsConnected) return;
    // Build custom message
    extern WebSocketsClient ws;
    StaticJsonDocument<128> doc;
    doc["type"]    = "button";
    doc["id"]      = 100;   // PC command marker
    doc["cmd"]     = cmd;
    String out;
    serializeJson(doc, out);
    ws.sendTXT(out);
}

static void _buildPCCtrlScreen() {
    lv_obj_t* scr = lv_scr_act();
    _makeHeader(scr, "PC Control");

    // 4x2 grid of action buttons
    int btnW = 68, btnH = 50, startX = 8, startY = 40, gapX = 6, gapY = 6;
    for (int i = 0; i < 8; i++) {
        int col = i % 4, row = i / 4;
        int x = startX + col * (btnW + gapX);
        int y = startY + row * (btnH + gapY);

        lv_obj_t* btn = lv_btn_create(scr);
        lv_obj_set_pos(btn, x, y);
        lv_obj_set_size(btn, btnW, btnH);
        lv_obj_set_style_bg_color(btn, lv_color_hex(0x0B1E33), 0);
        lv_obj_set_style_bg_color(btn, lv_color_hex(0x1A3A5C), LV_STATE_PRESSED);
        lv_obj_set_style_radius(btn, 8, 0);
        lv_obj_set_style_border_color(btn, lv_color_hex(0x1A3A5C), 0);
        lv_obj_set_style_border_width(btn, 1, 0);

        lv_obj_t* icon = lv_label_create(btn);
        lv_label_set_text(icon, _pcBtns[i].icon);
        lv_obj_set_style_text_color(icon, LV_ALOS_CYAN, 0);
        lv_obj_set_style_text_font(icon, &lv_font_montserrat_16, 0);
        lv_obj_align(icon, LV_ALIGN_TOP_MID, 0, 4);

        lv_obj_t* lbl = lv_label_create(btn);
        lv_label_set_text(lbl, _pcBtns[i].label);
        lv_obj_set_style_text_color(lbl, LV_ALOS_MUTED, 0);
        lv_obj_set_style_text_font(lbl, &lv_font_montserrat_10, 0);
        lv_obj_align(lbl, LV_ALIGN_BOTTOM_MID, 0, -3);

        const char* cmd = _pcBtns[i].cmd;
        lv_obj_add_event_cb(btn, [](lv_event_t* e){
            _sendPCCmd((const char*)lv_event_get_user_data(e));
        }, LV_EVENT_CLICKED, (void*)cmd);
    }
}

// ── SETTINGS screen ───────────────────────────────────────────────────────────

static lv_obj_t* _brightSlider;

static void _buildSettingsScreen() {
    lv_obj_t* scr = lv_scr_act();
    _makeHeader(scr, "Settings");

    // Brightness
    lv_obj_t* bLabel = lv_label_create(scr);
    lv_label_set_text(bLabel, "Brightness");
    lv_obj_set_style_text_color(bLabel, LV_ALOS_TEXT, 0);
    lv_obj_set_style_text_font(bLabel, &lv_font_montserrat_12, 0);
    lv_obj_align(bLabel, LV_ALIGN_TOP_LEFT, 12, 40);

    _brightSlider = lv_slider_create(scr);
    lv_obj_set_size(_brightSlider, SCR_W - 24, 20);
    lv_obj_align(_brightSlider, LV_ALIGN_TOP_MID, 0, 60);
    lv_slider_set_range(_brightSlider, 30, 255);
    lv_slider_set_value(_brightSlider, _brightness, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(_brightSlider, lv_color_hex(0x1A3A5C), LV_PART_MAIN | LV_STATE_DEFAULT);
    lv_obj_set_style_bg_color(_brightSlider, LV_ALOS_CYAN, LV_PART_INDICATOR | LV_STATE_DEFAULT);
    lv_obj_set_style_bg_color(_brightSlider, lv_color_hex(0xFFFFFF), LV_PART_KNOB | LV_STATE_DEFAULT);
    lv_obj_add_event_cb(_brightSlider, [](lv_event_t* e){
        _brightness = lv_slider_get_value(_brightSlider);
        analogWrite(PIN_BL, _brightness);
    }, LV_EVENT_VALUE_CHANGED, NULL);

    // WiFi label
    lv_obj_t* wLabel = lv_label_create(scr);
    char wbuf[64];
    snprintf(wbuf, sizeof(wbuf), LV_SYMBOL_WIFI " WiFi: %s", WIFI_SSID);
    lv_label_set_text(wLabel, wbuf);
    lv_obj_set_style_text_color(wLabel, LV_ALOS_MUTED, 0);
    lv_obj_set_style_text_font(wLabel, &lv_font_montserrat_12, 0);
    lv_obj_align(wLabel, LV_ALIGN_TOP_LEFT, 12, 96);

    // Server label
    lv_obj_t* sLabel = lv_label_create(scr);
    char sbuf[64];
    snprintf(sbuf, sizeof(sbuf), LV_SYMBOL_DESKTOP " ALOS: %s:%d", ALOS_SERVER_IP, ALOS_SERVER_PORT);
    lv_label_set_text(sLabel, sbuf);
    lv_obj_set_style_text_color(sLabel, LV_ALOS_MUTED, 0);
    lv_obj_set_style_text_font(sLabel, &lv_font_montserrat_12, 0);
    lv_obj_align(sLabel, LV_ALIGN_TOP_LEFT, 12, 118);

    // Reboot button
    lv_obj_t* rbBtn = lv_btn_create(scr);
    lv_obj_set_size(rbBtn, 100, 36);
    lv_obj_align(rbBtn, LV_ALIGN_BOTTOM_RIGHT, -12, -12);
    lv_obj_set_style_bg_color(rbBtn, lv_color_hex(0x300010), 0);
    lv_obj_set_style_border_color(rbBtn, LV_ALOS_RED, 0);
    lv_obj_set_style_border_width(rbBtn, 1, 0);
    lv_obj_t* rbLbl = lv_label_create(rbBtn);
    lv_label_set_text(rbLbl, LV_SYMBOL_REFRESH " Reboot");
    lv_obj_set_style_text_color(rbLbl, lv_color_hex(0xFF3366), 0);
    lv_obj_center(rbLbl);
    lv_obj_add_event_cb(rbBtn, [](lv_event_t*){ ESP.restart(); }, LV_EVENT_CLICKED, NULL);
}

// ── STATUS screen ─────────────────────────────────────────────────────────────

static void _buildStatusScreen() {
    lv_obj_t* scr = lv_scr_act();
    _makeHeader(scr, "ALOS Status");

    struct InfoRow { const char* label; char value[64]; lv_color_t color; };
    InfoRow rows[] = {
        {"Firmware",  ALOS_FW_VERSION,             LV_ALOS_CYAN},
        {"WiFi",      WIFI_SSID,                   LV_ALOS_GREEN},
        {"Bridge",    _wsConn ? "Connected" : "Disconnected", _wsConn ? LV_ALOS_GREEN : LV_ALOS_RED},
        {"Free Heap", "",                           LV_ALOS_MUTED},
        {"Uptime",    "",                           LV_ALOS_MUTED},
    };
    snprintf(rows[3].value, 64, "%lu KB", ESP.getFreeHeap() / 1024);
    snprintf(rows[4].value, 64, "%lu s",  millis() / 1000);

    for (int i = 0; i < 5; i++) {
        lv_obj_t* row = lv_obj_create(scr);
        lv_obj_set_pos(row, 8, 40 + i * 34);
        lv_obj_set_size(row, SCR_W - 16, 30);
        lv_obj_set_style_bg_color(row, lv_color_hex(0x0B1E33), 0);
        lv_obj_set_style_radius(row, 5, 0);
        lv_obj_set_style_border_width(row, 0, 0);
        lv_obj_set_style_pad_all(row, 6, 0);

        lv_obj_t* lLbl = lv_label_create(row);
        lv_label_set_text(lLbl, rows[i].label);
        lv_obj_set_style_text_color(lLbl, LV_ALOS_MUTED, 0);
        lv_obj_set_style_text_font(lLbl, &lv_font_montserrat_12, 0);
        lv_obj_align(lLbl, LV_ALIGN_LEFT_MID, 0, 0);

        lv_obj_t* vLbl = lv_label_create(row);
        lv_label_set_text(vLbl, rows[i].value);
        lv_obj_set_style_text_color(vLbl, rows[i].color, 0);
        lv_obj_set_style_text_font(vLbl, &lv_font_montserrat_12, 0);
        lv_obj_align(vLbl, LV_ALIGN_RIGHT_MID, 0, 0);
    }
}

// ── LVGL init ─────────────────────────────────────────────────────────────────

void initLVGL() {
    lv_init();

    // Display driver
    lv_disp_draw_buf_init(&_drawBuf, _buf1, _buf2, SCR_W * 20);
    static lv_disp_drv_t dispDrv;
    lv_disp_drv_init(&dispDrv);
    dispDrv.hor_res     = SCR_W;
    dispDrv.ver_res     = SCR_H;
    dispDrv.flush_cb    = _dispFlush;
    dispDrv.draw_buf    = &_drawBuf;
    lv_disp_drv_register(&dispDrv);

    // LVGL tick (called in main loop)
    // Tick is driven by lv_tick_inc() in loop()

    // Show menu as default LVGL screen
    lv_obj_t* scr = lv_scr_act();
    lv_obj_set_style_bg_color(scr, LV_ALOS_BG, 0);
    _buildMenuScreen();
    lv_scr_load(scr);
}

// ── Update sensor data (called from main loop) ────────────────────────────────

void lvglUpdateSensor(float temp, float hum) {
    _lastTemp = temp;
    _lastHum  = hum;
}

void lvglSetWsStatus(bool connected) {
    _wsConn = connected;
}

void lvglHandleTick() {
    lv_tick_inc(LVGL_TICK_MS);
    lv_task_handler();
}

// ── Show menu when screen is tapped (from TFT_eSPI touch) ────────────────────
void lvglOnTap() {
    if (_currentScreen == SCR_EYES) {
        navigateTo(SCR_MENU);
    }
}
