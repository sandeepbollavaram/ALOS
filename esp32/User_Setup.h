// ============================================================================
// TFT_eSPI User Setup — ALOS Project
// Target: ESP32 WROOM 32 + ILI9341 3.2" TFT (SPI)
//
// HOW TO USE:
//   Copy this file to:
//   Documents/Arduino/libraries/TFT_eSPI/User_Setup.h
//   (overwrite the existing file)
// ============================================================================

// ── Driver selection ─────────────────────────────────────────────────────────
#define ILI9341_DRIVER

// ── Screen resolution ────────────────────────────────────────────────────────
#define TFT_WIDTH  240
#define TFT_HEIGHT 320

// ── Pin assignments (ESP32 WROOM 32 VSPI pins) ───────────────────────────────
//
//  ILI9341 Pin  →  ESP32 Pin
//  ──────────────────────────
//  VCC          →  3.3V
//  GND          →  GND
//  CS           →  GPIO 5    (Chip Select)
//  RESET        →  GPIO 4    (Reset)
//  DC / RS      →  GPIO 2    (Data/Command)
//  SDI / MOSI   →  GPIO 23   (VSPI MOSI)
//  SCK          →  GPIO 18   (VSPI SCLK)
//  LED / BL     →  GPIO 15   (Backlight — connect via 100Ω resistor or 3.3V)
//  SDO / MISO   →  GPIO 19   (not required for write-only, but wire for safety)
//
#define TFT_MOSI  23
#define TFT_SCLK  18
#define TFT_CS     5
#define TFT_DC     2
#define TFT_RST    4
#define TFT_BL    15   // Backlight — controlled via pinMode/digitalWrite or PWM

// ── SPI frequency ────────────────────────────────────────────────────────────
#define SPI_FREQUENCY       40000000   // 40 MHz (ILI9341 max ~40 MHz)
#define SPI_READ_FREQUENCY   5000000   // 5 MHz for reads (safe default)

// ── Display color order (ILI9341 is BGR) ─────────────────────────────────────
// Leave commented unless colors appear wrong (swap R and B channels)
// #define TFT_RGB_ORDER TFT_BGR

// ── Fonts ────────────────────────────────────────────────────────────────────
#define LOAD_GLCD    // Font 1. Original Adafruit 8 pixel font
#define LOAD_FONT2   // Font 2. Small 16 pixel high font
#define LOAD_FONT4   // Font 4. Medium 26 pixel high font
#define LOAD_FONT6   // Font 6. Large 48 pixel high font
#define LOAD_FONT7   // Font 7. 7 segment 48 pixel high font
#define LOAD_FONT8   // Font 8. Large 75 pixel high font
#define LOAD_GFXFF   // FreeFonts — AdafruitGFX compatible fonts

#define SMOOTH_FONT  // Enable smooth/antialiased fonts

// ── Performance ──────────────────────────────────────────────────────────────
#define SUPPORT_TRANSACTIONS   // Required for ESP32
