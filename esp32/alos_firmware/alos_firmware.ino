// ============================================================================
// ALOS Firmware — Main Sketch  (Week 9-10 + LVGL Advanced GUI)
// ESP32 WROOM 32 + ILI9341 3.2" TFT + Touch + 4-ch Relay
//
// Libraries required (Arduino Library Manager):
//   • TFT_eSPI           — Display (copy User_Setup.h!)
//   • lvgl               — Advanced UI (configure lv_conf.h)
//   • ArduinoJson        — JSON parsing (v6)
//   • WebSockets         — WebSocket client (Markus Sattler)
//   • XPT2046_Touchscreen — Touch driver
//   • WiFi               — built-in
//
// Board: "ESP32 Dev Module"  Flash: 4MB  Partition: Default
//
// LVGL lv_conf.h key settings:
//   #define LV_COLOR_DEPTH      16
//   #define LV_HOR_RES_MAX      320
//   #define LV_VER_RES_MAX      240
//   #define LV_FONT_MONTSERRAT_10 1
//   #define LV_FONT_MONTSERRAT_12 1
//   #define LV_FONT_MONTSERRAT_14 1
//   #define LV_FONT_MONTSERRAT_16 1
//   #define LV_FONT_MONTSERRAT_20 1
//   #define LV_FONT_MONTSERRAT_24 1
// ============================================================================

#include <WiFi.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <TFT_eSPI.h>
#include <XPT2046_Touchscreen.h>
#include <math.h>

#include "config.h"
#include "display_manager.h"
#include "animated_eyes.h"
#include "lvgl_ui.h"

// ── Touch ─────────────────────────────────────────────────────────────────────
#define TOUCH_CS  33
#define TOUCH_IRQ 36
XPT2046_Touchscreen _touch(TOUCH_CS, TOUCH_IRQ);

// ── Globals ───────────────────────────────────────────────────────────────────
TFT_eSPI         tft;
WebSocketsClient ws;

bool     _wifiOK       = false;
bool     _wsConnected  = false;
unsigned long _lastReconnect = 0;
unsigned long _lastStatus    = 0;


// ============================================================================
// WiFi
// ============================================================================

void connectWiFi() {
    Serial.printf("[WiFi] Connecting to %s ", WIFI_SSID);
    showStatus("Connecting to WiFi...", ALOS_GRAY);

    WiFi.begin(WIFI_SSID, WIFI_PASS);
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < WIFI_TIMEOUT_MS) {
        delay(500);
        Serial.print(".");
    }

    if (WiFi.status() == WL_CONNECTED) {
        _wifiOK = true;
        Serial.printf("\n[WiFi] Connected. IP: %s\n", WiFi.localIP().toString().c_str());
        showStatusIP(WiFi.localIP().toString().c_str());
    } else {
        _wifiOK = false;
        Serial.println("\n[WiFi] FAILED — running offline");
        showStatus("WiFi failed — offline mode", ALOS_ORANGE);
    }
}


// ============================================================================
// WebSocket
// ============================================================================

void wsEventHandler(WStype_t type, uint8_t* payload, size_t length) {
    switch (type) {

        case WStype_CONNECTED:
            _wsConnected = true;
            Serial.println("[WS] Connected to ALOS server");
            showStatusConnected();
            setEyeState(EYE_IDLE);
            sendStatus(true);    // {"type":"status","online":true,"fw":"..."}
            break;

        case WStype_DISCONNECTED:
            _wsConnected = false;
            Serial.println("[WS] Disconnected");
            showStatusDisconnected();
            break;

        case WStype_TEXT:
            onMessage((char*)payload, length);
            break;

        case WStype_ERROR:
            Serial.printf("[WS] Error: %s\n", payload);
            break;

        default:
            break;
    }
}

void connectWebSocket() {
    if (!_wifiOK) return;
    ws.begin(ALOS_SERVER_IP, ALOS_SERVER_PORT, "/");
    ws.onEvent(wsEventHandler);
    ws.setReconnectInterval(RECONNECT_INTERVAL_MS);
    Serial.printf("[WS] Connecting to ws://%s:%d\n", ALOS_SERVER_IP, ALOS_SERVER_PORT);
}


// ============================================================================
// Incoming message handler
// ============================================================================

void onMessage(const char* raw, size_t len) {
    StaticJsonDocument<256> doc;
    DeserializationError err = deserializeJson(doc, raw, len);
    if (err) {
        Serial.printf("[MSG] Parse error: %s\n", err.c_str());
        return;
    }

    const char* type = doc["type"] | "";
    Serial.printf("[MSG] type=%s\n", type);

    // ── display ───────────────────────────────────────────────────────────────
    if (strcmp(type, "display") == 0) {
        const char* text  = doc["text"]  | "";
        const char* color = doc["color"] | "white";
        uint16_t tftColor = ALOS_WHITE;
        if (strcmp(color, "cyan")   == 0) tftColor = ALOS_CYAN;
        if (strcmp(color, "orange") == 0) tftColor = ALOS_ORANGE;
        if (strcmp(color, "green")  == 0) tftColor = ALOS_GREEN;
        showStateLabel(text, tftColor);
    }

    // ── relay ─────────────────────────────────────────────────────────────────
    else if (strcmp(type, "relay") == 0) {
        int  id    = doc["id"]    | 0;
        bool state = doc["state"] | false;
        setRelay(id, state);
    }

    // ── led ───────────────────────────────────────────────────────────────────
    else if (strcmp(type, "led") == 0) {
        // Translate to display colour effect (no RGB LED in base BOM)
        int r = doc["r"] | 0;
        int g = doc["g"] | 0;
        int b = doc["b"] | 0;
        uint16_t c = tft.color565(r, g, b);
        showStatus("LED", c);
    }

    // ── ping ──────────────────────────────────────────────────────────────────
    else if (strcmp(type, "ping") == 0) {
        sendPong();
    }
}


