// config.h : every tunable in one place. Mirror detector changes in
// simulation/python/sentinel_detector.py (Params) so simulation and hardware agree.
#pragma once
#include <stdint.h>

// ---------------- feature flags ----------------
#ifndef ENABLE_WIFI
#define ENABLE_WIFI 1        // soft AP + dashboard. Set 0 for Wokwi or a pure offline build.
#endif
#ifndef ENABLE_MQTT
#define ENABLE_MQTT 0        // optional; requires STA credentials below and a broker
#endif

// ---------------- network ----------------
#if ENABLE_WIFI
static const char* AP_SSID = "SENTINEL-AP";
static const char* AP_PASS = "sentinel2026";      // change before any public demo (>= 8 chars)
#endif
#if ENABLE_WIFI
static const char* STA_SSID = "";                 // leave empty to stay AP-only
static const char* STA_PASS = "";
#endif
#if ENABLE_MQTT
static const char* MQTT_HOST = "192.168.1.10";
static const uint16_t MQTT_PORT = 1883;
static const char* MQTT_TOPIC = "sentinel/telemetry";
static const char* MQTT_EVENT_TOPIC = "sentinel/event";
#endif

// ---------------- pins (ESP32-WROOM-32 DevKit) ----------------
// Analog inputs MUST be ADC1 (GPIO32..39): the Wi-Fi driver owns ADC2.
static const uint8_t PIN_MQ = 34;    // MQ-135 AO through 15k/10k divider (gain 0.4)
static const uint8_t PIN_FSR = 35;   // FSR divider node: 3V3 -> FSR -> node -> 10k -> GND
static const uint8_t PIN_DS = 4;     // DS18B20 DQ, 4.7k pull-up to 3V3
static const uint8_t PIN_SDA = 21, PIN_SCL = 22;   // SSD1306 at 0x3C
static const uint8_t PIN_BUZ = 25;   // active buzzer (+)
static const uint8_t PIN_R = 26, PIN_G = 27, PIN_B = 13;  // RGB LED, common cathode
static const uint8_t PIN_ACK = 0;    // BOOT button: acknowledge / mute for 60 s

// ---------------- sampling ----------------
static const uint32_t SAMPLE_MS = 1000;   // 1 Hz fusion rate
static const uint8_t ADC_AVG = 16;        // samples averaged per reading
static const float GAS_SAT_MV = 2400.0f;  // near the 11 dB ceiling: divider wrong or sensor saturated
static const uint32_t MUTE_MS = 60000;

// ---------------- logging ----------------
static const char* LOG_PATH = "/events.csv";
static const char* LOG_OLD = "/events.1.csv";
static const size_t LOG_MAX_BYTES = 256 * 1024;   // rotate at 256 KB
