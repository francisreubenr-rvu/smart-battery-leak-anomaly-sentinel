# 5. Benchmarks and evaluations

Three kinds of evidence appear in this project, and they are never mixed:

| Label | Meaning | Where |
|---|---|---|
| [LIT] | Reported by a cited source | `references/`, `research/sources/` |
| [SIM] | Produced by the simulator in this repository under stated assumptions | `results/sim/` |
| [HW-TBD] | To be measured on the team's hardware with the protocol in 5.6 | `results/hw/` (empty until measured) |
| (measured) | Compile-time facts from building the firmware | `results/firmware_build.md` |

## 5.1 Questions the evaluation answers

1. Does the fused adaptive detector catch gas, swelling and combined events, and how fast?
2. How many false alarms does it raise under realistic drift with nothing happening?
3. Does it stay quiet for common confounders (breath, a knock, a warm hand)?
4. What does it do when the environment shifts permanently (a humidity step)?
5. How slow a rise can it see before the adaptive baseline absorbs it?
6. How much do the fusion weights matter?
7. Is any of this better than the typical hobby approach (one boot baseline on the gas sensor)?

## 5.2 Detectors compared (ablation)

| ID | Description | What it isolates |
|---|---|---|
| `static_gas` | One boot baseline, gas channel only, 3-sigma trip | The common tutorial approach |
| `adaptive_gas` | v2 adaptive baseline, gas only | Value of the extra channels |
| `fused_static` | Fusion of all three, baseline never adapts | Value of adaptation |
| `fused_v1` | Fused adaptive, synopsis specification (`Params::v1()`) | The original design |
| `fused` | Fused adaptive v2, shipped firmware defaults | Proposed design |
| `iforest` | Isolation Forest, 50 trees as in [S05], trained once on the first 600 s, never retrained; 99.5th-percentile threshold; same debounce | A learned detector without retraining |

All rule-based detectors run the same Python class, which is proven identical to the firmware's
`detector.h` by `tests/test_equivalence.py`.

## 5.3 Scenarios and model assumptions

Synthetic traces come from `simulation/python/scenarios.py`. Each assumption is a modelling
choice chosen to reproduce a behaviour reported in the literature or datasheets; none is a
measured value from our hardware yet.

| Assumption | Value | Grounding |
|---|---|---|
| Gas baseline at the pin | 600 mV | Assumption after the 0.4 divider; [HW-TBD] |
| Gas drift | 40 mV/h (indoor), 80 mV/h (humid) | MOX drift with ambient conditions [S11], [S12]; magnitude assumed |
| Humidity coupling on gas | +/-9 mV, 40 min period (indoor); +/-30 mV, 20 min plus air gusts (humid) | Humidity shifts MOX baseline [S10], [S11] |
| ADC noise after 16x averaging | 6 mV (gas), 5 mV (force) | Assumption; [HW-TBD] via `eval/fit_noise_model.py` |
| FSR creep | 2% per time decade of the preload | Under 5% per decade [S19] |
| Temperature | 27 C +/-0.3 C slow swing, quantised to 0.125 C | DS18B20 11-bit LSB [S20] |
| IPA puff | +300 to 600 mV, 20 s rise, 60 s hold, 120 s clearance | Assumption for a vented bay |
| Swelling surrogate | +150 to 300 mV ramp over 300 s, hold 120 s, release | Assumption for a slow press |
| Combined event | puff + ramp + 1 to 2 C warming | Assumption |
| Breath | +60 mV gas (8 s rise, 40 s clear), +0.2 C | Assumption: MOX responds to humidity and VOCs in breath |
| Knock | +300 mV force for 2 samples | Assumption |
| Hand heat | +2 C temperature only | Assumption |

Every scenario runs 20 seeds of 2 hours (slow-leak runs: 1.5 hours). An event counts as
detected if the detector was in NORMAL just before it began ("armed") and reached ALARM (or
WARN, for the WARN metric) within 420 s. A detector already alarming for another reason gets
no credit; this is why "armed at onset" is reported.

## 5.4 Results [SIM]

Full tables: `results/sim/results.md` (machine-readable: `results/sim/results.json`).

### Events and null runs, indoor regime

| Detector | Armed | Recall ALARM | gas / force / both | Median latency, s (gas / force / both) | False ALARM per h | Time in WARN or ALARM (null) | ROC AUC |
|---|---|---|---|---|---|---|---|
| Static gas-only | 22% | 19% | 48% / 10% / 0% | 3 / 286 / n/a | 0.51 | 76% | 0.736 |
| Adaptive gas-only | 100% | 67% | 100% / 0% / 100% | 4 / n/a / 3 | 0.00 | 0% | 0.690 |
| Fused, static baseline | 10% | 10% | 30% / 0% / 0% | 3 / n/a / n/a | 0.51 | 87% | 0.908 |
| Fused v1 (synopsis) | 41% | 41% | 68% / 28% / 28% | 4 / 82 / 4 | 0.00 | 0% | 0.897 |
| **Fused v2 (proposed)** | **100%** | **100%** | **100% / 100% / 100%** | **4 / 104 / 4** | **0.00** | **0%** | **0.929** |
| Isolation Forest | 43% | 32% | 38% / 10% / 50% | 9 / 200 / 8 | 1.83 | 88% | 0.600 |

Humid regime (stronger drift, larger humidity swings): v2 again 100% armed and 100% recall,
median latency 5 / 103 / 5 s, 0.00 false alarms per hour; adaptive gas-only rises to 1.95 false
WARN per hour; Isolation Forest to 2.89 false alarms per hour.

![Example run](../results/sim/fig_traces_events.png)

Reading the table:

