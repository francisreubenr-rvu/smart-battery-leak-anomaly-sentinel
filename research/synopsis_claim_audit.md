# Synopsis claim audit

Every factual claim in the submitted synopsis (`assets/inputs/IoT_Team4_ProjectSynopsis_...pdf`)
that cites outside work, checked against the source. Use the "Corrected wording" column in the
paper and in any revised synopsis.

| # | Synopsis claim (paraphrased) | Verdict | Source | Corrected wording |
|---|---|---|---|---|
| 1 | A 2020 ScienceDirect paper used a MOF film to detect dimethyl carbonate from leaked electrolyte at 50 ppb and caught a commercial cell a few hours before its voltage moved. | **Supported, reword venue** | [S01] Lu et al., *Matter* 3(3), 2020 | "Lu et al. [1] detected DMC vapour at 50 ppb with an ionically conductive MOF sensor and flagged a leaking cell while its voltage stayed near that of a pristine cell for several hours." Venue is *Matter* (Cell Press); ScienceDirect is only the host. |
| 2 | A 2025 ACS Applied Materials paper on COF sensors says portable electronics and EVs still do not ship any cheap embeddable detector for carbonate vapours. | **Partly supported, misattributed** | [S02] Zhao et al., *ACS AMI* 17(6), 2025; [S01] | The COF paper is real and targets ethylene carbonate. The "urgent but lacking" statement is verifiable in [S01]. Write: "Selective carbonate sensors remain research devices [1], [2]; the need is described as urgent but lacking [1]." |
| 3 | A 2024-25 swelling sensor study reported detection about 1,357 s (about 22 min) before runaway. | **Supported, add context** | [S03] Bang et al., *eTransportation* 24, 2025 | "A piezoresistive sponge sensor detected module-level thermal runaway 1,357 s before explosion in an overcharge test [3]." Make clear it is a module and a purpose-built sensor. |
| 4 | Patent WO2021001108 A1 puts a thin-film FSR against a traction cell for the same mechanical reason. | **Incorrect** | [S04] IEE S.A., WO2021001108A1 | "An FSR has been patented as a pressure sensor that detects thermal runaway from vent-gas pressure inside a traction battery housing [4]." It does not sense cell swelling. |
| 5 | Isolation Forest on MicroPython was shown in a 2023 MDPI Sensors paper at about 80 KB RAM and under 16 ms on ESP32. | **Supported** | [S05] Antonini et al., *Sensors* 23(4), 2023 | Keep, with: "50 trees, under 16 ms, 80 KB RAM, on an ESP32 running MicroPython, trained on device [5]." |
| 6 | Typical student MQ projects store one clean-air ADC value at boot. | **Supported by observation; now quantified** | Tutorials named in the synopsis; `results/sim/` | Keep as an observation; add the [SIM] result that a static boot baseline spends 76% of a quiet 2 h run in WARN or worse under modelled drift. |
| 7 | The 60 to 120 s boot window "treats it as quiet air". | **Design choice** | n/a | Implemented as 90 samples. Add: the MQ-135 also needs a 24 h first-use preheat [S10] and a warm-up after each cold start, so re-baseline after warm-up. |
| 8 | "Parts listed come to about Rs 1,746, inside the Rs 1,150 to 2,200 range." | **Superseded** | Shop slip | Actual: billed Rs 1,935, paid Rs 1,715 after a Rs 220 discount (doc 06). |

Also corrected in passing: the synopsis says "before the waiver" in the demo rehearsal sentence
(likely "before the review"), and the expected-outcome paragraph says "Isolation, forest" (one
term: Isolation Forest).
