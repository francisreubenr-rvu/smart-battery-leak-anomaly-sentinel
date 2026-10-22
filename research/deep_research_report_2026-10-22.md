# Deep research report (archived, 2026-10-22)

> **Archive notice.** This is the research report produced by the research pass on
> 22 October 2026, kept here as the primary research record. The findings, claim audit, bill
> of materials, design calculations and algorithm (sections 1 to 4) are reproduced in full;
> the long code listings and procedural sections (5, 6, 8 to 11) are abridged here because
> their revised, complete versions are the repository files named below. Dashes were
> normalised to project style. It is **superseded** where it conflicts with the repository:
>
> - The firmware and simulator in this report describe detector **v1** (synopsis
>   specification). Simulation later showed v1 deadlocks after the first alarm; the repository
>   ships **v2** (see `process/PROCESS_LOG.md`, steps 9 and 10, and `docs/03_algorithm.md`).
> - The firmware here is a single `.ino`; the repository splits it into `detector.h`,
>   `config.h`, `dashboard.h` and `sentinel.ino`, and has been compiled.
> - The simulator here (`sim_eval.py`) was replaced by `simulation/python/` (scenarios,
>   a detector mirror proven equivalent to the firmware, and a benchmark runner).
> - Bibliographic details were re-checked against Crossref afterwards; the corrected list is
>   in `references/`.

---

# Smart Battery Leak and Anomaly Sentinel: Research and Engineering Package

The project can be built with the parts the team has already paid for (Rs 1,715), on three conditions: the MQ-135 output must be divided down before it reaches an ADC1 pin, the detector must be described as a drift-tolerant anomaly detector and not an electrolyte analyser, and two of the four synopsis citations need correcting before review.

**RV University, School of CSE | Internet of Things (CS2404), 2025-2026 | Guide: Dr. Sheela S**
**Team:** Francis Reuben R (1RUA25CSE0168), Avaneesh Rajesh Shetty (1RUA25CSE0096), Mohammed Affan Khan (1RUA25CSE0265), Vivek Gowda BN (1RUA25CSE0530)

## TL;DR

- **The design is sound and fully buildable.** It uses an ESP32 (Wi-Fi on), the MQ-135 on GPIO34 through a 15k/10k divider, the FSR on GPIO35 with a 10k measuring resistor, and the DS18B20 on GPIO4 with a 4.7k pull-up. A Welford-initialised, exponentially weighted baseline is frozen during anomalies, per-channel z-scores are fused with weights, and an alarm with hysteresis drives a buzzer and LED that work with no network.
- **The literature supports the idea, but two synopsis claims must change.**
  - Supported: the 50 ppb DMC result (Lu et al., Matter 2020) and the 1,357 s swelling lead time (Bang et al., eTransportation 2025).
  - The "cheap detectors are lacking" wording comes from Lu et al. 2020, not the 2025 COF paper.
  - Patent WO2021001108A1 uses an FSR to sense vent-gas pressure in the housing. It is not pressed against a cell.
  - The Isolation Forest figure (under 16 ms, 80 KB, 50 trees) is correct, and so is the platform: the Antonini et al. (Sensors 2023) system is an ESP32 running MicroPython.
- **There are no measured results yet, and this package does not invent any.** Every number is labelled [LIT] (from cited literature), [SIM] (from the simulation code) or [HW-TBD] (a placeholder to fill from hardware runs). The main claim the team can defend is a comparison between fused adaptive detection and a static boot baseline under drift. It is not a claim to detect electrolyte, because the MQ-135 cannot identify carbonates.

## Key Findings

