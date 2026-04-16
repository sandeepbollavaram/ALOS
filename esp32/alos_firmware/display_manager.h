#pragma once
// ============================================================================
// ALOS Firmware — Display Manager
// Handles boot splash, state labels, status bar, and backlight.
// ============================================================================

#include <TFT_eSPI.h>
#include "config.h"

// ── ALOS Color Palette (RGB565) ───────────────────────────────────────────────
//   Color       Hex      RGB565
#define ALOS_BG      0x00C6   // #001B33 dark navy
#define ALOS_CYAN    0x07FF   // #00E5FF cyan (TFT_CYAN)
#define ALOS_WHITE   0xFFFF   // #FFFFFF white
#define ALOS_BLACK   0x0000   // #000000 black
#define ALOS_GRAY    0x8430   // #808080 mid gray
#define ALOS_GREEN   0x07E0   // #00FF00 green (listening indicator)
#define ALOS_ORANGE  0xFD20   // #FF6800 orange (thinking indicator)

// Screen dimensions in landscape mode
#define SCR_W  320
#define SCR_H  240

// Status bar at bottom
#define STATUS_BAR_Y    220
#define STATUS_BAR_H     20

extern TFT_eSPI tft;


// ── Backlight ─────────────────────────────────────────────────────────────────

void initBacklight() {
    pinMode(PIN_BL, OUTPUT);
    analogWrite(PIN_BL, 200);   // ~78% brightness
}

void setBacklight(uint8_t brightness) {
    analogWrite(PIN_BL, brightness);
}


// ── Boot splash ───────────────────────────────────────────────────────────────

void showBootSplash() {
    tft.fillScreen(ALOS_BG);

    // Cyan border frame
    tft.drawRect(4, 4, SCR_W - 8, SCR_H - 8, ALOS_CYAN);
    tft.drawRect(6, 6, SCR_W - 12, SCR_H - 12, ALOS_BG);

    // "ALOS" title — large
    tft.setTextDatum(MC_DATUM);   // Middle-centre alignment
    tft.setTextColor(ALOS_CYAN, ALOS_BG);
    tft.setTextSize(1);
    tft.drawString("ALOS", SCR_W / 2, 70, 7);    // Font 7 = 48px

    // Subtitle
    tft.setTextColor(ALOS_WHITE, ALOS_BG);
    tft.drawString("Advanced Local Operating System", SCR_W / 2, 130, 2);
    tft.drawString("Sandy Bollavram  v" ALOS_FW_VERSION, SCR_W / 2, 150, 2);

    // Animated loading bar
    int barX = 60, barY = 178, barW = 200, barH = 6;
    tft.drawRect(barX - 1, barY - 1, barW + 2, barH + 2, ALOS_GRAY);
    for (int i = 0; i <= barW; i += 5) {
        tft.fillRect(barX, barY, i, barH, ALOS_CYAN);
        delay(12);
    }

    tft.setTextColor(ALOS_CYAN, ALOS_BG);
    tft.drawString("Online", SCR_W / 2, 200, 2);
    delay(800);
}


// ── Status bar ────────────────────────────────────────────────────────────────

void clearStatusBar() {
    tft.fillRect(0, STATUS_BAR_Y, SCR_W, STATUS_BAR_H, ALOS_BG);
}

void showStatus(const char* text, uint16_t color = ALOS_GRAY) {
    clearStatusBar();
    tft.setTextDatum(MC_DATUM);
    tft.setTextColor(color, ALOS_BG);
    tft.drawString(text, SCR_W / 2, STATUS_BAR_Y + STATUS_BAR_H / 2, 1);
}

void showStatusConnected() {
    showStatus("Connected to ALOS", ALOS_CYAN);
}

void showStatusDisconnected() {
    showStatus("Connecting...", ALOS_GRAY);
}

void showStatusIP(const char* ip) {
    char buf[40];
    snprintf(buf, sizeof(buf), "IP: %s", ip);
    showStatus(buf, ALOS_GRAY);
}


// ── State label (shown above the eyes) ───────────────────────────────────────

static char _lastStateLabel[32] = "";

void showStateLabel(const char* label, uint16_t color = ALOS_CYAN) {
    if (strcmp(label, _lastStateLabel) == 0) return;   // No-op if unchanged
    strncpy(_lastStateLabel, label, sizeof(_lastStateLabel) - 1);

    tft.fillRect(0, 0, SCR_W, 20, ALOS_BG);
    tft.setTextDatum(MC_DATUM);
    tft.setTextColor(color, ALOS_BG);
    tft.drawString(label, SCR_W / 2, 10, 1);
}

void clearStateLabel() {
    tft.fillRect(0, 0, SCR_W, 20, ALOS_BG);
    _lastStateLabel[0] = '\0';
}


// ── Display init ──────────────────────────────────────────────────────────────

void initDisplay() {
    initBacklight();
    tft.init();
    tft.setRotation(1);        // Landscape: 320×240
    tft.fillScreen(ALOS_BG);
    tft.setTextDatum(MC_DATUM);
}
