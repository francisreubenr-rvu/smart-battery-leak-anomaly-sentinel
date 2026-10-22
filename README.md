# Smart Battery Leak and Anomaly Sentinel

An ESP32 node that watches a small lithium-ion pack through three channels (VOC vapour with an
MQ-135, case swelling with an FSR-402, temperature with a DS18B20), learns each channel's normal
behaviour, fuses deviations into one anomaly score, and raises a local alarm that never waits
for the network.

RV University, School of Computer Science and Engineering, Internet of Things (CS2404), 2025-2026.
Guide: Dr. Sheela S.
Team: Francis Reuben R (1RUA25CSE0168), Avaneesh Rajesh Shetty (1RUA25CSE0096),
Mohammed Affan Khan (1RUA25CSE0265), Vivek Gowda BN (1RUA25CSE0530).

![Architecture](docs/figures/architecture.png)

## TL;DR

- **Firmware compiles** (Arduino-ESP32 core 3.3, PlatformIO): 14.8% RAM, 39.5% flash. A prebuilt
  image is in `firmware/prebuilt/`.
- **The detector is one header** shared by the firmware and a host test that proves it identical
  to the Python simulator on 108,000 samples.
- **Simulation [SIM]:** the fused adaptive detector (v2) detected 100% of gas, swelling and
  combined events with zero false alarms per hour under modelled drift; a static boot baseline
  (the usual hobby approach) spent 76% of a quiet run in alarm.
- **Simulation also broke our original design** (v1 deadlocked after its first alarm) and found
  two honest limits of v2: breath reaches WARN, and ramps slower than about 0.2 mV/s are learned
  as drift.
- **No hardware numbers yet.** Every figure is labelled [LIT], [SIM] or [HW-TBD]. The protocol and
  scripts to measure them are ready.
- **Claim:** drift-tolerant fused anomaly detection. **Not claimed:** electrolyte detection (the
  MQ-135 is not selective).

## Start here

| If you want to | Read |
|---|---|
| Understand the project and its claims | [docs/01_project_overview.md](docs/01_project_overview.md) |
| Build and run it | [docs/04_setup_and_walkthrough.md](docs/04_setup_and_walkthrough.md) |
| See the circuit and calculations | [docs/02_system_design.md](docs/02_system_design.md) |
| Understand the algorithm | [docs/03_algorithm.md](docs/03_algorithm.md) |
| See benchmark results | [docs/05_benchmarks_and_evals.md](docs/05_benchmarks_and_evals.md), [results/sim/results.md](results/sim/results.md) |
| Read the paper | [paper/paper.pdf](paper/paper.pdf) |
| Check the sources | [research/sources/README.md](research/sources/README.md), [references/](references/) |
| See how this was made | [process/PROCESS_LOG.md](process/PROCESS_LOG.md) |
| Prepare for the viva | [docs/09_cheat_sheet.md](docs/09_cheat_sheet.md), section 4.14 of the walkthrough |

## Repository layout

```
firmware/              ESP32 firmware (PlatformIO; sentinel/ also opens in Arduino IDE)
  sentinel/            sentinel.ino, detector.h, config.h, dashboard.h
  prebuilt/            merged binary, flash at 0x0
simulation/
  python/              scenarios, detector mirror, benchmark runner
  wokwi/               Wokwi circuit (potentiometers stand in for MQ-135 and FSR)
tests/                 C++/Python equivalence and unit tests
eval/                  hardware capture, analysis, noise-model fitting, trial template
results/
  sim/                 [SIM] benchmark tables, JSON and figures
  hw/                  [HW-TBD] filled by eval/analyze_run.py
  firmware_build.md    measured compile-time resources
docs/                  design, algorithm, setup, evaluation, BOM, review, plan, cheat sheet
  figures/             architecture, wiring, state machine (and the script that draws them)
paper/                 paper.tex, paper.pdf, figures
research/              literature review, synopsis claim audit, archived research report
  sources/             one document per cited source (S01 to S24)
references/            sources.py (single source of truth), BibTeX, IEEE and APA lists
process/               process log (paraphrased account of the work, AI-use disclosure)
assets/
  images/              synopsis pages, BOM estimate, shop slip, synopsis block diagram
  inputs/              original synopsis PDF and other inputs
```

## Quick commands

```bash
# firmware
cd firmware && pio run -e esp32dev -t upload && pio device monitor -b 115200

# tests (needs g++)
python -m pytest tests -q

# simulation benchmark
cd simulation/python && python run_benchmarks.py --seeds 20 --hours 2 --out ../../results/sim

# hardware evaluation
python eval/capture_serial.py --port COM5 --out eval/runs/events_1.jsonl
python eval/analyze_run.py eval/runs/*.jsonl --out results/hw/report.md

# references and per-source documents
python references/build_references.py
```

## Safety

Never puncture, crush, short, overcharge or heat a real cell. The demo uses an IPA-dampened swab,
a thumb press and a warm hand as surrogates. Keep IPA away from the MQ-135 heater.

## Academic integrity

This repository was produced with AI assistance at the team's direction; see
[process/PROCESS_LOG.md](process/PROCESS_LOG.md), section 17.