// ============================================================================
// Outgoing messages
// ============================================================================

void sendJson(JsonDocument& doc) {
    if (!_wsConnected) return;
    String out;
    serializeJson(doc, out);
    ws.sendTXT(out);
}

void sendStatus(bool online = true) {
    StaticJsonDocument<128> doc;
    doc["type"]   = "status";
    doc["online"] = online;
    doc["fw"]     = ALOS_FW_VERSION;   // extra field — ignored by validator
    sendJson(doc);
}

void sendPong() {
    StaticJsonDocument<64> doc;
    doc["type"] = "pong";
    sendJson(doc);
}

void sendButton(int buttonId, bool pressed) {
    StaticJsonDocument<128> doc;
    doc["type"]   = "button";
    doc["id"]     = buttonId;
    doc["pressed"] = pressed;
    sendJson(doc);
}


// ============================================================================
// Relays
// ============================================================================

const int _relayPins[4] = {PIN_RELAY_1, PIN_RELAY_2, PIN_RELAY_3, PIN_RELAY_4};

void initRelays() {
    for (int i = 0; i < 4; i++) {
        pinMode(_relayPins[i], OUTPUT);
        digitalWrite(_relayPins[i], RELAY_OFF);   // All OFF at boot
    }
}

void setRelay(int id, bool on) {
    if (id < 1 || id > 4) return;
    digitalWrite(_relayPins[id - 1], on ? RELAY_ON : RELAY_OFF);
    Serial.printf("[RELAY] %d → %s\n", id, on ? "ON" : "OFF");

    // Visual feedback on status bar
    char buf[32];
    snprintf(buf, sizeof(buf), "Relay %d %s", id, on ? "ON" : "OFF");
    showStatus(buf, on ? ALOS_CYAN : ALOS_GRAY);
}


// ============================================================================
// Button
// ============================================================================

bool     _lastBtn    = HIGH;
unsigned long _btnDebounce = 0;

void initButton() {
    pinMode(PIN_BTN, INPUT_PULLUP);
}

void checkButton() {
    bool btn = digitalRead(PIN_BTN);
    if (btn != _lastBtn && millis() - _btnDebounce > 50) {
        _btnDebounce = millis();
        _lastBtn     = btn;
        if (btn == LOW) {   // Pressed
            Serial.println("[BTN] BOOT button pressed");
            sendButton(1, true);
        }
    }
}


// ============================================================================
// Setup / Loop
// ============================================================================

void setup() {
    Serial.begin(SERIAL_BAUD);
    Serial.printf("\n\n%s v%s\n", ALOS_FW_NAME, ALOS_FW_VERSION);

    initRelays();
    initButton();
    initDisplay();

    // Boot splash (TFT_eSPI, no LVGL yet)
    showBootSplash();
    delay(500);

    // Init touch
    _touch.begin();
    _touch.setRotation(1);

    // Init LVGL advanced UI
    initLVGL();

    // Init eyes (for SCR_EYES mode)
    tft.fillScreen(ALOS_BG);
    initEyes();

    connectWiFi();
    connectWebSocket();
}

void loop() {
    // ── WebSocket tick ─────────────────────────────────────────────────────
    if (_wifiOK) {
        ws.loop();
        lvglSetWsStatus(_wsConnected);
    }

    // ── Touch input ────────────────────────────────────────────────────────
    static unsigned long lastTouch = 0;
    if (_touch.tirqTouched() && _touch.touched()) {
        if (millis() - lastTouch > 300) {   // Debounce 300ms
            lastTouch = millis();
            TS_Point p = _touch.getPoint();
            // Map raw touch to screen coords (landscape 320x240)
            int16_t tx = map(p.x, 200, 3900, 0, SCR_W);
            int16_t ty = map(p.y, 200, 3900, 0, SCR_H);

            if (_currentScreen == SCR_EYES) {
                lvglOnTap();   // Switch to menu
            } else {
                // Feed to LVGL
                static lv_indev_drv_t indevDrv;
                static bool indevInit = false;
                if (!indevInit) {
                    indevInit = true;
                    lv_indev_drv_init(&indevDrv);
                    indevDrv.type = LV_INDEV_TYPE_POINTER;
                    indevDrv.read_cb = [](lv_indev_drv_t*, lv_indev_data_t* data){
                        data->point.x = map(_touch.getPoint().x, 200, 3900, 0, SCR_W);
                        data->point.y = map(_touch.getPoint().y, 200, 3900, 0, SCR_H);
                        data->state = _touch.touched() ? LV_INDEV_STATE_PR : LV_INDEV_STATE_REL;
                    };
                    lv_indev_drv_register(&indevDrv);
                }
            }
        }
    }

    // ── LVGL task handler ──────────────────────────────────────────────────
    if (_currentScreen != SCR_EYES) {
        lvglHandleTick();
    } else {
        // Animated eyes mode
        updateEyes();
    }

    // ── Button ─────────────────────────────────────────────────────────────
    checkButton();

    // ── Periodic status ────────────────────────────────────────────────────
    if (_wsConnected && millis() - _lastStatus > STATUS_UPDATE_MS) {
        _lastStatus = millis();
        sendStatus(true);
    }

    delay(LVGL_TICK_MS);   // 5ms = LVGL tick interval
}