| Synopsis claim | Verdict | Correct citation and wording |
|---|---|---|
| 2020 MOF film detects DMC at 50 ppb and catches a leaking cell hours before voltage moves | **Supported, but reword** | Lu et al., *Matter* 3(3):904-919, 2020. Rapid detection of DMC at 50 ppb and of a 20 nL electrolyte leak; the leaking battery's voltage stayed close to a pristine battery's for several hours while the sensor flagged it. Published in Matter (Cell Press); ScienceDirect only hosts it. |
| 2025 ACS AMI COF paper says cheap embeddable carbonate detectors are lacking | **Partly supported** | Zhao et al., *ACS Appl. Mater. Interfaces* 17(6):10108-10117, 2025, is a real paper on COF chemiresistive sensors for ethylene carbonate vapour. The "lacking" wording is verifiable in Lu et al. 2020, so attribute it there. |
| Swelling sensor detects about 1,357 s (about 22 min) before thermal runaway | **Supported, with context** | Bang et al., *eTransportation* 24:100404, 2025. A piezoresistive sponge sensor (3.90 per kPa) gave module-level early detection 1,357 s before explosion in an overcharge test. A module under compression, not a hobby FSR. |
| WO2021001108A1 places a thin-film FSR against a traction cell | **Incorrect, must fix** | The patent (IEE S.A., priority 2019-07-03, published 2021-01-07) describes an FSR pressure sensor detecting thermal runaway through pressure in the traction battery housing; in one embodiment the FSR sits outside the housing connected to the interior space. It does not measure cell swelling directly. |
| Isolation Forest needs about 80 KB RAM and under 16 ms on an ESP32 with MicroPython | **Supported** | Antonini et al., *Sensors* 23(4):2344, 2023: under 16 ms with an ensemble of 50 trees and 80 KB of RAM, trained on-device in 1.2 to 6.4 s, on an ESP32 with MicroPython. |

**What the evidence means for this project**

1. Gas can give an early warning, but the right sensor matters. Essl et al. (Batteries 2021) group pre-runaway gases into H2 and electrolyte vapour/VOCs and find detection depends on the failure case. Cai et al. (eTransportation 2021) report first venting happens before thermal runaway, with CO2 the main first-vent gas. Torres-Castro et al. (J. Electrochem. Soc. 2024) recorded a VOC-sensor warning of 7.1 min in a single-cell over-temperature test, ranking rapid EIS first, then VOC sensors, then H2 sensors. Commercial alerts work because those sensors are selective. The MQ-135 is not, so this project frames gas as one evidence channel among three.
2. The MQ-135 limits what the project can claim. The Hanwei datasheet specifies a 5 V heater, about 33 ohm heater resistance, heater power under 800 mW and a preheat of over 24 hours. Its targets include alcohol but not carbonates, and its own curves show temperature and humidity move the resistance. The IPA demo therefore stands in for "a VOC appears" and is not a model of DMC.
3. Swelling is the stronger second channel, and it needs fusion. The FSR-402 datasheet lists long-term drift under 5% per log10(time) and hysteresis up to +10%; Pololu warns only qualitative results are generally attainable. A drifting preload needs an adaptive baseline.
4. Two firmware rules are hard constraints. ESP-IDF states ADC2 is used by the Wi-Fi driver, so analog inputs go on ADC1 (GPIO32 to 39). The measurable range at 11 dB is about 150 to 2450 mV (ESP-IDF v4.4), which sets the MQ-135 divider ratio.

## Details

### 1. Literature review (condensed)

- **(a) Electrolyte composition and leakage.** Electrolytes are LiPF6 (or LiClO4, LiBF4) in organic carbonates: DMC, DEC, EMC, EC and PC. Hildebrand et al. (Energy Technology, 2024) describe leakage, venting and fire; HF, CH4, CO and CO2 can be released with electrolyte vapour on venting. Research sensors reach ppb levels (MOF 50 ppb DMC; Ce-ZnO 50 ppb EMC; Co/Pd-SnO2 about 1.6 response at 500 ppb DMC with a response within 50 s to a real leak). None is a cheap module.
- **(b) Gas sensing timing.** Koch et al. (Batteries 2018) and Cai et al. show vent gas precedes thermal runaway in traction-scale cells. A Honeywell overcharge test (vendor data via batterydesign.net) reported an electrolyte-sensor alarm about 7 min before runaway, while H2, CO, CO2 and CH4 sensors responded only at the explosion. Vendor evidence, not peer reviewed.
- **(c) Swelling and strain.** Bang et al. 2025: 1,357 s lead. Gu et al. (Communications Engineering 2025): strain can warn earlier than temperature. Cai et al. combined expansion force and CO2 for pack fault detection, the closest precedent for gas plus force fusion.
- **(d) MQ-135 and MOX sensors.** SnO2 on an alumina tube; Rs 30 to 200 kohm at 100 ppm NH3. Water vapour acts as a reducing gas on SnO2 and shifts baseline and sensitivity (Saruhan et al., Frontiers in Sensors 2021). Abdullah et al. (Sensors 2022) found higher temperature and humidity reduced response for most MOX sensors and that regression could partly correct it. The 24 h preheat is a datasheet requirement.
- **(e) Online statistics.** Welford (1962) for stable online mean and variance; Roberts (1959) for geometric (exponentially weighted) moving averages; Page (1954) for CUSUM.
- **(f) TinyML.** Isolation Forest (Liu, Ting and Zhou, ICDM 2008); Antonini et al. 2023 show on-MCU training and inference.
- **(g) ESP32 ADC.** ADC2 unusable with Wi-Fi. Measurable ranges (ESP-IDF v4.4): 0 dB 100 to 950 mV, 2.5 dB 100 to 1250 mV, 6 dB 150 to 1750 mV, 11 dB 150 to 2450 mV. eFuse Vref calibration via esp_adc_cal; Arduino `analogReadMilliVolts()` applies it.
- **(h) FSR-402.** Above 1 Mohm at rest, a few hundred ohms under heavy press (Pololu). Vout = V+ * RM / (RM + RFSR); choose RM to maximise sensitivity over the desired range and limit current (Interlink).
- **(i) DS18B20.** 9 to 12 bit; 750 ms at 12 bits, 375 ms at 11 bits; plus or minus 0.5 C from -10 to +85 C; 4.7k pull-up.

