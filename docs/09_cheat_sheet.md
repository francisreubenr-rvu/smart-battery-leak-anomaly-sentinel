# 9. Cheat sheet

```
PINS    MQ AO -> 15k -> GPIO34 (10k to GND)      FSR: 3V3 -> FSR -> GPIO35 (10k to GND)
        DS18B20 DQ GPIO4 (+4.7k to 3V3)           OLED SDA21 SCL22 0x3C
        BUZ 25 | RGB 26/27/13 (330/100/100 ohm) | BOOT GPIO0: short = mute 60 s, long 3 s = re-baseline
RULES   ADC1 only (Wi-Fi owns ADC2) | 11 dB: 150..2450 mV | MQ heater ~152 mA @ 5 V | 24 h burn-in first
ALGO    90 s Welford -> z_i = (x - mu)/max(sigma, sigma_min) -> S = .45 zG+ + .35 zF+ + .20 zT+
        baseline: quiet channel alpha .01 (mean + var); anomalous channel alpha .002 (mean only)
        floors 8 mV / 8 mV / 0.5 C | drift clamp 5 / 5 / 0.02 per sample
STATE   WARN S>=2.0 x3 | ALARM S>=3.5 x3 or (zG>3 and zF>3) x3 | clear S<1.5 x10 | latch until BOOT
WEB     SSID SENTINEL-AP -> 192.168.4.1 | /events SSE | /log.csv | POST /clear | POST /mark?type=gas
SERIAL  115200, JSON per second | m <label> mark | d dump | c clear | p params | r re-baseline
BUILD   cd firmware && pio run -e esp32dev -t upload   (or flash prebuilt/..._merged.bin at 0x0)
TEST    python -m pytest tests -q   (C++ == Python on 108k samples)
SIM     cd simulation/python && python run_benchmarks.py --seeds 20
HW      eval/capture_serial.py -> eval/analyze_run.py -> results/hw/report.md
[SIM]   v2: 100% armed, 100% recall, ~4 s gas / ~104 s force latency, 0 false alarms/h, AUC 0.929
        static gas-only: 76% of a quiet run in WARN+; v1: armed for 41% of events (deadlock)
LIMITS  breath -> WARN always (ALARM 12%); ramps < ~0.2 mV/s absorbed; no electrolyte identification
CLAIM   "drift-tolerant fused anomaly detection", NOT "electrolyte detection"
```
