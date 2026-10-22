# Process log

| | |
|---|---|
| Project | Smart Battery Leak and Anomaly Sentinel (RV University, CS2404, 2025-2026) |
| Prepared for | Francis Reuben R and team |
| Covers | The working session of 22 October 2026 (IST), from the first request to this repository |

This document records, in paraphrase, everything that was done to produce this repository: the
inputs, each request, the research, the design decisions, the bugs found and how they were
fixed, the results, and the tooling. It is written so that a reviewer can see how each
artefact came to exist and which parts were produced with AI assistance.

---

## 0. Summary

| Item | Outcome |
|---|---|
| Inputs | Project synopsis PDF, the synopsis BOM table image, a photo of the shop estimate slip, and an unrelated search-results text file |
| Research | One research pass (literature + claim checking), then Crossref verification of every DOI; 24 sources cited, 4 excluded as unverifiable |
| Synopsis audit | 8 claims checked: 1 incorrect (patent), 1 misattributed (the "lacking" quote), others supported with rewording |
| Firmware | Compiles for 3 configurations; 14.8% RAM, 39.5% flash (default build) |
| Verification | C++ detector and Python mirror proven identical on 108,000 samples (7 tests pass) |
| Simulation | 6 detectors x 7 scenario families x 20 seeds; results in `results/sim/` |
| Bugs found by simulation | 3 (v1 deadlock, temperature-only alarms, variance inflation), all fixed |
| Paper | 5-page IEEE-style PDF with real [SIM] numbers and empty [HW-TBD] tables |
| Hardware results | None yet, by design; protocol and scripts ready |

---

## 1. Inputs received

1. **Synopsis PDF** (in `assets/inputs/`, its pages rendered as images in `assets/images/`). It describes an ESP32 box with an MQ gas
   sensor, an FSR for swelling and a DS18B20, rolling mean and standard deviation per channel,
   z-score fusion, local buzzer and LED, a local dashboard, an event log, an optional Isolation
   Forest, and a safe demo with isopropyl alcohol and thumb pressure. It cites a 2020 MOF paper,
   a 2025 COF paper, a 2024-25 swelling study, a patent and a 2023 TinyML paper.
2. **BOM estimate image** (`assets/images/bom_estimate_from_synopsis.jpeg`): eight lines
   totalling Rs 1,746 with 18% GST.
3. **Shop estimate slip photo** (`assets/images/shop_bill_polyman_estimate.jpeg`): the parts
   actually bought in Bengaluru, Rs 1,935 billed, Rs 220 discount, Rs 1,715 paid.
4. **A text file of search results on semantic communication for image transmission**
   (archived in `assets/inputs/`). It is unrelated to this
   project. It was identified as unrelated at the start and not used for anything; it is
   archived only because the brief asked for all material.

## 2. First request and how it was interpreted

Francis asked for the complete IoT project: design, simulations, complete code, setup
instructions and a walkthrough, benchmarks and evaluations, and a research paper with
citations. He also listed a set of working methods by name (deep research, brainstorming,
canvas design, frontend design taste, publishing pages, Google Workspace, Workers best
practices, impeccable design, roast loop, learn, executing plans, subagent-driven development).

These were interpreted as working styles rather than literal deliverables:

| Named method | How it was applied in this project |
|---|---|
| Deep research | A dedicated research pass over many sources, then independent metadata verification |
| Brainstorming | Design options weighed before coding (Arduino C++ vs MicroPython, fusion rule, partition, alarm architecture) |
| Canvas design / design taste / impeccable | Design diagrams (`docs/figures/`), a restrained dark dashboard with no external dependencies, and a validated categorical colour palette for charts |
| Roast loop | Two adversarial reviews: one on the design, one on the running system after simulation (`docs/07_critical_review.md`) |
| Executing plans / subagent-driven development | Work split into tracked tasks (firmware, simulation, docs, paper, publishing, verification) |
| Learn | The viva walkthrough and the algorithm derivations are written to teach the reasoning, not just state it |
| Publish pages, Google Workspace, Workers | Not used: the deliverable is a private repository, so nothing was published publicly or to Google Workspace, and no Cloudflare Worker is part of the design |

Stated defaults at the start: Arduino C++ firmware, a Wokwi project plus a Python simulator,
and an IEEE-format paper.

## 3. Research pass

A research agent was launched with the full brief: the synopsis summary, the purchased parts,
the claims to verify, and nine topics (electrolyte composition, gas early warning, swelling
sensing, MQ-135 behaviour, online statistics, TinyML on ESP32, ESP32 ADC limits, FSR behaviour,
DS18B20 behaviour). It was told to label every number as literature, simulation or
to-be-measured and never to invent citations.

Its report is archived in `research/deep_research_report_2026-10-22.md`. Its main conclusions:

1. The project is buildable with the parts already bought, provided the MQ-135 output is
   divided down before reaching an ADC1 pin.
