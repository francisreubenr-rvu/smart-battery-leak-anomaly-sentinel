#!/usr/bin/env python3
"""Sentinel simulation benchmark. Every number this script prints is [SIM].

usage:
  python run_benchmarks.py --seeds 20 --hours 2 --out ../../results/sim

Writes:
  results.json            all metrics, per detector and scenario
  results.md              the same as Markdown tables (copied into docs and paper)
  fig_*.png               figures used in the paper
"""
from __future__ import annotations

import argparse
import json
import platform
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score, roc_curve

import scenarios as sc
from sentinel_detector import Params, run, ALARM, WARN, NORMAL, QUIET

# ---------------------------------------------------------------- detectors
BASE = Params()
DETECTORS = {
    # typical hobby build: one boot baseline, gas channel only, 3-sigma trip
    "static_gas": replace(BASE, w=(1.0, 0.0, 0.0), adapt=False, co_rule=False, s_warn=3.0, s_trip=3.0),
    # adaptive baseline but gas only (isolates the value of the extra channels)
    "adaptive_gas": replace(BASE, w=(1.0, 0.0, 0.0), co_rule=False),
    # fused but static baseline (isolates the value of adaptation)
    "fused_static": replace(BASE, adapt=False),
    # original synopsis specification (global freeze, no relearn, 0.07 C temp floor)
    "fused_v1": Params.v1(),
    # proposed design v2, firmware defaults (per-channel freeze, slow relearn)
    "fused": BASE,
}
LABEL = {
    "static_gas": "Static gas-only (hobby baseline)",
    "adaptive_gas": "Adaptive gas-only",
    "fused_static": "Fused, static baseline",
    "fused_v1": "Fused adaptive v1 (synopsis spec)",
    "fused": "Fused adaptive v2 (proposed)",
    "iforest": "Isolation Forest (static)",
}
ORDER = ["static_gas", "adaptive_gas", "fused_static", "fused_v1", "fused", "iforest"]
COL = {"static_gas": "#e34948", "adaptive_gas": "#eda100", "fused_static": "#6250d6",
       "fused_v1": "#1baf7a", "fused": "#2a78d6", "iforest": "#e87ba4"}


def run_iforest(X, train=600, n_on=3, n_off=10):
    """Isolation Forest, 50 trees (as in Antonini et al. 2023), trained once on the
    first `train` samples (a quiet window) and never retrained. Threshold = 99.5th
    percentile of training scores, same debounce and hysteresis as the firmware."""
    f = IsolationForest(n_estimators=50, random_state=0).fit(X[:train])
    s = -f.score_samples(X)
    thr = float(np.quantile(s[:train], 0.995))
    st = np.full(len(X), QUIET, int)
    on = off = 0
    cur = NORMAL
    for t in range(train, len(X)):
        hit = s[t] >= thr
        on = on + 1 if hit else 0
        off = off + 1 if not hit else 0
        if on >= n_on:
            cur = ALARM
        if cur == ALARM and off >= n_off:
            cur = NORMAL
        st[t] = cur
    s = s.copy()
    s[:train] = np.nan
    return st, s


def run_detector(name, X):
    if name == "iforest":
        return run_iforest(X)
    states, scores, _ = run(X, DETECTORS[name])
    return np.array(states), np.array(scores)


# ---------------------------------------------------------------- metrics
def onsets(st, level):
    a = (st >= level).astype(int)
    return np.where(np.diff(a) == 1)[0] + 1


def event_metrics(st, events, window=sc.EVENT_WINDOW):
    """Per event: was the detector armed (NORMAL just before onset), and did it reach
    ALARM / WARN+ within the window. A detector already in WARN or ALARM at onset is
    not credited with a detection: it was alarming for some other reason."""
    out = []
    for s, kind in events:
        armed = bool(st[s - 1] == NORMAL)
        seg = st[s:s + window] if armed else np.zeros(window, int)
        ia = np.where(seg >= ALARM)[0]
        iw = np.where(seg >= WARN)[0]
        out.append(dict(kind=kind, armed=armed, alarm=bool(len(ia)), warn=bool(len(iw)),
                        lat_alarm=float(ia[0]) if len(ia) else None,
                        lat_warn=float(iw[0]) if len(iw) else None))
    return out


def false_onsets_per_h(st, hours, level, start):
    o = onsets(st[start:], level)
    return len(o) / hours


