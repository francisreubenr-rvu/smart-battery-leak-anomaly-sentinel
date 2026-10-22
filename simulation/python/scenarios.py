"""Synthetic sensor traces for the Sentinel benchmark.

IMPORTANT: everything here is a MODEL, not a measurement. Each parameter is an
assumption chosen to reproduce a qualitative behaviour reported in the cited
literature or datasheets (see docs/05_benchmarks_and_evals.md, Table "Model
assumptions"). Results produced from these traces are labelled [SIM] and must be
re-run with parameters fitted from hardware captures (eval/fit_noise_model.py)
before any hardware claim is made.

Channel units match the firmware: gas and force in ADC millivolts at the ESP32 pin
(after the 15k/10k MQ divider), temperature in degC quantised to the DS18B20
11-bit LSB (0.125 C).
"""
from __future__ import annotations

import numpy as np

FS = 1.0                  # Hz, firmware fusion rate
GAS_BASE = 600.0          # mV at GPIO34, clean air after burn-in            [assumption]
FSR_BASE = 1650.0         # mV at GPIO35, mid-scale preload (10k RM design)   [design target]
TEMP_BASE = 27.0          # C, Bengaluru indoor lab                           [assumption]
DS_LSB = 0.125            # C, DS18B20 at 11-bit resolution                   [datasheet]

# Event window used for scoring: an event counts as detected if ALARM (or WARN,
# for the warn metric) occurs within EVENT_WINDOW samples of its start.
EVENT_WINDOW = 420


def _quantise_temp(t):
    return np.round(t / DS_LSB) * DS_LSB


