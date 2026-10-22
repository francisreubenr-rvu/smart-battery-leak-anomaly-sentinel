# Firmware build record (measured, compile-time)

These numbers are real measurements from compiling the firmware in this repository; they are
static sizes reported by the toolchain, not runtime behaviour on hardware.

| Item | Value |
|---|---|
| Date | 2026-10-22 |
| Toolchain | PlatformIO Core 6.2.0, platform `espressif32`, framework-arduinoespressif32 4.30312.261016 (Arduino-ESP32 core 3.3.x) |
| Board | `esp32dev` (ESP32-WROOM-32 DevKit), partition table `huge_app.csv` |

| Environment | Purpose | Static RAM | Flash (app) | Result |
|---|---|---|---|---|
| `esp32dev` | Default: soft AP + dashboard | 48,560 B (14.8% of 327,680) | 1,242,564 B (39.5% of 3,145,728) | SUCCESS |
| `esp32dev_mqtt` | Default + MQTT telemetry | 49,968 B (15.2%) | 1,270,984 B (40.4%) | SUCCESS |
| `esp32dev_offline` | No Wi-Fi (Wokwi) | 24,372 B (7.4%) | 436,296 B (13.9%) | SUCCESS |

Note: with the default 1.25 MB app partition the Wi-Fi build used 94.7% of flash
(1,241,524 of 1,310,720 B, first build of the day), which is why `platformio.ini` selects
`huge_app.csv` (3 MB app, no OTA).

Prebuilt image: `firmware/prebuilt/sentinel_esp32dev_merged.bin` (flash at offset 0x0).
SHA-256 `a802657722baeb034337ffbce94b9c4b8922bbac706061f54a623a66560c4aef`.
Runtime figures (loop time, free heap, alarm latency) are [HW-TBD]: the firmware reports
them live (`ur`, `ud`, `heap` fields) and `eval/analyze_run.py` tabulates them.
