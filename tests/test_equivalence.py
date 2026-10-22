"""Equivalence test: firmware detector.h (compiled for the host) vs the Python mirror.

Runs every simulation scenario through both implementations and requires identical
state sequences and scores within 1e-9. This is what lets the simulation results
speak for the firmware's algorithm.

usage (from repo root):  python -m pytest tests -q
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulation" / "python"))
import scenarios as sc  # noqa: E402
from sentinel_detector import Params, run  # noqa: E402

HARNESS = ROOT / "tests" / "host_harness"


def build():
    if not HARNESS.exists():
        subprocess.run(["g++", "-O2", "-std=c++17", f"-I{ROOT / 'firmware' / 'sentinel'}",
                        str(ROOT / "tests" / "host_harness.cpp"), "-o", str(HARNESS)], check=True)


def cpp_run(X, variant="v2"):
    csv = "gas_mV,force_mV,temp_C\n" + "\n".join(f"{a:.17g},{b:.17g},{c:.17g}" for a, b, c in X)
    out = subprocess.run([str(HARNESS)] + (["v1"] if variant == "v1" else []), input=csv, capture_output=True, text=True, check=True).stdout
    rows = np.loadtxt(out.splitlines()[1:], delimiter=",")
    return rows[:, 0].astype(int), rows[:, 1], rows[:, 2:5]


CASES = [
    ("events_indoor", lambda s: sc.scenario_events(s, 1.0, "indoor")),
    ("events_humid", lambda s: sc.scenario_events(s, 1.0, "humid")),
    ("controls", lambda s: sc.scenario_controls(s, 1.0)),
    ("humidity_step", lambda s: sc.scenario_humidity_step(s, 1.0, 70.0)),
    ("slow_leak", lambda s: sc.scenario_slow_leak(s, 0.2, 1.0)),
]


def test_cpp_python_equivalence():
    build()
    total = 0
    for variant, params in (("v2", Params()), ("v1", Params.v1())):
        for name, fn in CASES:
            for seed in range(3):
                X, _ = fn(seed)
                st_c, S_c, Z_c = cpp_run(X, variant)
                st_p, S_p, Z_p = run(X, params)
                tag = f"{variant} {name} seed {seed}"
                assert np.array_equal(st_c, np.array(st_p)), f"{tag}: state mismatch"
                assert np.allclose(S_c, S_p, atol=1e-9, rtol=0), f"{tag}: score mismatch"
                assert np.allclose(Z_c, np.array(Z_p), atol=1e-9, rtol=0), f"{tag}: z mismatch"
                total += len(X)
    print(f"equivalent over {total} samples")


def test_quiet_window_then_normal():
    X = np.tile([600.0, 1650.0, 27.0], (120, 1))
    st, S, _ = run(X)
    assert st[88] == 0 and st[89] == 1          # 90th sample seals the baseline
    assert max(S) == 0.0


def test_gas_spike_alarms_and_clears():
    rng = np.random.default_rng(0)
    X = np.c_[600 + rng.normal(0, 6, 400), 1650 + rng.normal(0, 5, 400), np.full(400, 27.0)]
    X[200:230, 0] += 400                        # z_gas ~ 50 -> S ~ 22
    st, _, _ = run(X)
    assert 3 in st[200:206]                     # ALARM after the 3-sample debounce
    assert st[-1] == 1                          # back to NORMAL after hysteresis


def test_anomalous_channel_relearns_slowly():
    from sentinel_detector import Detector
    d = Detector()
    for _ in range(90):
        d.step([600.0, 1650.0, 27.0])
    mu0 = d.ch[0].mu
    for _ in range(20):
        d.step([1200.0, 1650.0, 27.0])
    assert d.state == 3
    assert 0 < d.ch[0].mu - mu0 <= 20 * 0.002 * 600 + 1e-9   # only the slow alphaFrozen rate
    assert d.ch[1].mu == 1650.0                             # quiet channel untouched by the anomaly


def test_v1_freezes_everything_outside_normal():
    from sentinel_detector import Detector
    d = Detector(Params.v1())
    for _ in range(90):
        d.step([600.0, 1650.0, 27.0])
    mu0 = d.ch[0].mu
    for _ in range(20):
        d.step([1200.0, 1650.0, 27.0])
    assert d.state == 3 and d.ch[0].mu == mu0


def test_rebaseline_returns_to_quiet():
    from sentinel_detector import Detector
    d = Detector()
    for _ in range(100):
        d.step([600.0, 1650.0, 27.0])
    d.rebaseline()
    assert d.state == 0 and d.samples == 0
    for _ in range(90):
        d.step([700.0, 1650.0, 27.0])
    assert d.state == 1 and abs(d.ch[0].mu - 700.0) < 1e-9


def test_co_occurrence_rule():
    from sentinel_detector import Detector
    d = Detector()
    for _ in range(90):
        d.step([600.0, 1650.0, 27.0])
    # z_gas = z_force = 3.2 -> S = 0.45*3.2 + 0.35*3.2 = 2.56 < trip, but co-occurrence trips ALARM
    for _ in range(3):
        d.step([600.0 + 3.2 * 8, 1650.0 + 3.2 * 8, 27.0])
    assert d.S < 3.5 and d.state == 3