- The static detectors raise only about one false alarm onset per 2 h run, but then **stay**
  alarmed: 76% to 88% of a quiet run is spent in WARN or ALARM. "False alarms per hour" alone
  flatters them; the time column is the honest one.
- v1 detects whatever it is armed for, but after its first alarm it deadlocks (section 3.6), so
  it is armed for only 41% of events.
- Swelling events are slower to confirm (about 104 s median) because the surrogate is a 300 s
  ramp; gas and combined events alarm in about 4 s.

![v1 deadlock](../results/sim/fig_v1_deadlock.png)

### Negative controls (should not alarm): armed / reached ALARM / reached WARN

| Detector | Breath | Knock | Hand heat |
|---|---|---|---|
| Fused v1 | 80% / 55% / 80% | 72% / 0% / 0% | 72% / 72% / 72% |
| **Fused v2** | **100% / 12% / 100%** | **100% / 0% / 0%** | **100% / 0% / 0%** |

v2 rejects knocks and warm hands completely, but **breath reaches WARN every time and ALARM 12%
of the time.** That is a genuine limitation of a non-selective MOX sensor (breath carries
humidity and VOCs) and it should be shown, not hidden, at review.

### Persistent humidity step on the gas channel

| Step | Detector | Reached ALARM | Still alarmed in the last 10 min (latched) | Seconds in WARN or ALARM |
|---|---|---|---|---|
| 40 mV | v1 | 100% | 100% | 5,909 |
| 40 mV | **v2** | 0% | 0% | 166 |
| 70 mV | v1 | 100% | 100% | 5,970 |
| 70 mV | **v2** | 100% | 0% | 647 |
| 120 mV | v1 | 100% | 100% | 5,984 |
| 120 mV | **v2** | 100% | 0% | 972 |

v2 alarms on a large unexplained shift, then relearns it in roughly 11 to 16 minutes; the
firmware latch keeps the LED and OLED showing that an alarm happened until someone checks.

![Humidity step](../results/sim/fig_humidity_step.png)

### Slow leak (gas ramp) sweep: detection among armed runs, median latency

| Ramp at the pin | 0.02 | 0.05 | 0.1 | 0.2 | 0.5 | 1.0 mV/s |
|---|---|---|---|---|---|---|
| Fused v2 | 0% | 0% | 0% | 25%, 439 s | 100%, 82 s | 100%, 42 s |
| Fused v1 | 0% | 0% | 0% | 60%, 286 s | 100%, 75 s | 100%, 38 s |

Ramps slower than about 0.2 mV/s are absorbed as drift. Section 3.7 derives why. (Static
detectors appear to "detect" slow ramps, but only because they are already drifting into alarm;
their armed rate is 55% to 80%.)

### Fusion weight sensitivity (v2, indoor)

| Weights (gas, force, temp) | Recall ALARM | Median latency, s | False ALARM per h |
|---|---|---|---|
| 0.45, 0.35, 0.20 (default) | 100% | 5 | 0.00 |
| 0.34, 0.33, 0.33 | 100% | 6 | 0.00 |
| 0.50, 0.50, 0.00 | 100% | 4 | 0.00 |
| 0.60, 0.30, 0.10 | 100% | 4 | 0.00 |
| 0.30, 0.60, 0.10 | 100% | 7 | 0.00 |

The outcome is insensitive to the weights in this range. The reviewer objection "the weights are
arbitrary" is answered by showing they barely matter here, not by pretending they were optimised.

![ROC](../results/sim/fig_roc.png)

### Compute cost

The Python detector step costs about 5 us on the simulation host. That says nothing about the
ESP32; the firmware measures its own read time (`ur`) and detector time (`ud`) every second
[HW-TBD].

## 5.5 Threats to validity

1. The scenarios are models. Their noise, drift and event shapes are assumptions until replaced
   by fits from the team's own null run (`eval/fit_noise_model.py`).
2. The simulator and the detector were written by the same people. The seeds and code are
   public in this repository so anyone can change an assumption and re-run.
3. IPA, a thumb and a hand are surrogates for electrolyte vapour, swelling and heat.
4. The Isolation Forest baseline is deliberately simple (no retraining). A periodically
   retrained forest, as in [S05], would likely do better.
5. 20 seeds per scenario: percentages move in steps of 5 points for 20 events, and of
   about 2.5 points where 40 events are pooled.

## 5.6 Hardware evaluation protocol [HW-TBD]

Run after the 24 h burn-in, with the firmware from this repository.

| Block | Runs | Procedure | Output |
|---|---|---|---|
| Null | 3 x 2 h | Nothing done; door, fan and people as normal | false alarms per hour, time in WARN or ALARM, noise and drift fit |
| Gas | 10 | IPA swab at the port for 5 s | recall, latency |
| Force | 10 | Thumb press 20 s, or 500 g weight placed and removed | recall, latency |
| Both | 10 | Swab + press + hand on probe | recall, latency |
| Controls | 5 each | Breath at 30 cm; knuckle knock; hand near probe 60 s | trigger rate (should be low) |
| Humidity step | 2 | Switch a fan or AC on and leave it | alarm, recovery time |
| Latency | 10 | 240 fps phone video showing the stimulus, the buzzer, and the dashboard | local alarm latency versus dashboard latency |
| Resources | all runs | `ur`, `ud`, `heap` fields | loop timing, minimum free heap |

Randomise the order of event trials, wait at least 5 minutes between them, mark each start with
the dashboard button or `capture_serial.py`, and log ambient conditions in
`eval/hw_trials_template.csv`. Then:

```bash
python eval/analyze_run.py eval/runs/*.jsonl --out results/hw/report.md
```

Paste the resulting tables into Table III and IV of the paper, replacing the [HW-TBD] rows.
Do not edit numbers by hand.
