// sentinel.ino
// Smart Battery Leak and Anomaly Sentinel : ESP32 firmware
// RV University, School of CSE, Internet of Things (CS2404), 2025-2026
// Team: Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan, Vivek Gowda BN
// Guide: Dr. Sheela S
//
// Design rule: the alarm path (sensor -> detector -> GPIO buzzer/LED) never waits
// on the network. Wi-Fi, the dashboard and MQTT are observers only.
//
// Serial commands (115200 baud), used by eval/capture_serial.py:
//   m <label>  write a MARK row (event start) to the log, e.g. "m gas"
//   d          dump the event log to serial
//   c          clear the event log
//   p          print current parameters
//   r          re-baseline (same as a long press on BOOT)
//
// BOOT button (GPIO0): short press = acknowledge and mute 60 s, clears the latch.
//                      long press (>= 3 s) = re-baseline: re-enter the quiet window.

#include <Arduino.h>
#include <Wire.h>
#include <LittleFS.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "config.h"
#include "detector.h"
#if ENABLE_WIFI
#include <WiFi.h>
#include <AsyncTCP.h>
#include <ESPAsyncWebServer.h>
#include "dashboard.h"
#endif
#if ENABLE_MQTT
#include <PubSubClient.h>
#endif

using sentinel::Detector;
using sentinel::State;

// ---------------- globals ----------------
OneWire oneWire(PIN_DS);
DallasTemperature ds(&oneWire);
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
Detector det;
bool oledOk = false, fsOk = false;

float lastTemp = NAN;
uint8_t tempBad = 0;
uint32_t tBoot = 0, tLast = 0, muteUntil = 0;
bool alarmLatched = false;          // set on entering ALARM, cleared only by the operator
bool btnDown = false;
uint32_t btnSince = 0;
uint32_t usRead = 0, usDet = 0;
const char* fault = "";

#if ENABLE_WIFI
AsyncWebServer server(80);
AsyncEventSource events("/events");
#endif
#if ENABLE_MQTT
WiFiClient mqttNet;
PubSubClient mqtt(mqttNet);
uint32_t mqttRetryAt = 0;
#endif

static uint32_t uptimeS() { return (millis() - tBoot) / 1000; }

// ---------------- logging ----------------
static const char* LOG_HEADER = "uptime_s,event,state,S,z_gas,z_force,z_temp,gas_mV,force_mV,temp_C,note";

void logEnsure() {
  if (!fsOk) return;
  if (LittleFS.exists(LOG_PATH)) {
    File f = LittleFS.open(LOG_PATH, FILE_READ);
    size_t sz = f ? f.size() : 0;
    if (f) f.close();
    if (sz < LOG_MAX_BYTES) return;
    LittleFS.remove(LOG_OLD);
    LittleFS.rename(LOG_PATH, LOG_OLD);     // keep one rotated generation
  }
  File f = LittleFS.open(LOG_PATH, FILE_WRITE);
  if (f) { f.println(LOG_HEADER); f.close(); }
}

void logEvent(const char* what, const char* note = "") {
  if (!fsOk) return;
  logEnsure();
  File f = LittleFS.open(LOG_PATH, FILE_APPEND);
  if (!f) return;
  const auto& g = det.channel(0); const auto& F = det.channel(1); const auto& T = det.channel(2);
  f.printf("%lu,%s,%s,%.3f,%.3f,%.3f,%.3f,%.1f,%.1f,%.3f,%s\n", (unsigned long)uptimeS(), what,
           sentinel::STATE_NAME[det.state()], det.score(), g.z, F.z, T.z, g.x, F.x, T.x, note);
  f.close();
#if ENABLE_MQTT
  if (mqtt.connected()) {
    char js[160];
    snprintf(js, sizeof(js), "{\"t\":%lu,\"event\":\"%s\",\"st\":\"%s\",\"S\":%.2f,\"note\":\"%s\"}",
             (unsigned long)uptimeS(), what, sentinel::STATE_NAME[det.state()], det.score(), note);
    mqtt.publish(MQTT_EVENT_TOPIC, js);
  }
#endif
}

// ---------------- sensors ----------------
float readMv(uint8_t pin) {
  uint32_t s = 0;
  for (uint8_t k = 0; k < ADC_AVG; k++) s += analogReadMilliVolts(pin);   // eFuse-calibrated mV
  return s / (float)ADC_AVG;
}

// Non-blocking DS18B20: read the conversion started last second, then start the next.
// 11-bit resolution converts in <= 375 ms, well inside the 1 s sample period.
float readTemp() {
  float t = ds.getTempCByIndex(0);
  ds.requestTemperatures();
  bool ok = (t > -55.0f && t < 125.0f && t != 85.0f);   // -127 = disconnected, 85 = power-on default
  if (ok) { lastTemp = t; tempBad = 0; }
  else if (tempBad < 255) tempBad++;
  return isnan(lastTemp) ? 25.0f : lastTemp;              // hold last good value
}

