#pragma once
// ============================================================================
// ALOS Firmware — Configuration
// Edit this file before flashing. WiFi and server settings live here.
// ============================================================================

// ── WiFi ─────────────────────────────────────────────────────────────────────
#define WIFI_SSID      "YourWiFiName"       // ← replace with your SSID
#define WIFI_PASS      "YourWiFiPassword"   // ← replace with your password
#define WIFI_TIMEOUT_MS 10000               // 10 seconds to connect

// ── ALOS PC server ───────────────────────────────────────────────────────────
#define ALOS_SERVER_IP   "192.168.1.100"    // ← replace with your PC's IP
#define ALOS_SERVER_PORT 8765               // WebSocket port (hardware bridge)

// ── Display pin definitions ───────────────────────────────────────────────────
// (These match User_Setup.h — change both if you rewire)
#define PIN_BL   15    // Backlight PWM

// ── Relay pins ───────────────────────────────────────────────────────────────
#define PIN_RELAY_1  25   // Relay 1 — Light
#define PIN_RELAY_2  26   // Relay 2 — Fan
#define PIN_RELAY_3  27   // Relay 3 — AC
#define PIN_RELAY_4  14   // Relay 4 — Heater
// Relay module is ACTIVE LOW: LOW = relay ON, HIGH = relay OFF
#define RELAY_ON  LOW
#define RELAY_OFF HIGH

// ── Button ───────────────────────────────────────────────────────────────────
#define PIN_BTN  0    // BOOT button on ESP32 dev board (pull-up, active LOW)

// ── Timing ───────────────────────────────────────────────────────────────────
#define RECONNECT_INTERVAL_MS  5000    // Try to reconnect every 5 s
#define STATUS_UPDATE_MS       30000   // Send sensor status every 30 s
#define BLINK_MIN_MS           2000    // Minimum time between blinks
#define BLINK_MAX_MS           5000    // Maximum time between blinks

// ── Serial ───────────────────────────────────────────────────────────────────
#define SERIAL_BAUD  115200

// ── ALOS version ─────────────────────────────────────────────────────────────
#define ALOS_FW_VERSION  "0.9.0"
#define ALOS_FW_NAME     "ALOS Firmware"
