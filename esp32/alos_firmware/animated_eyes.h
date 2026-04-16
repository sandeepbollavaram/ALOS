#pragma once
// ============================================================================
// ALOS Firmware — Animated Eyes
// Two expressive eyes that blink, track, and react to ALOS states.
// ============================================================================

#include <TFT_eSPI.h>
#include "config.h"
#include "display_manager.h"

extern TFT_eSPI tft;

// ── Eye geometry ──────────────────────────────────────────────────────────────
//   Eyes sit in the middle vertical band (y 25–215) in landscape
//   Left eye  centre: (100, 118)
//   Right eye centre: (220, 118)

#define EYE_AREA_Y1   22    // Top of eye area
#define EYE_AREA_Y2  210    // Bottom of eye area

struct Eye {
    int16_t cx, cy;    // Centre x, y
    int16_t rw, rh;    // Outer white radii
    int16_t px, py;    // Pupil offset from centre
    int16_t curRH;     // Current ry (changes during blink)
};

static Eye leftEye  = {100, 118, 52, 62, 0, 0, 62};
static Eye rightEye = {220, 118, 52, 62, 0, 0, 62};

// ── ALOS states ───────────────────────────────────────────────────────────────
enum EyeState { EYE_IDLE, EYE_LISTENING, EYE_THINKING, EYE_SPEAKING };
static EyeState _eyeState = EYE_IDLE;

// ── Blink timing ─────────────────────────────────────────────────────────────
static unsigned long _nextBlink     = 0;
static unsigned long _blinkStart    = 0;
static bool          _isBlinking    = false;
#define BLINK_CLOSE_MS  80    // Time to fully close (ms)
#define BLINK_HOLD_MS   30    // Hold closed
#define BLINK_OPEN_MS   80    // Time to fully open

// ── Pupil wander ──────────────────────────────────────────────────────────────
static unsigned long _nextPupilMove = 0;
static int16_t       _targetPX = 0, _targetPY = 0;

// ── Thinking animation ────────────────────────────────────────────────────────
static unsigned long _thinkPhase    = 0;

// ── Helpers ───────────────────────────────────────────────────────────────────

static void _drawEye(const Eye& e) {
    // Clear eye area with background
    tft.fillEllipse(e.cx, e.cy, e.rw + 3, e.curRH + 3, ALOS_BG);

    if (e.curRH <= 2) return;   // Fully closed — nothing to draw

    // White sclera
    tft.fillEllipse(e.cx, e.cy, e.rw, e.curRH, ALOS_WHITE);

    // Scale pupil for blink (shrink vertically with eye)
    float ratio   = (float)e.curRH / (float)e.rh;
    int16_t irisH = (int16_t)(30 * ratio);
    int16_t irisW = 26;
    int16_t pupH  = (int16_t)(16 * ratio);
    int16_t pupW  = 14;
    int16_t py    = (int16_t)(e.py * ratio);

    // Iris (cyan ring)
    tft.fillEllipse(e.cx + e.px, e.cy + py, irisW, max(1, irisH), ALOS_CYAN);
    // Pupil (black)
    tft.fillEllipse(e.cx + e.px, e.cy + py, pupW,  max(1, pupH),  ALOS_BLACK);
    // Catchlight
    if (irisH > 4)
        tft.fillEllipse(e.cx + e.px + 8, e.cy + py - (int16_t)(8 * ratio), 4, 4, ALOS_WHITE);
}

static void _drawEyes() {
    _drawEye(leftEye);
    _drawEye(rightEye);
}

static void _scheduleNextBlink() {
    _nextBlink = millis() + (unsigned long)random(BLINK_MIN_MS, BLINK_MAX_MS);
}


// ── Public API ────────────────────────────────────────────────────────────────

void initEyes() {
    leftEye.curRH  = leftEye.rh;
    rightEye.curRH = rightEye.rh;
    _scheduleNextBlink();
    _drawEyes();
}

void setEyeState(EyeState state) {
    if (_eyeState == state) return;
    _eyeState   = state;
    _thinkPhase = millis();

    // Immediately update pupils for strong state cues
    switch (state) {
        case EYE_LISTENING:
            leftEye.px  = rightEye.px = 0;
            leftEye.py  = rightEye.py = -6;   // Look up slightly
            showStateLabel("Listening...", ALOS_GREEN);
            break;
        case EYE_THINKING:
            leftEye.px  = rightEye.px = -10;  // Look left
            leftEye.py  = rightEye.py = 4;
            showStateLabel("Thinking...", ALOS_ORANGE);
            break;
        case EYE_SPEAKING:
            leftEye.px  = rightEye.px = 0;
            leftEye.py  = rightEye.py = 0;    // Look forward
            showStateLabel("Speaking", ALOS_CYAN);
            break;
        default:
            leftEye.px  = rightEye.px = 0;
            leftEye.py  = rightEye.py = 0;
            clearStateLabel();
            break;
    }
}

void updateEyes() {
    unsigned long now = millis();

    // ── Blink ─────────────────────────────────────────────────────────────────
    if (!_isBlinking && now >= _nextBlink && _eyeState == EYE_IDLE) {
        _isBlinking = true;
        _blinkStart = now;
    }

    if (_isBlinking) {
        unsigned long elapsed = now - _blinkStart;
        int16_t newRH;

        if (elapsed < BLINK_CLOSE_MS) {
            // Closing phase
            float t = (float)elapsed / BLINK_CLOSE_MS;
            newRH = (int16_t)(leftEye.rh * (1.0f - t));
        } else if (elapsed < BLINK_CLOSE_MS + BLINK_HOLD_MS) {
            // Hold closed
            newRH = 1;
        } else if (elapsed < BLINK_CLOSE_MS + BLINK_HOLD_MS + BLINK_OPEN_MS) {
            // Opening phase
            float t = (float)(elapsed - BLINK_CLOSE_MS - BLINK_HOLD_MS) / BLINK_OPEN_MS;
            newRH = (int16_t)(leftEye.rh * t);
        } else {
            // Done
            newRH        = leftEye.rh;
            _isBlinking  = false;
            _scheduleNextBlink();
        }

        leftEye.curRH  = max((int16_t)1, newRH);
        rightEye.curRH = leftEye.curRH;
        _drawEyes();
        return;
    }

    // ── Thinking "glance" animation ───────────────────────────────────────────
    if (_eyeState == EYE_THINKING) {
        float phase = (float)((now - _thinkPhase) % 2000) / 2000.0f;
        int16_t dx = (int16_t)(sin(phase * 2 * PI) * 12.0f);
        leftEye.px  = rightEye.px = dx;
        _drawEyes();
        return;
    }

    // ── Idle pupil wander ──────────────────────────────────────────────────────
    if (_eyeState == EYE_IDLE && now >= _nextPupilMove) {
        _nextPupilMove = now + random(2500, 5000);
        _targetPX = random(-12, 13);
        _targetPY = random(-8, 9);
        leftEye.px  = rightEye.px = _targetPX;
        leftEye.py  = rightEye.py = _targetPY;
        _drawEyes();
    }
}