// ---------------- outputs ----------------
void led(bool r, bool g, bool b) { digitalWrite(PIN_R, r); digitalWrite(PIN_G, g); digitalWrite(PIN_B, b); }

void driveOutputs() {
  bool muted = millis() < muteUntil;
  uint32_t ms = millis();
  switch (det.state()) {
    case sentinel::QUIET:  led(0, 0, 1); digitalWrite(PIN_BUZ, LOW); break;
    case sentinel::NORMAL:   // green; a short red blink every 2 s while an earlier ALARM is unacknowledged
      if (alarmLatched && ms % 2000 < 150) led(1, 0, 0); else led(0, 1, 0);
      digitalWrite(PIN_BUZ, LOW); break;
    case sentinel::WARN:   led(1, 1, 0); digitalWrite(PIN_BUZ, !muted && (ms % 2000 < 100)); break;
    case sentinel::ALARM:  led(ms % 500 < 250, 0, 0); digitalWrite(PIN_BUZ, !muted && (ms % 500 < 250)); break;
  }
}

void drawOled() {
  if (!oledOk) return;
  const auto& g = det.channel(0); const auto& F = det.channel(1); const auto& T = det.channel(2);
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  oled.setCursor(0, 0);
  oled.printf("SENTINEL  %s\n", sentinel::STATE_NAME[det.state()]);
  if (det.state() == sentinel::QUIET)
    oled.printf("baseline %lu/%lus\n", (unsigned long)det.samples(), (unsigned long)det.params().quietSamples);
  else
    oled.printf("S=%.2f %s\n", det.score(), det.coOccurrence() ? "G+F" : "");
  oled.printf("GAS %5.0fmV z%+5.1f\n", g.x, g.z);
  oled.printf("FSR %5.0fmV z%+5.1f\n", F.x, F.z);
  oled.printf("TMP %5.2fC  z%+5.1f\n", T.x, T.z);
  if (*fault) oled.printf("FAULT %s\n", fault);
  else if (alarmLatched) oled.printf("LATCHED: press BOOT\n");
#if ENABLE_WIFI
  oled.printf("%s", WiFi.softAPIP().toString().c_str());
#endif
  oled.display();
}

// ---------------- network (observers only) ----------------
#if ENABLE_WIFI
void startNetwork() {
  if (strlen(STA_SSID) > 0) { WiFi.mode(WIFI_AP_STA); WiFi.begin(STA_SSID, STA_PASS); }
  else WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);

  server.on("/", HTTP_GET, [](AsyncWebServerRequest* r) { r->send(200, "text/html", DASHBOARD_HTML); });
  server.on("/log.csv", HTTP_GET, [](AsyncWebServerRequest* r) {
    if (fsOk && LittleFS.exists(LOG_PATH)) r->send(LittleFS, LOG_PATH, "text/csv", true);
    else r->send(404, "text/plain", "no log");
  });
  server.on("/clear", HTTP_POST, [](AsyncWebServerRequest* r) {
    if (fsOk) { LittleFS.remove(LOG_PATH); LittleFS.remove(LOG_OLD); logEnsure(); logEvent("CLEAR"); }
    r->send(200, "text/plain", "cleared");
  });
  server.on("/mark", HTTP_POST, [](AsyncWebServerRequest* r) {
    String t = r->hasParam("type") ? r->getParam("type")->value() : String("unlabelled");
    t.replace(",", " ");
    logEvent("MARK", t.c_str());
    r->send(200, "text/plain", "marked " + t + " at " + String(uptimeS()) + " s");
  });
  server.on("/api/state", HTTP_GET, [](AsyncWebServerRequest* r) {
    char js[96];
    snprintf(js, sizeof(js), "{\"st\":\"%s\",\"S\":%.3f,\"t\":%lu}", sentinel::STATE_NAME[det.state()],
             det.score(), (unsigned long)uptimeS());
    r->send(200, "application/json", js);
  });
  server.addHandler(&events);
  server.begin();
#if ENABLE_MQTT
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
#endif
}
#endif

#if ENABLE_MQTT
void mqttService() {
  if (WiFi.status() != WL_CONNECTED) return;
  if (!mqtt.connected() && millis() > mqttRetryAt) {
    mqtt.connect("sentinel-node");                    // short timeout; failure just retries later
    mqttRetryAt = millis() + 10000;
  }
  mqtt.loop();
}
#endif

