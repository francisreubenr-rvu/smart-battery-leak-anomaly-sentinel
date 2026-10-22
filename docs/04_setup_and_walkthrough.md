# 4. Setup instructions and full walkthrough

This takes a team from an unopened bag of parts to a running demo. Steps marked
**(critical path)** gate everything after them.

## 4.1 Get the code

```bash
git clone https://github.com/francisreubenr-rvu/smart-battery-leak-anomaly-sentinel.git
cd smart-battery-leak-anomaly-sentinel
```

The repository is private; teammates need to be added as collaborators on GitHub first.

## 4.2 Start the MQ-135 burn-in now (critical path)

The MQ-135 datasheet requires more than 24 hours of preheat before first use [S10]. Do this
before anything else, in parallel with the rest of the setup:

1. Connect only the MQ-135 module: VCC to a 5 V USB adapter or power bank, GND to its ground.
   Nothing else needs to be connected; the ESP32 is not required for burn-in.
2. Leave it in a ventilated room for at least 24 hours. It will get warm and may smell faintly
   at first; that is normal.
3. Note the start time in `eval/hw_trials_template.csv` (notes column).

## 4.3 Install the toolchain

Pick one.

**Option A: Arduino IDE 2.x**

1. Install Arduino IDE 2.x.
2. File > Preferences > Additional boards manager URLs:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Tools > Board > Boards Manager: install **esp32 by Espressif Systems**, version 3.x.
4. Tools > Manage Libraries: install
   - OneWire (Paul Stoffregen)
   - DallasTemperature (Miles Burton)
   - Adafruit SSD1306
   - Adafruit GFX Library
   - Async TCP (ESP32Async)
   - ESP Async WebServer (ESP32Async)
   - PubSubClient (Nick O'Leary), only if you enable MQTT
5. Open `firmware/sentinel/sentinel.ino` (the other `.h` files open as tabs).
6. Tools > Board: **ESP32 Dev Module**; Tools > Partition Scheme: **Huge APP (3MB No OTA/1MB SPIFFS)**.

**Option B: PlatformIO (VS Code or command line)** (this is how the repository was compiled)

```bash
pip install platformio
cd firmware
pio run -e esp32dev                 # build
pio run -e esp32dev -t upload       # flash
pio device monitor -b 115200        # watch the JSON stream
```

**Option C: flash the prebuilt image, no toolchain**

```bash
pip install esptool
esptool --chip esp32 --port COM5 write-flash 0x0 firmware/prebuilt/sentinel_esp32dev_merged.bin
```

(Older esptool versions spell it `esptool.py ... write_flash`.) Or use Espressif's browser
flasher at https://espressif.github.io/esptool-js/ with offset 0x0.

## 4.4 USB driver

Look at the small chip next to the Type-C connector:

| Chip marking | Driver |
|---|---|
| CP2102 / CP2104 | Silicon Labs CP210x VCP driver |
| CH340 / CH9102 | WCH CH34x driver |

A new COM port should appear in Windows Device Manager (or `/dev/ttyUSB0` on Linux; add your
user to the `dialout` group). Use a data cable; many Type-C cables are charge-only. If upload
stalls at "Connecting...", hold BOOT while it starts.

## 4.5 Wire it (see `docs/figures/wiring.png`)

Do this with the board unplugged.

1. **MQ-135:** VCC to ESP32 5V/VIN, GND to GND. AO to a 15k resistor; the other end of the 15k
   is the junction; junction to GPIO34; junction to a 10k resistor to GND. Do not use DO.
   **Never connect AO straight to the ESP32.**
2. **FSR-402:** one leg to 3V3, other leg to the junction; junction to GPIO35; junction to a
   10k resistor to GND.
3. **DS18B20 probe:** red to 3V3, black to GND, yellow (DQ) to GPIO4, and a 4.7k resistor from
   DQ to 3V3.
4. **OLED:** VCC 3V3, GND, SDA GPIO21, SCL GPIO22.
5. **Buzzer:** + to GPIO25, - to GND.
6. **RGB LED (common cathode):** longest leg to GND; R through 330 ohm to GPIO26, G through 100
   ohm to GPIO27, B through 100 ohm to GPIO13.
7. Check with a multimeter before powering: no short between 3V3 and GND, 5V and GND.

## 4.6 Build the bay and plate

Follow section 2.4: lidded food box with the MQ-135 facing down, a taped swab port and two
vents, ESP32 outside; FSR stack of base, FSR, foam puck, top plate, rubber bands; dummy cell
with the DS18B20 taped to it.

## 4.7 First power-on and checks

1. Flash, open the serial monitor at 115200. You should see `{"warn":...}` lines only if the
   OLED or file system is missing, then one JSON line per second, e.g.
   `{"t":12,"st":"QUIET","S":0.000,...}`.
2. LED is blue for the 90 s quiet window, then green (NORMAL).
3. OLED shows state, the three channels and the access-point address.
4. Join Wi-Fi `SENTINEL-AP` (password `sentinel2026`; change it in `config.h` before any public
   demo) and open http://192.168.4.1.

| Check | Expected | If not |
|---|---|---|
| Gas mV at rest after burn-in | a few hundred mV, well below 2400 | 0 mV: wrong pin (ADC2?) or AO not connected; at or above 2400 mV: divider missing |
| Force mV at rest | 1300 to 2000 mV | adjust rubber-band preload |
| Temperature | room temperature, within 0.5 C of a reference thermometer | 85.0 or -127: missing 4.7k pull-up or wrong pin |
| Dashboard updates every second | yes | phone may drop the AP because it has no internet: tell it to stay connected |

## 4.8 Warm-up and calibration

1. After each cold start, the MQ-135 heater needs time to settle. Log one cold start with
   `eval/capture_serial.py` and note when the gas trace flattens; that is your warm-up time
   [HW-TBD, expect minutes]. Before trusting the gas channel, wait that long and then
   long-press BOOT (3 s) to re-baseline, so the quiet window starts on a settled sensor.
2. FSR: set the preload, then re-baseline.
3. Record a 2 hour null run (nothing happening) and run
   `python eval/fit_noise_model.py eval/runs/null_1.jsonl`; copy the measured noise and drift
   into `simulation/python/scenarios.py` and re-run the benchmark. From then on [SIM] numbers
   use your hardware's noise, not assumptions.

## 4.9 Demo protocol (safe)

Wait for green. Then, with 5 minutes between steps:

| Step | Do | Expected |
|---|---|---|
| 1. Gas alone | Bring an IPA-dampened cotton swab to the side port for 5 s, then remove it | WARN then ALARM within seconds; clears after the bay vents |
| 2. Force alone | Press the top plate firmly with a thumb for 20 s (or stack a calibration weight) | WARN, then ALARM as the press builds; clears on release |
| 3. Both | Swab plus press plus a hand cupped around the probe | ALARM quickly, OLED shows G+F |
| 4. Control: breath | Exhale gently toward the bay from 30 cm | Expect WARN; ALARM is possible (see limitations) |
| 5. Control: knock | Knuckle tap on the bench | Nothing (debounce) |

Press BOOT briefly to acknowledge. Use the dashboard's "Mark" buttons (or type labels into
`capture_serial.py`) at the start of each step so the log has ground truth.