def background(n, rng, regime="indoor"):
    """Drift + humidity coupling + noise for all three channels.

    regime:
      indoor : 40 mV/h MOX drift, +/-9 mV humidity swing (40 min period)
      humid  : 80 mV/h drift, +/-30 mV humidity swing (20 min period), fan gusts
    """
    t = np.arange(n) / FS
    if regime == "indoor":
        drift, rh_amp, rh_per, gust = 40.0, 9.0, 2400.0, 0.0
    elif regime == "humid":
        drift, rh_amp, rh_per, gust = 80.0, 30.0, 1200.0, 1.0
    else:
        raise ValueError(regime)
    ph = rng.uniform(0, 2 * np.pi)
    gas = GAS_BASE + drift * t / 3600 + rh_amp * np.sin(2 * np.pi * t / rh_per + ph)
    if gust:
        # occasional air movement: short negative dips (fresh air dilutes the bay)
        for s in rng.choice(np.arange(200, n - 60), size=max(1, n // 1800), replace=False):
            d = np.arange(60)
            gas[s:s + 60] -= 12 * np.exp(-d / 15)
    gas += rng.normal(0, 6.0, n)                                    # ADC noise after 16x averaging [assumption]
    fsr = FSR_BASE * (1 + 0.02 * np.log10(1 + t / 60)) + rng.normal(0, 5.0, n)  # creep < 5 %/decade [Interlink]
    tmp = TEMP_BASE + 0.3 * np.sin(2 * np.pi * t / 5400 + ph) + rng.normal(0, 0.05, n)
    return np.c_[gas, fsr, tmp]


def add_gas_puff(X, s, amp=500.0, rise=20.0, hold=60, clear=120.0):
    """IPA swab at the vapour bay port: fast rise, hold, slow clearance through vents."""
    d = np.arange(len(X) - s)
    X[s:, 0] += amp * (1 - np.exp(-d / rise)) * np.exp(-np.maximum(d - hold, 0) / clear)


def add_force(X, s, amp=250.0, ramp=300, hold=120, release=30):
    """Swelling surrogate: slow ramp (thumb or stacked weights), hold, release."""
    d = np.arange(len(X) - s)
    X[s:, 1] += np.interp(d, [0, ramp, ramp + hold, ramp + hold + release], [0, amp, amp, 0])


def add_heat(X, s, amp=1.5, rise=90.0, hold=300, fall=300.0):
    d = np.arange(len(X) - s)
    X[s:, 2] += amp * (1 - np.exp(-d / rise)) * np.exp(-np.maximum(d - hold, 0) / fall)


def add_gas_ramp(X, s, rate_mv_s, dur=1200):
    """Slow leak model: gas rises linearly at rate_mv_s for dur seconds, then holds."""
    d = np.arange(len(X) - s)
    X[s:, 0] += rate_mv_s * np.minimum(d, dur)


def add_breath(X, s):
    """Negative control: exhaled breath at 30 cm. Humidity and VOC bump on the MOX
    sensor, slight warmth on the probe. Short (assumption: 8 s rise, 40 s clear)."""
    d = np.arange(len(X) - s)
    X[s:, 0] += 60 * (1 - np.exp(-d / 8)) * np.exp(-np.maximum(d - 10, 0) / 40)
    X[s:, 2] += 0.2 * np.exp(-d / 60) * (d > 0)


def add_knock(X, s):
    """Negative control: table knock, 2 s FSR transient."""
    X[s:s + 2, 1] += 300.0


def add_hand_heat(X, s):
    """Negative control: hand near the probe, temperature only."""
    add_heat(X, s, amp=2.0, rise=60.0, hold=120, fall=200.0)


def add_humidity_step(X, s, amp=70.0, tau=40.0):
    """Negative control: abrupt weather or AC change. Persistent MOX baseline shift."""
    d = np.arange(len(X) - s)
    X[s:, 0] += amp * (1 - np.exp(-d / tau))


def finish(X):
    X[:, 2] = _quantise_temp(X[:, 2])
    return X


# ---------------------------------------------------------------- scenarios
def scenario_events(seed, hours=2.0, regime="indoor"):
    """Positive events: gas, force, both, repeated twice in fixed order."""
    rng = np.random.default_rng(seed)
    n = int(hours * 3600 * FS)
    X = background(n, rng, regime)
    events = []
    kinds = ["gas", "force", "both"] * 2
    for k, kind in enumerate(kinds):
        s = int(600 + k * (n - 900) / len(kinds)) + int(rng.integers(-60, 60))
        if kind in ("gas", "both"):
            add_gas_puff(X, s, amp=rng.uniform(300, 600))
        if kind in ("force", "both"):
            add_force(X, s, amp=rng.uniform(150, 300))
        if kind == "both":
            add_heat(X, s, amp=rng.uniform(1.0, 2.0))
        events.append((s, kind))
    return finish(X), events


def scenario_null(seed, hours=2.0, regime="indoor"):
    rng = np.random.default_rng(seed)
    return finish(background(int(hours * 3600 * FS), rng, regime)), []


def scenario_controls(seed, hours=2.0, regime="indoor"):
    """Negative controls that should NOT reach ALARM."""
    rng = np.random.default_rng(seed)
    n = int(hours * 3600 * FS)
    X = background(n, rng, regime)
    events = []
    kinds = ["breath", "knock", "hand_heat", "breath", "knock", "hand_heat"]
    for k, kind in enumerate(kinds):
        s = int(600 + k * (n - 900) / len(kinds))
        {"breath": add_breath, "knock": add_knock, "hand_heat": add_hand_heat}[kind](X, s)
        events.append((s, kind))
    return finish(X), events


def scenario_humidity_step(seed, hours=2.0, amp=70.0):
    rng = np.random.default_rng(seed)
    n = int(hours * 3600 * FS)
    X = background(n, rng, "indoor")
    s = 1200
    add_humidity_step(X, s, amp=amp)
    return finish(X), [(s, "humidity_step")]


def scenario_slow_leak(seed, rate_mv_s, hours=1.5):
    rng = np.random.default_rng(seed)
    n = int(hours * 3600 * FS)
    X = background(n, rng, "indoor")
    s = 900
    add_gas_ramp(X, s, rate_mv_s, dur=n - s)
    return finish(X), [(s, f"leak_{rate_mv_s}")]
