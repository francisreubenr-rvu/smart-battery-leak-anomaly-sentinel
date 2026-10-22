# 8. Execution plan

Status as of 22 October 2026: design, firmware, simulation, tests, evaluation tooling and the
paper draft exist in this repository. The remaining work is hardware.

## 8.1 Done

| Item | Evidence |
|---|---|
| Firmware compiles for all three configurations | `results/firmware_build.md` |
| Detector proven identical in C++ and Python | `tests/test_equivalence.py` (7 tests pass) |
| Simulation benchmark, 20 seeds, 6 detectors, 7 scenario families | `results/sim/` |
| Two design bugs found and fixed in simulation (v1 deadlock, variance inflation) | `docs/03_algorithm.md`, `process/PROCESS_LOG.md` |
| Hardware protocol, capture and analysis scripts | `eval/` |
| Paper draft with [HW-TBD] tables | `paper/` |

## 8.2 Remaining work, by week

| Week | Francis Reuben R | Avaneesh Rajesh Shetty | Mohammed Affan Khan | Vivek Gowda BN | Milestone |
|---|---|---|---|---|---|
| 1 | Start 24 h burn-in; review paper sections I to IV | Wire breadboard per `docs/figures/wiring.png`; multimeter checks | Flash firmware; confirm serial JSON and dashboard | Run Wokwi project; fix any pin-name issues | All three channels read sensibly |
| 2 | Build vapour bay and FSR plate | 3 x 2 h null runs | Run `fit_noise_model.py`; refit simulator; re-run benchmark | First 10 gas trials | Hardware noise model in the simulator |
| 3 | 10 force and 10 combined trials | Controls (breath, knock, hand heat) | Latency videos (240 fps) | `analyze_run.py`; fill `results/hw/` | All [HW-TBD] filled |
| 4 | Paper results and discussion | Demo rehearsal x2 | Code freeze, tag a release | Slides and viva Q and A | Review |

The order of work matters only in one place: the burn-in must start first, because every
hardware number depends on a settled MQ-135.

## 8.3 Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-10-22 | Arduino C++ over MicroPython | Compiled, equivalence-testable core; mature libraries |
| 2026-10-22 | Analog inputs on GPIO34/35 | ADC2 unusable with Wi-Fi [S17] |
| 2026-10-22 | Adopt detector v2, keep v1 as ablation | v1 deadlocked in simulation |
| 2026-10-22 | `huge_app.csv` partition | Default partition 94.7% full |
| 2026-10-22 | Report breath as a limitation | Simulation shows MOX cannot reject it without humidity data |
