# 1. Project overview

**Smart Battery Leak and Anomaly Sentinel**
RV University, School of Computer Science and Engineering, Internet of Things (CS2404), 2025-2026
Guide: Dr. Sheela S, Assistant Professor, School of CSE

| Member | USN |
|---|---|
| Francis Reuben R | 1RUA25CSE0168 |
| Avaneesh Rajesh Shetty | 1RUA25CSE0096 |
| Mohammed Affan Khan | 1RUA25CSE0265 |
| Vivek Gowda BN | 1RUA25CSE0530 |

## 1.1 Problem

Small lithium-ion packs (coin cells, 18650s, LiPo pouches, power banks) can vent electrolyte
vapour and swell before their voltage changes or they go into thermal runaway. Research
sensors can detect carbonate electrolyte vapour at parts-per-billion levels and catch a leaking
cell hours before its voltage moves [S01], and swelling sensors have flagged runaway about 22
minutes ahead at module level [S03]. Commercial early-warning products, however, target
electric-vehicle packs, grid storage and factory leak testers, and the selective sensors they
rely on are not cheap modules [S01], [S02], [S08].

## 1.2 What we build

An ESP32 node that watches three signals around a small pack:

| Channel | Sensor | What it stands for | Pin |
|---|---|---|---|
| Gas | MQ-135 metal-oxide module | volatile organic vapour in a small closed bay around the cell | GPIO34 (ADC1) via 15k/10k divider |
| Swelling | FSR-402 force-sensing resistor | outward pressure of the case on a preloaded plate | GPIO35 (ADC1) via 10k divider |
| Temperature | DS18B20 probe | whether a gas or force spike came with heat | GPIO4 (1-Wire) |

The firmware learns each channel's normal behaviour, converts every sample into a z-score,
fuses the three into one anomaly score, and drives a buzzer and RGB LED directly from GPIO.
A dashboard on the board's own Wi-Fi access point, an OLED, a flash event log and optional
MQTT are observers only: the alarm never waits for the network.

## 1.3 What is new compared with typical student builds

The common ESP32 plus MQ-sensor tutorial stores one clean-air reading at boot and compares
against it forever. Under normal sensor drift that baseline goes stale and the alarm either
never clears or has to be set so high it misses real events. This project adds:

1. **A mechanical (swelling) channel**, the signal hobby builds rarely include, motivated by
   [S03], [S18], [S24].
2. **An adaptive, drift-limited baseline per channel** with a freeze-and-slow-relearn rule, so
   benign drift is tracked but an anomaly is not quietly learned as normal.
3. **One-sided weighted fusion with a co-occurrence rule**, so gas and swelling together alarm
   even when neither is extreme alone.
4. **A network-independent alarm path** and an operator acknowledge / re-baseline button.
5. **A reproducible evaluation**: a simulator whose detector is proven numerically identical
   to the firmware's (`tests/test_equivalence.py`), an ablation against the hobby baseline,
   and a hardware protocol with analysis scripts.

## 1.4 What we claim, and what we do not

| We claim | We do not claim |
|---|---|
| The node detects anomalies (rises) in VOC, force and temperature relative to a learned baseline, locally and without a network. | That it detects or identifies electrolyte. The MQ-135 is not selective; its datasheet lists alcohols, ammonia, smoke and others, not carbonates [S10]. |
| In simulation under stated assumptions, fused adaptive detection keeps detection high while false alarms under drift fall to zero, unlike a static boot baseline (see `results/sim/`). | Any hardware performance number before the team runs `docs/05_benchmarks_and_evals.md`. All hardware figures are [HW-TBD]. |
| Swelling and gas are sensible early indicators according to the literature [S01], [S03], [S06], [S08]. | That a hobby FSR reproduces the 22 minute lead time of a purpose-built sensor [S03]. |

Every number in this repository carries one of three labels: **[LIT]** taken from a cited
source, **[SIM]** produced by code in `simulation/`, **[HW-TBD]** to be measured on the
team's hardware. Nothing else.

## 1.5 Safety rule

No real cell is ever punctured, crushed, overcharged or heated. Isopropyl alcohol on a swab
stands in for "a VOC appears"; a thumb press or calibration weight stands in for swelling; a
hand near the probe stands in for heat. Electrolyte vapour is flammable [S09] and the MQ-135
heater runs hot, so IPA is only ever a damp swab, never a pour.