def summarise_events(rows):
    def rate(key, kinds=None):
        r = [x[key] for x in rows if kinds is None or x["kind"] in kinds]
        return float(np.mean(r)) if r else float("nan")

    def lat(key, kinds=None):
        r = [x[key] for x in rows if x[key] is not None and (kinds is None or x["kind"] in kinds)]
        return (float(np.median(r)), float(np.percentile(r, 90))) if r else (float("nan"), float("nan"))

    res = {"armed": rate("armed"), "recall_alarm": rate("alarm"), "recall_warn": rate("warn"),
           "lat_alarm_med": lat("lat_alarm")[0], "lat_alarm_p90": lat("lat_alarm")[1],
           "lat_warn_med": lat("lat_warn")[0]}
    for k in ("gas", "force", "both"):
        res[f"recall_alarm_{k}"] = rate("alarm", [k])
        res[f"recall_warn_{k}"] = rate("warn", [k])
        res[f"lat_alarm_med_{k}"] = lat("lat_alarm", [k])[0]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--hours", type=float, default=2.0)
    ap.add_argument("--out", default="../../results/sim")
    o = ap.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    R = {"meta": {"seeds": o.seeds, "hours_per_run": o.hours, "python": platform.python_version(),
                  "numpy": np.__version__, "params_default": vars(BASE),
                  "label": "[SIM] synthetic traces from simulation/python/scenarios.py; not hardware measurements"}}

    # 1. positive events (indoor and humid regimes) ------------------------------------
    roc_y, roc_s = [], {k: [] for k in ORDER}
    for regime in ("indoor", "humid"):
        rows = {k: [] for k in ORDER}
        fa = {k: [] for k in ORDER}
        for seed in range(o.seeds):
            X, ev = sc.scenario_events(seed, o.hours, regime)
            lab = np.zeros(len(X), int)
            for s, _ in ev:
                lab[s:s + sc.EVENT_WINDOW] = 1
            for k in ORDER:
                st, S = run_detector(k, X)
                rows[k] += event_metrics(st, ev)
                if regime == "indoor":
                    m = ~np.isnan(S) & (np.arange(len(X)) >= 600)
                    roc_s[k].append(np.where(m, S, np.nan))
            if regime == "indoor":
                roc_y.append(lab)
        R[f"events_{regime}"] = {k: summarise_events(rows[k]) for k in ORDER}

    # sample-level ROC on indoor events (scores after t=600 s so all detectors are armed)
    y = np.concatenate(roc_y)
    R["roc_auc_indoor"] = {}
    plt.figure(figsize=(5.2, 4.4))
    for k in ORDER:
        s = np.concatenate(roc_s[k])
        m = ~np.isnan(s)
        auc = float(roc_auc_score(y[m], s[m]))
        R["roc_auc_indoor"][k] = auc
        fpr, tpr, _ = roc_curve(y[m], s[m])
        plt.plot(fpr, tpr, color=COL[k], lw=2, label=f"{LABEL[k]} (AUC {auc:.3f})")
    plt.plot([0, 1], [0, 1], color="#bbbbbb", lw=1, ls="--")
    plt.xlabel("False positive rate (sample level)")
    plt.ylabel("True positive rate")
    plt.title("[SIM] ROC, indoor event runs", fontsize=10)
    plt.legend(fontsize=6.5, loc="lower right", frameon=False)
    plt.tight_layout()
    plt.savefig(out / "fig_roc.png", dpi=200)
    plt.close()

    # 2. null runs: false alarms per hour ------------------------------------------
    for regime in ("indoor", "humid"):
        res = {}
        for k in ORDER:
            fa_a, fa_w, tf = [], [], []
            for seed in range(1000, 1000 + o.seeds):
                X, _ = sc.scenario_null(seed, o.hours, regime)
                st, _ = run_detector(k, X)
                start = 600 if k == "iforest" else 90
                h = (len(X) - start) / 3600
                fa_a.append(false_onsets_per_h(st, h, ALARM, start))
                fa_w.append(false_onsets_per_h(st, h, WARN, start))
                tf.append(float(np.mean(st[start:] >= WARN)))
            res[k] = {"false_alarm_per_h": float(np.mean(fa_a)), "false_warn_per_h": float(np.mean(fa_w)),
                      "frac_time_warn_or_alarm": float(np.mean(tf))}
        R[f"null_{regime}"] = res

    # 3. negative controls -------------------------------------------------------------
    res = {}
    for k in ORDER:
        rows = []
        for seed in range(2000, 2000 + o.seeds):
            X, ev = sc.scenario_controls(seed, o.hours)
            st, _ = run_detector(k, X)
            rows += event_metrics(st, ev, window=300)
        res[k] = {kind: {"armed": float(np.mean([r["armed"] for r in rows if r["kind"] == kind])),
                         "alarm_rate": float(np.mean([r["alarm"] for r in rows if r["kind"] == kind])),
                         "warn_rate": float(np.mean([r["warn"] for r in rows if r["kind"] == kind]))}
                  for kind in ("breath", "knock", "hand_heat")}
    R["controls"] = res

    # 4. humidity step (latch test) ----------------------------------------------------
    res = {}
    for amp in (40.0, 70.0, 120.0):
        res[str(amp)] = {}
        for k in ORDER:
            alarm, stuck, rec = [], [], []
            for seed in range(3000, 3000 + o.seeds):
                X, ev = sc.scenario_humidity_step(seed, o.hours, amp)
                st, _ = run_detector(k, X)
                s0 = ev[0][0]
                alarm.append(bool(np.any(st[s0:] >= ALARM)))
                stuck.append(bool(np.all(st[-600:] >= WARN)))       # still not NORMAL in the last 10 min
                after = st[s0:] >= WARN
                rec.append(float(after.sum()))
                if not alarm[-1] and not after.any():
                    pass
            res[str(amp)][k] = {"alarm_rate": float(np.mean(alarm)), "latched_rate": float(np.mean(stuck)),
                                "mean_s_in_warn_or_alarm": float(np.mean(rec))}
    R["humidity_step"] = res

    # 5. slow leak sweep ---------------------------------------------------------------
    rates = [0.02, 0.05, 0.1, 0.2, 0.5, 1.0]
    res = {}
    for k in ORDER:
        res[k] = {}
        for r in rates:
            det, lat = [], []
            for seed in range(4000, 4000 + o.seeds):
                X, ev = sc.scenario_slow_leak(seed, r, hours=1.5)
                st, _ = run_detector(k, X)
                s0 = ev[0][0]
                ia = np.where(st[s0:] >= WARN)[0] if st[s0 - 1] == NORMAL else np.array([])
                det.append(bool(len(ia)))
                if len(ia):
                    lat.append(float(ia[0]))
            res[k][str(r)] = {"detect_warn_rate": float(np.mean(det)),
                              "lat_warn_med_s": float(np.median(lat)) if lat else None,
                              "rise_at_detection_mV": float(np.median(lat) * r) if lat else None}
    R["slow_leak"] = res

    # 6. weight sensitivity (fused, indoor events + indoor null) ------------------------
    grids = [(0.45, 0.35, 0.20), (0.34, 0.33, 0.33), (0.5, 0.5, 0.0), (0.6, 0.3, 0.1), (0.3, 0.6, 0.1)]
    res = {}
    for wv in grids:
        p = replace(BASE, w=wv)
        rows, fa = [], []
        for seed in range(o.seeds):
            X, ev = sc.scenario_events(seed, o.hours, "indoor")
            st, _, _ = run(X, p)
            rows += event_metrics(np.array(st), ev)
            Xn, _ = sc.scenario_null(1000 + seed, o.hours, "indoor")
            stn, _, _ = run(Xn, p)
            fa.append(false_onsets_per_h(np.array(stn), (len(Xn) - 90) / 3600, ALARM, 90))
        sm = summarise_events(rows)
        res[str(wv)] = {"recall_alarm": sm["recall_alarm"], "recall_alarm_gas": sm["recall_alarm_gas"],
                        "recall_alarm_force": sm["recall_alarm_force"], "lat_alarm_med": sm["lat_alarm_med"],
                        "false_alarm_per_h": float(np.mean(fa))}
    R["weight_sensitivity"] = res

    # 7. host compute cost of one detector step (Python, NOT ESP32) --------------------
    from sentinel_detector import Detector
    d = Detector()
    X, _ = sc.scenario_null(9999, 1.0)
    t0 = time.perf_counter()
    for row in X:
        d.step(row)
    R["meta"]["python_step_us"] = (time.perf_counter() - t0) / len(X) * 1e6
    R["meta"]["runtime_s"] = time.time() - t_start

    (out / "results.json").write_text(json.dumps(R, indent=2))
    write_markdown(R, out / "results.md")
    figures(out)
    print((out / "results.md").read_text())