### 2. Bill of materials (actual purchase, Bengaluru)

| # | Item | Qty | Unit (Rs) | Line (Rs) | Role |
|---|---|---|---|---|---|
| 1 | ESP32 Type-C DevKit (WROOM-32 class) | 1 | 490 | 490 | MCU, Wi-Fi |
| 2 | MQ-135 module | 1 | 130 | 130 | VOC channel |
| 3 | FSR force sensor (402-class) | 1 | 490 | 490 | Swelling channel |
| 4 | DS18B20 waterproof probe | 1 | 90 | 90 | Thermal context |
| 5 | Active buzzer | 1 | 25 | 25 | Local alarm |
| 6 | RGB LED | 3 | 10 | 30 | Status |
| 7 | 0.96 in OLED SSD1306 I2C 128x64 | 1 | 220 | 220 | Local display |
| 8 | Breadboard (full) | 1 | 90 | 90 | Prototype |
| 9 | Mixed resistor pack | 1 | 85 | 85 | Dividers, pull-up, LED |
| 10 | 5x5 perfboard | 1 | 75 | 75 | Final sensor head |
| 11 | Small breadboards | 2 | 60 | 120 | Sensor bay, alarm board |
| 12 | Jumper wire packs | 2 | 45 | 90 | Wiring |
| | **Billed total** | | | **1,935** | |
| | Discount | | | -220 | |
| | **Paid** | | | **1,715** | |

Synopsis estimate Rs 1,746; paid is Rs 31 below (-1.8%); billed before discount was Rs 189 above (+10.8%); both inside the approved Rs 1,150 to 2,200 range. Not purchased: an NPN transistor (only if the buzzer draws more than about 12 mA) and an enclosure (improvise from a lidded food box).

### 3. System design

Pin map: MQ-135 AO via divider to GPIO34 (ADC1_CH6); FSR node to GPIO35 (ADC1_CH7); DS18B20 DQ to GPIO4 with 4.7k to 3V3; OLED SDA/SCL 21/22 at 0x3C; buzzer GPIO25; RGB 26/27/13 common cathode; BOOT button GPIO0. Avoid strapping pins 0, 2, 12, 15 for sensors and GPIO 6 to 11 (flash).

MQ-135 level shifting: R1 = 15k (top), R2 = 10k (bottom), gain 0.4, so 5.0 V becomes 2.0 V. Alternative 10k + 4.7k series (gain 0.405). Never connect AO directly; DO unused.

Power: heater 5 V / 33 ohm = about 152 mA (0.76 W) [LIT]; other loads [HW-TBD]. Use a 5 V/1 A adapter for burn-in.

FSR divider: FSR from 3V3 to GPIO35, RM from GPIO35 to GND. Sensitivity is largest for RM = sqrt(Rlow * Rhigh); with an expected preloaded range of about 3k to 30k [HW-TBD], RM = 9.5k, so 10k. Worst-case current at 200 ohm: 0.32 mA.