2. The honest claim is "drift-tolerant fused anomaly detection", not "electrolyte detection",
   because the MQ-135 is not selective for carbonates.
3. Of the synopsis citations: the 50 ppb DMC result and the 1,357 s swelling lead time are
   supported; the "cheap detectors are lacking" wording belongs to the 2020 MOF paper, not the
   2025 COF paper; the patent describes an FSR sensing housing pressure from vent gas, not cell
   swelling; the Isolation Forest figures are correct and the platform is an ESP32 running
   MicroPython.
4. Two hard firmware rules: analog inputs only on ADC1 (Wi-Fi owns ADC2), and the 11 dB input
   ceiling of about 2450 mV sets the divider ratio.
5. Start the 24 hour MQ-135 burn-in immediately; add a humidity sensor if budget allows.

## 4. Second request

Francis then asked for a private GitHub repository containing all files and research material,
separate documents citing each source, a paraphrased account of the whole process (this
document), and all images.

## 5. Verifying the research

Before writing any reference list, every DOI from the research report was resolved against the
Crossref API to confirm the exact title, author list, venue, volume, issue, pages and year.
This corrected several details that the research report had abbreviated (full author lists for
Lu et al., Zhao et al., Bang et al., Gu et al., Abdullah et al., Torres-Castro et al.; the
Hildebrand paper's volume and issue). Three additional sources were fetched directly: Tony
Finch's note on incremental weighted variance (the exact update formula used in the firmware),
the Cai et al. force-and-gas arXiv paper (closest precedent for gas plus force fusion), and the
Pololu FSR page (to confirm the "only qualitative results" statement).

Four items from the research pass could not be verified (publisher pages blocked automated
access, or vendor data without a retained link). They were excluded from the paper and listed
in `research/sources/README.md`.

All references are generated from one file, `references/sources.py`, by
`references/build_references.py`, which writes the BibTeX, the IEEE and APA lists, and one
document per source in `research/sources/`.

## 6. Repository and inputs

A Git repository was initialised. The synopsis PDF, both images and the unrelated text file
were copied in; the synopsis pages were rendered to PNG and its embedded block diagram and logo
were extracted as images.

## 7. Firmware

The firmware was split into four files so that the detection logic could be tested on its own:

- `detector.h`: the detector as a portable C++ class with no Arduino dependency.
- `config.h`: pins, flags, network and logging constants.
- `dashboard.h`: a single-file dark dashboard served from flash with no CDN, so it works on the
  board's own access point with no internet, live over Server-Sent Events.
- `sentinel.ino`: setup and the loop. The loop services the button and alarm outputs first,
  then samples once per second, runs the detector, re-drives the outputs, and only then talks
  to the OLED, log, dashboard and MQTT.

Additional robustness was added beyond the research draft: rejection of the DS18B20's 85 C
power-on value and -127 C disconnected value, fault flags for a saturated gas input and a
missing probe, log rotation, a `/mark` endpoint and serial command for evaluation ground truth,
and per-sample timing and heap telemetry.

A PlatformIO toolchain was installed and the firmware compiled. The first build succeeded but
used 94.7% of the default 1.25 MB application partition, so the project switched to the
`huge_app` partition (39.5%). Three build variants (default, MQTT, offline for Wokwi) all
compile. A merged binary was produced so the board can be flashed without a toolchain.

## 8. Equivalence testing

A small host program compiles the same `detector.h` for a desktop CPU and runs it on CSV input.
A Python class mirrors it operation for operation. A pytest suite feeds every simulation
scenario through both and requires identical states and scores within 1e-9, plus unit tests for
the quiet window, alarm and recovery, the co-occurrence rule, slow relearning, the original v1
behaviour and re-baselining. This is what allows the simulation results to be read as results
about the firmware's algorithm.

## 9. Simulation finds a deadlock in the original design (v1 to v2)

The simulator (`simulation/python/scenarios.py`) generates synthetic traces with drift, humidity
coupling, noise, sensor creep and quantisation, plus gas puffs, swelling ramps, combined
events, controls, humidity steps and slow leaks. Every assumption is listed in
`docs/05_benchmarks_and_evals.md` with its grounding.

The first benchmark showed two problems in the synopsis design:

1. **Deadlock.** After the first alarm the system never returned to normal: in alarm every
   baseline froze, and the tail of the event plus ordinary drift kept the score above the clear
   level indefinitely. In one run the system spent 92% of two hours in ALARM.
2. **Temperature alone could alarm.** The temperature noise floor (0.07 C) was far below the
   sensor's own accuracy, so a warm hand produced a z-score of about 28.

A metric problem was also caught here: latency was reading as 0 s because detectors that were
already alarming got credit for "detecting" the next event. The scoring was changed so an event
only counts if the detector was in NORMAL just before it ("armed").

The fix (v2): freeze baselines per channel instead of globally, let anomalous channels relearn
slowly, set the temperature floor to the DS18B20 accuracy (0.5 C), and add an operator
re-baseline and an alarm latch in the firmware. The original behaviour was kept as
`Params::v1()` so it could be compared.

## 10. Simulation finds a second bug in v2's first draft

The first v2 draft stopped detecting swelling events entirely. The cause: when an anomalous
channel relearned slowly, its deviations were also fed into its variance, which inflated sigma
and shrank the z-score of the very anomaly being tracked. The fix was to update the variance
only while a channel is quiet. After this fix v2 detected 100% of events with no false alarms
under drift in simulation.

## 11. Full benchmark

The benchmark was run with 20 seeds per scenario and 2 hour runs for six detectors: static
gas-only (the hobby approach), adaptive gas-only, fused with a static baseline, fused v1, fused
v2 and an Isolation Forest. Main [SIM] results (indoor):

| Detector | Armed | Recall | False alarms per hour | Time in alarm, quiet run | AUC |
|---|---|---|---|---|---|
| Static gas-only | 22% | 19% | 0.51 | 76% | 0.736 |
| Fused v1 | 41% | 41% | 0.00 | 0% | 0.897 |
| Fused v2 | 100% | 100% | 0.00 | 0% | 0.929 |
| Isolation Forest | 43% | 32% | 1.83 | 88% | 0.600 |

The benchmark also showed two limitations of v2 that are reported rather than hidden: breath
always reaches WARN (and ALARM in 12% of runs), and gas ramps slower than about 0.2 mV/s are
absorbed as drift. The second was then explained analytically (`docs/03_algorithm.md` section
3.7): under a steady ramp the exponentially weighted variance grows to match the lag, so the
steady-state z-score tends to about 1, and detection depends on the onset transient. Five
different fusion weight vectors gave the same results, which answers the "arbitrary weights"
objection with data.

## 12. Diagrams and figures

Architecture, wiring and state-machine diagrams were drawn programmatically
(`docs/figures/make_diagrams.py`) and checked visually; three layout issues (overflowing text,
an arrow crossing a box, a label over a wire) were fixed. Result figures use a colour-blind
validated categorical palette and are produced by the benchmark script.

## 13. Evaluation tooling for hardware

Scripts were written to capture the board's JSON stream with typed event marks
(`eval/capture_serial.py`), compute the same metrics as the simulator from hardware captures
(`eval/analyze_run.py`), and fit the simulator's noise and drift from a hardware null run
(`eval/fit_noise_model.py`). They were smoke-tested on a throwaway simulated capture in a
scratch folder; that test data is not in the repository, and `results/hw/` is empty until the
team measures.

## 14. Documentation

Nine documents in `docs/` cover the overview and claims, system design and calculations, the
algorithm with derivations, setup and walkthrough (with a viva question table), benchmarks,
bill of materials and variance, the critical review, the execution plan, and a cheat sheet.
`research/` holds the literature review, the synopsis claim audit, the archived research report
and the per-source documents.

## 15. Paper

The paper was written in LaTeX and compiled to PDF. The official IEEE class was not installed
in the build environment, so it uses a two-column article layout with Times and the standard
IEEE bibliography style; switching to the official class is a one-line change. All results in
it are [SIM] or [LIT]; the two hardware tables are present with every cell marked "pending".
Its acknowledgment discloses the use of AI assistance.

## 16. Publishing

The repository was committed locally and packaged as a zip with its full history. This
session's GitHub access could not create a new repository (only repository-scoped calls are
allowed) and the browser route was unavailable, so the empty private repository
`francisreubenr-rvu/smart-battery-leak-anomaly-sentinel` is created by Francis on github.com
and the commit is then pushed to it.

## 17. AI-use disclosure (for academic integrity)

This repository was produced with substantial assistance from Anthropic's Claude, working at
Francis Reuben R's direction. In particular:

- The literature search, claim checking and source summaries were performed by an AI research
  agent and then verified against Crossref and the original pages, as recorded per source.
- The firmware, simulator, tests, evaluation scripts, diagrams, documentation and paper draft
  were generated by the AI and then compiled, executed and checked in the session (build logs,
  test runs and benchmark outputs are in `results/`).
- No measured hardware data exists yet; no number in this repository is presented as a
  hardware measurement.

The team should review, understand and be able to defend every part before submission, and
should follow the course's policy on disclosing AI assistance.

## 18. Open items for the team

1. Start the 24 hour MQ-135 burn-in.
2. Build the circuit and bay; run the hardware protocol; fill `results/hw/` and the paper's
   hardware tables.
3. Refit the simulator's noise model from a hardware null run and re-run the benchmark.
4. Consider a humidity sensor (breath and humidity are the main confounders).
5. Add teammates as collaborators on the private repository.
