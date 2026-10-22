# 3. Detection algorithm

The algorithm lives in one file, `firmware/sentinel/detector.h`, with no Arduino dependency.
The identical logic is mirrored in `simulation/python/sentinel_detector.py`, and
`tests/test_equivalence.py` compiles the C++ header on the host and checks that both produce
the same states, scores and z-values (to 1e-9) on 108,000 simulated samples across every
scenario and both parameter sets.

![State machine](figures/state_machine.png)

## 3.1 Signals

At each 1 Hz tick the firmware produces a vector x = (x_gas, x_force, x_temp): gas and force in
millivolts at the ESP32 pin (16-sample averages, eFuse-calibrated by `analogReadMilliVolts`),
temperature in degrees C from the DS18B20 at 11-bit resolution.

## 3.2 Quiet window (Welford)

For the first N = 90 samples the node assumes a quiet scene and accumulates a numerically
stable running mean and sum of squares per channel [S13]:

    n  <- n + 1
    d  <- x - m
    m  <- m + d / n
    M2 <- M2 + d * (x - m)

At n = N the baseline is sealed: mu = m, var = max(M2 / (n - 1), sigma_min^2).

The floor sigma_min stops a very quiet channel from producing huge z-scores from one quantum of
noise. Floors are 8 mV (gas), 8 mV (force) and 0.5 C (temperature, the DS18B20 accuracy
specification [S20]).

## 3.3 Standardisation and fusion

    z_i = (x_i - mu_i) / max(sqrt(var_i), sigma_min_i)
    S   = sum_i w_i * max(0, z_i),      w = (0.45, 0.35, 0.20)

Fusion is one-sided because every failure mode of interest raises its signal: vapour raises
the MOX reading, swelling raises the force, heating raises temperature. Falling signals (fresh
air, a relaxed preload) are not alarms. Weights rank gas and swelling above temperature,
consistent with reports that strain warns earlier than temperature [S18]; simulation shows the
results are insensitive to the exact weights (section 5).

A **co-occurrence rule** adds: if z_gas > 3 and z_force > 3 at the same time, treat it as an
alarm condition even if S is below the trip level. Two moderate, independent anomalies at once
are stronger evidence than one large one.

## 3.4 State machine

| From | To | Condition |
|---|---|---|
| QUIET | NORMAL | 90 samples collected (baseline sealed) |
| NORMAL | WARN | S >= 2.0 for 3 consecutive samples |
| NORMAL or WARN | ALARM | for 3 consecutive samples: S >= 3.5, or z_gas > 3 and z_force > 3 |
| WARN or ALARM | NORMAL | S < 1.5 for 10 consecutive samples |
| any | QUIET | operator re-baseline (long press of BOOT, or serial `r`) |

The 3-sample debounce rejects single-sample glitches (a knock on the bench). The gap between
the trip level (3.5) and the clear level (1.5) plus the 10-sample hold is hysteresis, so the
alarm does not chatter around a threshold.

Firmware adds an **alarm latch** outside the detector: once ALARM has occurred, the LED keeps
flashing red briefly every 2 s and the OLED shows "LATCHED" until an operator presses BOOT,
even if the detector has returned to NORMAL. A short press acknowledges and mutes the buzzer for
60 s; a long press (3 s or more) re-baselines.

## 3.5 Adaptive baseline (v2, shipped)

After every sample outside QUIET, each channel updates its own baseline:

    d = x - mu
    if |z| < z_freeze (2.0):                        # channel is quiet
        mu  <- mu + clamp(alpha * d, -Dmax, +Dmax)  # alpha = 0.01, time constant ~100 s
        var <- (1 - alpha) * (var + alpha * d^2)    # EW variance [S14], [S23]
    else:                                           # channel is anomalous
        mu  <- mu + clamp(alpha_frozen * d, -Dmax, +Dmax)   # alpha_frozen = 0.002 (~8 min)
        (variance unchanged)
    var <- max(var, sigma_min^2)

Dmax (5 mV, 5 mV, 0.02 C per sample) caps how far the baseline can move in one step.

Three design choices, each forced by a failure found in simulation:

1. **Freeze is per channel, not global.** A gas anomaly does not stop the temperature and
   force baselines from tracking ordinary drift.
2. **Anomalous channels still relearn, slowly.** A persistent benign shift (an air-conditioner
   switching on, a humidity change) eventually becomes the new normal instead of latching the
   alarm forever. The firmware's alarm latch preserves the fact that it happened.