**Never** puncture, crush, short, overcharge or heat a real cell. Keep IPA away from the hot
heater: damp swab only, never a pour, room ventilated.

## 4.10 Wokwi simulation (no hardware needed)

Wokwi has no MQ-135 or FSR part, so two potentiometers stand in for them (no divider is
modelled). `simulation/wokwi/diagram.json` contains the circuit.

**Wokwi for VS Code:** `cd firmware && pio run -e esp32dev_offline`, open `simulation/wokwi`
in VS Code, run "Wokwi: Start Simulator" (`wokwi.toml` points at the offline build).

**Wokwi web editor:** create a new ESP32 project, replace `diagram.json` with ours, add the four
files from `firmware/sentinel/`, set `#define ENABLE_WIFI 0` at the top of `config.h`, and add
the libraries in `simulation/wokwi/libraries.txt`. Keep the pots still for 90 s, then turn the
gas pot quickly (puff), the force pot slowly (swelling), or both.

The Wokwi project was prepared but has not been run inside Wokwi by the authors of this
repository; part pin names follow Wokwi's catalogue and should be checked in the editor.

## 4.11 Python simulation, tests and benchmark

```bash
pip install -r simulation/python/requirements.txt
python -m pytest tests -q                         # equivalence + unit tests (needs g++)
cd simulation/python
python run_benchmarks.py --seeds 20 --hours 2 --out ../../results/sim
```

