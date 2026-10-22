# 2. System design

![Architecture](figures/architecture.png)

## 2.1 Layers

| Layer | Components | Responsibility |
|---|---|---|
| Sensing | MQ-135, FSR-402, DS18B20 | Produce three raw signals around the test cell |
| Edge compute | ESP32-WROOM-32 | Sample at 1 Hz, run `detector.h`, drive the alarm, log events |
| Local alarm | Active buzzer, RGB LED, OLED, BOOT button | Alert and accept acknowledgement with no network |
| Observers (optional) | Soft-AP dashboard (SSE), CSV download, MQTT | Visualise, export, integrate; never on the alarm path |

## 2.2 Pin map (ESP32-WROOM-32 DevKit)

| Function | GPIO | Why this pin |
|---|---|---|
| MQ-135 AO (through divider) | 34 (ADC1_CH6) | ADC1 works with Wi-Fi on; ADC2 is used by the Wi-Fi driver [S17]. Input-only pin. |
| FSR divider node | 35 (ADC1_CH7) | Same reason. Input-only pin. |
| DS18B20 DQ | 4 | Ordinary GPIO, not a strapping pin, 4.7k pull-up to 3V3 [S20] |
| OLED SDA / SCL | 21 / 22 | Default I2C pins; SSD1306 at address 0x3C |
| Buzzer | 25 | Output, active high |
| RGB LED R / G / B | 26 / 27 / 13 | Outputs, common cathode to GND |
| Acknowledge / re-baseline | 0 (on-board BOOT) | Already wired to a button; internal pull-up; never held low at reset |

Avoid: GPIO 6 to 11 (connected to flash), and strapping pins 0, 2, 12, 15 for sensors.

![Wiring](figures/wiring.png)

## 2.3 Electrical calculations

### MQ-135 output level shift

The module runs from 5 V, so its AO pin can approach 5 V. The ESP32 pin is 3.3 V tolerant only
and, at 11 dB attenuation, measures reliably from about 150 to 2450 mV [S17].

    Vpin = Vao * R2 / (R1 + R2) = Vao * 10k / (15k + 10k) = 0.4 * Vao
    Vao = 5.0 V  ->  Vpin = 2.0 V      (inside 150..2450 mV, 450 mV headroom)

If the resistor pack has no 15k, use 10k + 4.7k in series as R1 (gain 0.405, 5 V gives
2.03 V). The divider's 25k slightly loads the module's own load resistor; this changes the
absolute reading, not the method, because the detector works on relative z-scores. Firmware
flags `gas_saturated` if the pin reads at or above 2400 mV.

### FSR divider

    3V3 -- FSR -- node(GPIO35) -- RM -- GND
    Vout = 3.3 * RM / (RM + Rfsr)

The slope dVout/dRfsr over a working range [Rlow, Rhigh] is best balanced when
RM = sqrt(Rlow * Rhigh). With a preloaded plate the expected working range is roughly
3k to 30k [HW-TBD: confirm with a multimeter while pressing the plate]:

    RM = sqrt(3k * 30k) = 9.5k  ->  choose 10k
    At preload Rfsr = 10k: Vout = 1.65 V (mid-scale)
    Worst case Rfsr = 200 ohm: I = 3.3 / 10.2k = 0.32 mA

The FSR's resistance exceeds 1 Mohm unloaded and falls to a few hundred ohms under a hard
press [S22]; only qualitative force is attainable [S22], so the channel is used as a relative
signal. Creep is under 5% per time decade and hysteresis up to about +10% [S19], which is
exactly what the adaptive baseline absorbs.

### LED and buzzer

| Load | Resistor | Approximate current at 3.3 V |
|---|---|---|
| Red (Vf about 2.0 V) | 330 ohm | about 4 mA |
| Green, blue (Vf about 2.9 to 3.1 V) | 100 ohm | about 2 to 4 mA |
| Active buzzer | none | [HW-TBD] measure; if above about 12 mA drive it through an NPN (BC547, 1k base) |

### Power budget

| Load | Value | Source |
|---|---|---|
| MQ-135 heater | 5 V / about 33 ohm = about 152 mA, about 0.76 W | [LIT] [S10] |
| ESP32 with Wi-Fi soft AP | [HW-TBD] measure with a USB meter | |
| OLED, DS18B20, LED, FSR divider | a few mA each or less | [HW-TBD] |

A USB 2.0 port supplies 500 mA, enough for this load. The 24 hour burn-in should run from a
5 V / 1 A adapter or power bank, not a laptop.

## 2.4 Mechanical set-up (no enclosure was bought)

    side view of the vapour bay (500 mL lidded food box)

      +------------- lid ---------------+
      |        [ MQ-135 facing down ]   |   ESP32 stays OUTSIDE the box
      |                                 |   (its heat would bias the gas channel)
      |  taped 10 mm side port  ->  o   |   swab enters here for 5 s
      |                                 |
      |  vent  .              .  vent   |   two 3 mm holes so the bay recovers
      +---------------------------------+

    FSR stack (bottom to top), held by two rubber bands or a binder clip

      top plate (card or perfboard)
      10 mm foam / rubber puck  (spreads load over the 14.7 mm active area)
      FSR-402
      rigid base (the 5x5 perfboard)
      dummy "cell": wooden block or a dead, discharged, intact cell; DS18B20 taped to it

Set the rubber-band preload so the FSR reads 1.3 to 2.0 V at rest. Mark the band positions so
the preload is repeatable between sessions.

## 2.5 Firmware structure

| File | Role |
|---|---|
| `firmware/sentinel/sentinel.ino` | Setup, 1 Hz loop, sensor reads, outputs, button, logging, network observers |
| `firmware/sentinel/detector.h` | Portable detection core (no Arduino dependency), shared with the host tests |
| `firmware/sentinel/config.h` | Pins, feature flags, network, logging constants |
| `firmware/sentinel/dashboard.h` | Single-file offline dashboard (no CDN), live over Server-Sent Events |
| `firmware/platformio.ini` | Three build environments: default, `esp32dev_mqtt`, `esp32dev_offline` (Wokwi) |

Loop order is deliberate: (1) read the BOOT button and drive the buzzer and LED, (2) every
1000 ms read sensors, (3) run the detector and immediately re-drive outputs, (4) only then
update the OLED, log, dashboard and MQTT. A Wi-Fi stall can delay step 4, never steps 1 to 3.

Interfaces exposed on the soft AP `SENTINEL-AP` (default address 192.168.4.1):

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Dashboard |
| `/events` | SSE | One JSON sample per second |
| `/log.csv` | GET | Download the on-device event log |
| `/clear` | POST | Clear the log |
| `/mark?type=gas` | POST | Write an evaluation mark (event start) to the log |
| `/api/state` | GET | Current state and score as JSON |

Serial at 115200 baud prints the same JSON per second and accepts `m <label>` (mark),
`d` (dump log), `c` (clear log), `p` (print parameters), `r` (re-baseline).

## 2.6 Compile-time resources (measured)

From `results/firmware_build.md` (PlatformIO, Arduino-ESP32 core 3.3.x, `huge_app.csv`):

| Build | Static RAM | Flash |
|---|---|---|
| Default (Wi-Fi + dashboard) | 48,560 B (14.8%) | 1,242,564 B (39.5% of 3 MB) |
| With MQTT | 49,968 B (15.2%) | 1,270,984 B (40.4%) |
| Offline (Wokwi) | 24,372 B (7.4%) | 436,296 B (13.9%) |

With the default 1.25 MB app partition the Wi-Fi build filled 94.7% of flash, so the project
uses the `huge_app` partition (no OTA, which the project does not need).