// ---------------- serial commands ----------------
void serialService() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.startsWith("m")) {
    String t = line.length() > 2 ? line.substring(2) : String("unlabelled");
    t.replace(",", " ");
    logEvent("MARK", t.c_str());
    Serial.printf("{\"mark\":\"%s\",\"t\":%lu}\n", t.c_str(), (unsigned long)uptimeS());
  } else if (line == "d" && fsOk) {
    File f = LittleFS.open(LOG_PATH, FILE_READ);
    while (f && f.available()) Serial.write(f.read());
    if (f) f.close();
  } else if (line == "c" && fsOk) {
    LittleFS.remove(LOG_PATH); LittleFS.remove(LOG_OLD); logEnsure();
    Serial.println("{\"log\":\"cleared\"}");
  } else if (line == "r") {
    det.rebaseline(); alarmLatched = false; logEvent("REBASELINE", "serial");
    Serial.println("{\"rebaseline\":1}");
  } else if (line == "p") {
    const auto& p = det.params();
    Serial.printf("{\"quiet\":%lu,\"alpha\":%.4f,\"zFreeze\":%.2f,\"w\":[%.2f,%.2f,%.2f],\"warn\":%.2f,\"trip\":%.2f,\"clear\":%.2f}\n",
                  (unsigned long)p.quietSamples, p.alpha, p.zFreeze, p.w[0], p.w[1], p.w[2], p.sWarn, p.sTrip, p.sClear);
  }
}

// ---------------- setup ----------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZ, OUTPUT); pinMode(PIN_R, OUTPUT); pinMode(PIN_G, OUTPUT); pinMode(PIN_B, OUTPUT);
  pinMode(PIN_ACK, INPUT_PULLUP);
  led(0, 0, 1);

  analogReadResolution(12);
  analogSetPinAttenuation(PIN_MQ, ADC_11db);     // usable ~150..2450 mV (ESP-IDF v4.4 table)
  analogSetPinAttenuation(PIN_FSR, ADC_11db);

  ds.begin();
  ds.setResolution(11);
  ds.setWaitForConversion(false);
  ds.requestTemperatures();

  Wire.begin(PIN_SDA, PIN_SCL);
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  if (!oledOk) Serial.println("{\"warn\":\"OLED not found at 0x3C\"}");

  fsOk = LittleFS.begin(true);
  if (!fsOk) Serial.println("{\"warn\":\"LittleFS mount failed\"}");
  logEnsure();

#if ENABLE_WIFI
  startNetwork();
#endif
  tBoot = millis();
  logEvent("BOOT");
}

// ---------------- main loop ----------------
void loop() {
  // 1. Alarm path first: operator button and outputs, every pass, no network involved.
  bool down = digitalRead(PIN_ACK) == LOW;
  if (down && !btnDown) { btnDown = true; btnSince = millis(); }
  if (!down && btnDown) {
    btnDown = false;
    uint32_t held = millis() - btnSince;
    if (held >= 3000) { det.rebaseline(); alarmLatched = false; logEvent("REBASELINE", "button"); }
    else if (held >= 50) { muteUntil = millis() + MUTE_MS; alarmLatched = false; logEvent("ACK"); }
  }
  driveOutputs();
  serialService();
#if ENABLE_MQTT
  mqttService();
#endif

  if (millis() - tLast < SAMPLE_MS) return;
  tLast = millis();

  // 2. Sample
  uint32_t t0 = micros();
  double x[sentinel::NCH];
  x[0] = readMv(PIN_MQ);
  x[1] = readMv(PIN_FSR);
  x[2] = readTemp();
  usRead = micros() - t0;

  fault = "";
  if (x[0] >= GAS_SAT_MV) fault = "gas_saturated";
  else if (tempBad >= 5) fault = "ds18b20_missing";

  // 3. Detect
  uint32_t t1 = micros();
  bool changed = det.step(x);
  usDet = micros() - t1;
  if (changed) {
    if (det.state() == sentinel::ALARM) alarmLatched = true;
    logEvent("TRANSITION");
  }
  driveOutputs();                                  // reflect a new state immediately

  // 4. Observers
  drawOled();
  const auto& g = det.channel(0); const auto& F = det.channel(1); const auto& T = det.channel(2);
  char js[360];
  snprintf(js, sizeof(js),
           "{\"t\":%lu,\"st\":\"%s\",\"S\":%.3f,\"co\":%d,\"x\":[%.1f,%.1f,%.3f],\"mu\":[%.1f,%.1f,%.3f],"
           "\"z\":[%.3f,%.3f,%.3f],\"ur\":%lu,\"ud\":%lu,\"heap\":%lu,\"latched\":%d,\"fault\":\"%s\"}",
           (unsigned long)uptimeS(), sentinel::STATE_NAME[det.state()], det.score(), det.coOccurrence() ? 1 : 0,
           g.x, F.x, T.x, g.mu, F.mu, T.mu, g.z, F.z, T.z, (unsigned long)usRead, (unsigned long)usDet,
           (unsigned long)ESP.getFreeHeap(), alarmLatched ? 1 : 0, fault);
  Serial.println(js);                              // eval/capture_serial.py records this stream
#if ENABLE_WIFI
  if (events.count() > 0) events.send(js, "s", millis());
#endif
#if ENABLE_MQTT
  if (mqtt.connected()) mqtt.publish(MQTT_TOPIC, js);
#endif
}