## 4.12 Hardware evaluation

See `docs/05_benchmarks_and_evals.md` section 5.6 for the full protocol. In short:

```bash
pip install -r eval/requirements.txt
python eval/capture_serial.py --port COM5 --out eval/runs/events_1.jsonl
python eval/analyze_run.py eval/runs/*.jsonl --out results/hw/report.md
```

## 4.13 Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Gas reads 0 with Wi-Fi on | Pin on ADC2 | Use GPIO34/35 only |
| Gas at or above 2400 mV, `gas_saturated` | Divider missing or wrong | Recheck 15k top, 10k bottom |
| Temperature 85.0 or -127, `ds18b20_missing` | No pull-up, wrong DQ pin | 4.7k DQ to 3V3, GPIO4 |
| Blank OLED | Address 0x3D or swapped SDA/SCL | Check wiring; try 0x3D in `oled.begin` |
| Brownout resets | Heater plus Wi-Fi exceed the port | 5 V / 1 A adapter |
| Constant WARN right after boot | Quiet window ran on an unsettled MQ-135 | Wait for warm-up, long-press BOOT |
| Breath triggers WARN | MOX sensors respond to humidity and VOCs in breath [S10], [S11] | Expected limitation; documented |
| Upload fails | Charge-only cable or missing driver | Data cable, CP210x / CH34x driver |

## 4.14 Viva walkthrough: why each decision

| Question | Answer |
|---|---|
| Why ADC1 pins only? | ESP-IDF states ADC2 is used by the Wi-Fi driver, so ADC2 reads fail while Wi-Fi is on [S17]. |
| Why the 15k/10k divider? | The module output can approach 5 V; the ESP32 measures reliably up to about 2450 mV at 11 dB [S17]; 0.4 x 5 V = 2.0 V. |
| Why 10k for the FSR? | The geometric mean of the expected working resistances maximises slope at mid-scale, and limits current to under 0.4 mA [S19]. |
| Why z-scores and not ppm? | The MQ-135 is not selective and drifts with humidity [S10], [S11], [S12]; a ppm number would be false precision. Relative change is honest. |
| Why an adaptive baseline? | A static boot baseline goes stale under drift; in [SIM] it spent 76% of a null run in WARN or worse. |
| Why freeze a channel during an anomaly? | Otherwise the baseline learns the anomaly and the alarm clears while the hazard persists. |
| Why still relearn slowly? | Without it, v1 deadlocked after the first alarm in simulation, never re-arming. |
| Why one-sided fusion? | Every hazard of interest raises its signal; falling signals are not hazards. |
| Why the co-occurrence rule? | Two moderate anomalies at once are stronger evidence than one large one. |
| Why is the alarm on GPIO in the loop? | So Wi-Fi, the dashboard or MQTT can never delay or suppress it. |
| What can it not do? | Identify electrolyte; detect very slow drifts (below about 0.2 mV/s at the pin in [SIM]); reject breath reliably. |
| Is the 22-minute lead time yours? | No. It is from a purpose-built sensor on a module [S03]; our lead time is [HW-TBD]. |
