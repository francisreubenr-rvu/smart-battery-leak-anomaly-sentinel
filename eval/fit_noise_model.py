#!/usr/bin/env python3
"""Fit the simulator's noise and drift assumptions from a hardware null run.

usage:  python fit_noise_model.py runs/null_1.jsonl

Prints, per channel: sample-to-sample noise (std of first differences / sqrt 2),
linear drift per hour, and level. Paste these into simulation/python/scenarios.py
(GAS_BASE, FSR_BASE, noise sigmas, drift) and re-run the benchmark, so that [SIM]
results are grounded in the team's own hardware rather than assumptions.
"""
import json
import sys

import numpy as np


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if '"st"' in l]
    rows = [r for r in rows if r["st"] != "QUIET"]
    X = np.array([r["x"] for r in rows], float)
    t = np.array([r["t"] for r in rows], float)
    for i, name in enumerate(["gas_mV", "force_mV", "temp_C"]):
        x = X[:, i]
        noise = np.std(np.diff(x)) / np.sqrt(2)
        slope = np.polyfit(t, x, 1)[0] * 3600
        print(f"{name:9s} level {np.mean(x):9.2f}  noise sigma {noise:7.3f}  drift {slope:+8.2f} per hour")
    print(f"{len(rows)} samples, {(t[-1] - t[0]) / 3600:.2f} h")


if __name__ == "__main__":
    main(sys.argv[1])