Other resistors: DS18B20 4.7k pull-up; LED red 330 ohm (about 4 mA), green and blue 100 ohm (about 2 to 4 mA). Measure buzzer current at 3.3 V; above 12 mA, use the NPN transistor.

Mechanical: lidded 500 mL food box as the vapour bay with the MQ-135 facing down, a 10 mm taped side port for an IPA-dampened swab, two 3 mm vents; ESP32 outside the bay. FSR stack: rigid base, FSR, 10 mm foam puck, top plate, held by rubber bands or a binder clip for repeatable preload; the "cell" is an unpowered dummy; DS18B20 taped to the dummy.

### 4. Detection algorithm (v1, as researched)

1. Quiet window (90 s): Welford updates; baseline mu = m, var = M2/(n-1), floored at sigma_min squared.
2. z_i = (x_i - mu_i) / max(sigma_i, sigma_min,i).
3. Drift-limited adaptive baseline, only when |z_i| < 2 and state is NORMAL: mu += clamp(alpha*d, plus or minus Delta_i), var = (1 - alpha)(var + alpha*d squared), alpha = 0.01 (about 100 s memory).
4. Fusion S = sum of w_i * max(0, z_i), w = (0.45, 0.35, 0.20).
5. State machine: QUIET to NORMAL after the window; WARN at S >= 2.0 for 3 samples; ALARM at S >= 3.5 for 3 samples or z_gas > 3 and z_force > 3; back to NORMAL when S < 1.5 for 10 samples.

### 5 to 6. Firmware and simulation

The report included a single-file Arduino sketch, a dark single-file dashboard, a Wokwi `diagram.json` with potentiometers standing in for the MQ-135 and FSR, and a Python `sim_eval.py`. These were the starting point for the repository's `firmware/`, `simulation/wokwi/` and `simulation/python/`, which supersede them.

### 7. Benchmarks and evaluation protocol

Metrics: detection latency, event recall, false alarms per hour over at least three 2 h null runs, sample-level ROC/AUC, ablation (static gas, adaptive gas, fused, Isolation Forest), loop timing, RAM and flash, and local alarm versus network latency via 240 fps video. Trial sequence: 24 h burn-in, 15 min warm-up per power-on, 10 gas, 10 force and 10 combined trials in random order with at least 5 min between, plus breath, hand-heat and knock negative controls.

### 8. Setup and walkthrough (summary)

Arduino IDE 2.x with the Espressif board package (or PlatformIO); CP210x or CH340/CH9102 USB driver; eight libraries; flash; 24 h MQ-135 burn-in from a 5 V adapter; warm-up and FSR preload calibration; safe demo protocol (IPA swab, thumb press, both; never puncture, crush, overcharge or heat a real cell; keep IPA away from the hot heater). Troubleshooting table and viva rationale for each design decision.

### 9. Research paper outline (IEEE)

Abstract, Index Terms, Introduction, Related Work, System Architecture, Methodology (Welford, EW statistics, fusion, state machine), Implementation, Experimental Setup, Results (Table II [SIM], Table III [HW-TBD], Table IV [HW-TBD], literature context [LIT]), Discussion and Limitations, Conclusion, Future Work.

### 10. Critical review (abridged)

Overclaiming MQ-135 selectivity; IPA is not electrolyte; arbitrary fusion weights; adaptive baselines learning slow leaks; thumb pressure versus swelling; synopsis citation errors; heater heating the bay; no latency ground truth; a simulator tuned to win; network-dependent alarms; ignition risk. Each with a fix.

### 11. Execution plan

Five weeks, four members, from "sensors read on serial" to review.

## Recommendations

1. Fix the citation issues before review.
2. Start the 24 h MQ-135 burn-in now.
3. Present the result as fused versus static under drift, measured as false alarms per hour at equal recall.
4. If Rs 150 to 300 remains, add a humidity/temperature sensor.

## Caveats

Every hardware figure is a placeholder. [SIM] outputs depend on modelling assumptions. The ESP32 attenuation table came from the indexed page text (the fetched page was cut off). Vendor data (Honeywell via batterydesign.net) is not peer reviewed. Wokwi pin names should be checked in the editor.