def f(v, nd=2, pct=False):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{100 * v:.0f}%" if pct else f"{v:.{nd}f}"


def write_markdown(R, path):
    L = ["# [SIM] Benchmark results", "",
         f"Synthetic traces, {R['meta']['seeds']} seeds per scenario, {R['meta']['hours_per_run']} h per run. "
         "Generated by `simulation/python/run_benchmarks.py`. These are simulation results under stated "
         "modelling assumptions, not hardware measurements.", ""]
    for regime in ("indoor", "humid"):
        E, N = R[f"events_{regime}"], R[f"null_{regime}"]
        L += [f"## Positive events and null runs, {regime} regime", "",
              "| Detector | Armed at onset | Recall ALARM (all) | gas | force | both | Recall WARN+ | Median latency to ALARM, s (gas / force / both) | False ALARM / h (null) | False WARN+ / h (null) | Time in WARN+ (null) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for k in ORDER:
            e, n = E[k], N[k]
            L.append(f"| {LABEL[k]} | {f(e['armed'], pct=True)} | {f(e['recall_alarm'], pct=True)} | {f(e['recall_alarm_gas'], pct=True)} | "
                     f"{f(e['recall_alarm_force'], pct=True)} | {f(e['recall_alarm_both'], pct=True)} | "
                     f"{f(e['recall_warn'], pct=True)} | {f(e['lat_alarm_med_gas'], 0)} / {f(e['lat_alarm_med_force'], 0)} / {f(e['lat_alarm_med_both'], 0)} | "
                     f"{f(n['false_alarm_per_h'])} | {f(n['false_warn_per_h'])} | {f(n['frac_time_warn_or_alarm'], pct=True)} |")
        L.append("")
    L += ["## Sample-level ROC AUC (indoor events)", "", "| Detector | AUC |", "|---|---|"]
    L += [f"| {LABEL[k]} | {R['roc_auc_indoor'][k]:.3f} |" for k in ORDER] + [""]
    L += ["## Negative controls (should NOT alarm). Cells: armed at onset / reached ALARM / reached WARN+ within 300 s", "",
          "| Detector | breath | knock | hand heat |", "|---|---|---|---|"]
    for k in ORDER:
        c = R["controls"][k]
        L.append(f"| {LABEL[k]} | " + " | ".join(
            f"{f(c[x]['armed'], pct=True)} / {f(c[x]['alarm_rate'], pct=True)} / {f(c[x]['warn_rate'], pct=True)}" for x in ("breath", "knock", "hand_heat")) + " |")
    L += ["", "## Humidity step (persistent baseline shift on gas)", "",
          "| Step (mV) | Detector | Reached ALARM | Still WARN+ in last 10 min (latched) | Mean s in WARN+ after step |",
          "|---|---|---|---|---|"]
    for amp, d in R["humidity_step"].items():
        for k in ORDER:
            v = d[k]
            L.append(f"| {float(amp):.0f} | {LABEL[k]} | {f(v['alarm_rate'], pct=True)} | {f(v['latched_rate'], pct=True)} | {f(v['mean_s_in_warn_or_alarm'], 0)} |")
    L += ["", "## Slow leak sweep (gas ramp, rate in mV/s at the ADC pin): WARN+ detection rate among armed runs, median latency (s)", "",
          "| Detector | " + " | ".join(f"{r} mV/s" for r in R["slow_leak"]["fused"]) + " |",
          "|---|" + "---|" * len(R["slow_leak"]["fused"])]
    for k in ORDER:
        L.append(f"| {LABEL[k]} | " + " | ".join(
            f"{f(v['detect_warn_rate'], pct=True)}, {f(v['lat_warn_med_s'], 0)}" for v in R["slow_leak"][k].values()) + " |")
    L += ["", "## Fusion weight sensitivity (fused adaptive, indoor)", "",
          "| Weights (gas, force, temp) | Recall ALARM | gas | force | Median latency (s) | False ALARM / h |",
          "|---|---|---|---|---|---|"]
    for wv, v in R["weight_sensitivity"].items():
        L.append(f"| {wv} | {f(v['recall_alarm'], pct=True)} | {f(v['recall_alarm_gas'], pct=True)} | "
                 f"{f(v['recall_alarm_force'], pct=True)} | {f(v['lat_alarm_med'], 0)} | {f(v['false_alarm_per_h'])} |")
    L += ["", f"Python detector step on the simulation host: {R['meta']['python_step_us']:.1f} us "
          "(host CPU, not ESP32; ESP32 timing is reported by the firmware `ud` field).",
          f"Total benchmark runtime: {R['meta']['runtime_s']:.0f} s.", ""]
    path.write_text("\n".join(L))


def figures(out):
    """Example traces with detector states (seed 0), indoor events and a humidity step."""
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
    X, ev = sc.scenario_events(0, 2.0, "indoor")
    states, S, Z = run(X, BASE)
    sst, _ = run_detector("static_gas", X)
    t = np.arange(len(X)) / 60
    fig, ax = plt.subplots(5, 1, sharex=True, figsize=(7.2, 7.4))
    ax[0].plot(t, X[:, 0], color="#2a78d6", lw=0.8); ax[0].set_ylabel("Gas (mV)")
    ax[1].plot(t, X[:, 1], color="#eb6834", lw=0.8); ax[1].set_ylabel("Force (mV)")
    ax[2].plot(t, X[:, 2], color="#1baf7a", lw=0.8); ax[2].set_ylabel("Temp (C)")
    ax[3].plot(t, S, color="#0b0b0b", lw=0.9, label="fused score S")
    ax[3].axhline(2.0, color="#eda100", lw=0.8, ls="--"); ax[3].axhline(3.5, color="#e34948", lw=0.8, ls="--")
    ax[3].set_ylabel("S"); ax[3].set_ylim(-0.5, 15)
    ax[4].step(t, np.array(states), where="post", color="#2a78d6", lw=1, label="Fused adaptive v2")
    ax[4].step(t, np.array(sst) + 0.08, where="post", color="#e34948", lw=1, label="Static gas-only")
    ax[4].set_yticks([0, 1, 2, 3]); ax[4].set_yticklabels(["QUIET", "NORMAL", "WARN", "ALARM"])
    ax[4].legend(fontsize=7, frameon=False, loc="upper left")
    for a in ax:
        for s, kind in ev:
            a.axvspan(s / 60, (s + sc.EVENT_WINDOW) / 60, color="#888888", alpha=0.10, lw=0)
    for s, kind in ev:
        ax[0].text(s / 60, ax[0].get_ylim()[1], kind, fontsize=7, va="top", color="#52514e")
    ax[4].set_xlabel("Time (min)")
    fig.suptitle("[SIM] Indoor event run, seed 0 (shaded: scoring window)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "fig_traces_events.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(7.2, 3.8))
    t = np.arange(len(X)) / 60
    for k, off in (("fused_v1", 0.08), ("fused", 0.0)):
        st, S = run_detector(k, X)
        ax[0].plot(t, S, color=COL[k], lw=0.8, label=LABEL[k])
        ax[1].step(t, st + off, where="post", color=COL[k], lw=1, label=LABEL[k])
    ax[0].axhline(1.5, color="#888888", lw=0.8, ls=":"); ax[0].set_ylim(-0.5, 15); ax[0].set_ylabel("S")
    ax[0].text(0.5, 1.7, "clear level 1.5", fontsize=7, color="#52514e")
    ax[1].set_yticks([0, 1, 2, 3]); ax[1].set_yticklabels(["QUIET", "NORMAL", "WARN", "ALARM"])
    ax[1].legend(fontsize=7, frameon=False, loc="center right"); ax[1].set_xlabel("Time (min)")
    for a in ax:
        for s, kind in ev:
            a.axvspan(s / 60, (s + sc.EVENT_WINDOW) / 60, color="#888888", alpha=0.10, lw=0)
    fig.suptitle("[SIM] Same indoor run (seed 0): v1 never returns to NORMAL after the first event; v2 recovers", fontsize=9)
    fig.tight_layout(); fig.savefig(out / "fig_v1_deadlock.png", dpi=200); plt.close(fig)

    X, ev = sc.scenario_humidity_step(3000, 2.0, 70.0)
    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(7.2, 3.6))
    t = np.arange(len(X)) / 60
    ax[0].plot(t, X[:, 0], color="#2a78d6", lw=0.8); ax[0].set_ylabel("Gas (mV)")
    for k, off in (("fused_v1", 0.08), ("fused", 0.0)):
        st, _ = run_detector(k, X)
        ax[1].step(t, st + off, where="post", color=COL[k], lw=1, label=LABEL[k])
    ax[1].set_yticks([0, 1, 2, 3]); ax[1].set_yticklabels(["QUIET", "NORMAL", "WARN", "ALARM"])
    ax[1].legend(fontsize=7, frameon=False); ax[1].set_xlabel("Time (min)")
    fig.suptitle("[SIM] 70 mV humidity step at t = 20 min: v1 latches, v2 alarms then relearns", fontsize=9)
    fig.tight_layout(); fig.savefig(out / "fig_humidity_step.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    main()