3. **Variance is not updated from anomalous samples.** Feeding a 300 mV anomaly into the
   variance would inflate sigma and hide the very anomaly being relearned.

## 3.6 v1 (synopsis specification) and why it was replaced

v1 updated baselines **only in NORMAL**, never relearned a frozen channel, and used a 0.07 C
temperature floor. `Params::v1()` reproduces it exactly. Simulation exposed two failures:

| Failure | Mechanism | Evidence [SIM] |
|---|---|---|
| Deadlock after the first alarm | In ALARM every baseline froze. The gas puff's slow tail plus ordinary drift then kept S above the 1.5 clear level, so the node never returned to NORMAL and was not armed for later events. | v1 was in NORMAL at only 41% of event onsets (indoor), recall 41%; v2 100%, recall 100%. See `results/sim/fig_v1_deadlock.png`. |
| Temperature alone could alarm | With a 0.07 C floor, a 2 C hand-warmth event gave z of about 28, so 0.20 * 28 = 5.7 > 3.5. | Hand-heat control reached ALARM in 72% of v1 runs, 0% of v2 runs. |

A third issue, variance inflation during relearning, appeared in the first v2 draft (force
events stopped being detected) and was fixed by rule 3 above.

## 3.7 Analysis: what the adaptive baseline cannot see

For a channel whose true value ramps at a steady r units per sample, an exponentially
weighted mean lags behind by

    L = r * (1 - alpha) / alpha   ~   r / alpha.

The channel freezes once L >= z_freeze * sigma. If sigma stayed at its floor, ramps slower than

    r* = alpha * z_freeze * sigma_min = 0.01 * 2 * 8 mV = 0.16 mV/s

would be absorbed. In practice it is worse: under a steady ramp the EW variance also converges,
to var_ss = (1 - alpha) * L^2, so the steady-state z-score tends to
1 / sqrt(1 - alpha), about 1.005, which is below z_freeze whatever the ramp rate. Detection of a
ramp therefore depends on the transient at its onset, before the variance catches up.

The simulator agrees: v2 detects gas ramps of 0.5 and 1.0 mV/s in 100% of armed runs (median
82 s and 42 s), 0.2 mV/s in 25%, and nothing at 0.1 mV/s or slower [SIM]. Ordinary MOX drift
in the model is 40 to 80 mV/h (0.011 to 0.022 mV/s), comfortably inside the absorbed region,
which is what makes the false alarm rate zero. The price is a **slow-leak blind spot**: a
vapour concentration that rises by less than roughly 0.2 mV/s at the pin would be learned as
drift. Whether a real slow electrolyte seep falls in that region is [HW-TBD]. A CUSUM stage
[S15] or a cap on variance growth are the natural fixes (future work).

## 3.8 Parameters

| Parameter | Value | Rationale |
|---|---|---|
| Sample rate | 1 Hz | Fast relative to vapour accumulation and swelling, slow enough for 16x ADC averaging and an 11-bit DS18B20 conversion (375 ms max [S20]) |
| Quiet window | 90 samples | Inside the synopsis's 60 to 120 s range; enough samples for a stable variance |
| alpha | 0.01 | About 100 s memory; tracks drift of tens of mV per hour with a lag of about 1 mV |
| alpha_frozen | 0.002 | About 8 minutes: a 70 mV benign step alarms, then clears in about 11 minutes [SIM] |
| z_freeze | 2.0 | Freeze a channel once it is clearly outside its noise |
| sigma_min | 8 mV, 8 mV, 0.5 C | ADC noise after averaging (assumption, [HW-TBD]); DS18B20 accuracy [S20] |
| Dmax | 5 mV, 5 mV, 0.02 C per sample | Caps a single baseline step |
| Weights | 0.45, 0.35, 0.20 | Gas and swelling primary, temperature contextual; insensitive within tested range [SIM] |
| WARN, ALARM, clear | 2.0, 3.5, 1.5 | Two-level alerting with hysteresis |
| Debounce, hold | 3, 10 samples | Rejects 1 to 2 s transients; prevents chatter |
| Co-occurrence | z_gas > 3 and z_force > 3 | Joint moderate evidence |

All are constants in `detector.h` (`Params`) and must be changed in the Python mirror too; the
equivalence test will fail if they diverge.
