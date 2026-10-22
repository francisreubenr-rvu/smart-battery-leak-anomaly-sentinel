# 7. Critical review ("roast") and fixes

Two adversarial passes were made: one on the original design (before any code ran), one on the
implemented system after simulation. Each finding is listed with its status.

## 7.1 Findings against the design and the synopsis

| # | Attack a reviewer will make | Status and fix |
|---|---|---|
| 1 | "The MQ-135 cannot detect dimethyl carbonate. The title overclaims." | **Accepted.** Gas is described as a VOC anomaly channel everywhere; the datasheet's target gases are cited [S10]. |
| 2 | "IPA is not electrolyte." | **Accepted.** IPA stands for the event class "a VOC appears", stated in every protocol. |
| 3 | "The fusion weights are arbitrary." | **Answered with data.** Five weight sets give the same recall and zero false alarms in [SIM] (doc 05). |
| 4 | "An adaptive baseline will learn a slow leak." | **Confirmed, quantified.** Ramps slower than about 0.2 mV/s at the pin are absorbed in [SIM]; section 3.7 derives why. CUSUM is listed as future work. |
| 5 | "Thumb pressure is not swelling." | **Accepted.** Protocol adds calibration weights and a slow ramp; the claim is relative force only [S22]. |
| 6 | "The synopsis citations are wrong." | **Fixed.** Patent described correctly, the "lacking" quote attributed to [S01], ESP32 platform of [S05] confirmed. See `research/synopsis_claim_audit.md`. |
| 7 | "The heater warms the bay and confounds temperature." | **Mitigated.** Probe sits on the dummy cell away from the MQ-135; v2 raises the temperature floor to 0.5 C so heat alone cannot alarm. |
| 8 | "There is no ground truth for latency." | **Planned.** 240 fps video of stimulus, buzzer and dashboard; marks in the log. |
| 9 | "You tuned the simulator so your method wins." | **Mitigated.** Seeds and code are in the repo; the simulator also exposed failures of our own v1 and a limitation of v2 (breath, slow leaks). Noise is to be refitted from hardware. |
| 10 | "A network alarm is unreliable." | **By design.** Buzzer and LED are driven in the loop before any network call. |
| 11 | "Electrolyte vapour is flammable and you have a hot heater." | **Accepted.** No real leak is ever produced; IPA is a damp swab in a vented bay [S09]. |

## 7.2 Findings against the implementation (after simulation)

| # | Finding | Severity | Fix |
|---|---|---|---|
| 12 | **v1 deadlock.** Global freeze in WARN and ALARM plus drift on frozen baselines kept S above the clear level forever after the first alarm. Armed at only 41% of events. | Critical | v2: per-channel freeze in all states plus slow relearn (`alphaFrozen` = 0.002). |
| 13 | **Temperature alone could alarm.** 0.07 C floor turned a warm hand into z of about 28. ALARM in 72% of hand-heat controls. | High | v2: temperature floor 0.5 C (sensor accuracy [S20]). |
| 14 | **Variance inflation during relearn** (first v2 draft). Anomalous deviations fed into the EW variance, inflating sigma and hiding force events (0% force recall). | High | Variance is updated only while the channel is quiet. |
| 15 | **Breath triggers WARN in 100% of controls, ALARM in 12%.** | Medium, inherent | Documented limitation; fix needs a humidity sensor and compensation [S12]. |
| 16 | **Benign persistent shifts would latch an alarm forever** in v1. | High | v2 relearns; firmware latch keeps the record for the operator; long-press re-baseline. |
| 17 | **Flash at 94.7%** with the default partition. | Medium | `huge_app.csv` partition (39.5%). |
| 18 | **85 C power-on value and -127 disconnected value** from the DS18B20 would be read as real temperatures. | Medium | Rejected in `readTemp()`; `ds18b20_missing` fault flag after 5 bad reads. |
| 19 | **Saturated gas input** (missing divider) would look like a permanent anomaly. | Medium | `gas_saturated` fault flag at 2400 mV. |
| 20 | **Log growth** could fill flash on a long run. | Low | Rotation at 256 KB with one old generation kept. |
| 21 | **Default AP password in source.** | Low | Comment in `config.h` to change it before any public demo. |
| 22 | **Wokwi project not executed** by the authors. | Low | Stated in docs; pin names to be checked in the editor. |

## 7.3 What remains open

1. Breath and other humidity bursts (needs a humidity sensor).
2. Slow-leak blind spot (CUSUM stage or a cap on variance growth).
3. Every hardware number.
4. Absolute calibration of any channel (not attempted, by design).
