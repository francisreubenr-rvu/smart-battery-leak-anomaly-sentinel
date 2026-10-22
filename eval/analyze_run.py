#!/usr/bin/env python3
"""Turn one or more captured .jsonl runs into the hardware results table. [HW]

usage:
  python analyze_run.py runs/*.jsonl --out ../results/hw/report.md

Metrics (same definitions as simulation/python/run_benchmarks.py):
  per marked event : armed at onset, reached WARN+/ALARM within 420 s, latency (s)
  per run          : ALARM onsets not within 420 s after a mark = false alarms
  timing           : firmware read time (ur) and detector time (ud), microseconds
  memory           : minimum free heap over the run
"""
import argparse
import json
from pathlib import Path

import numpy as np

LEVEL = {"QUIET": 0, "NORMAL": 1, "WARN": 2, "ALARM": 3}
WINDOW = 420
NEGATIVE = {"breath", "knock", "hand_heat", "humidity", "control"}


def load(path):
    samples, marks = [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if "st" in d:
            samples.append(d)
        elif "host_mark" in d:
            marks.append(d)
    return samples, marks


def analyse(path):
    S, M = load(path)
    if not S:
        return None
    ht = np.array([s["host_t"] for s in S])
    lv = np.array([LEVEL[s["st"]] for s in S])
    out = {"file": str(path), "samples": len(S), "hours": (ht[-1] - ht[0]) / 3600, "events": []}
    covered = np.zeros(len(S), bool)
    for m in M:
        i = int(np.searchsorted(ht, m["host_t"]))
        if i >= len(S):
            continue
        armed = i > 0 and lv[i - 1] == 1
        seg = lv[i:i + WINDOW]
        ia, iw = np.where(seg >= 3)[0], np.where(seg >= 2)[0]
        covered[i:i + WINDOW] = True
        out["events"].append({"label": m["host_mark"], "armed": bool(armed),
                              "alarm": bool(armed and len(ia)), "warn": bool(armed and len(iw)),
                              "lat_alarm_s": float(ht[i + ia[0]] - m["host_t"]) if armed and len(ia) else None,
                              "lat_warn_s": float(ht[i + iw[0]] - m["host_t"]) if armed and len(iw) else None})
    on = np.where(np.diff((lv >= 3).astype(int)) == 1)[0] + 1
    out["false_alarms"] = int(sum(1 for o in on if not covered[o]))
    ur = np.array([s.get("ur", np.nan) for s in S], float)
    ud = np.array([s.get("ud", np.nan) for s in S], float)
    out["read_us_med"], out["read_us_p99"] = float(np.nanmedian(ur)), float(np.nanpercentile(ur, 99))
    out["detect_us_med"], out["detect_us_p99"] = float(np.nanmedian(ud)), float(np.nanpercentile(ud, 99))
    out["heap_min"] = int(min(s.get("heap", 0) for s in S))
    out["faults"] = sorted({s.get("fault", "") for s in S} - {""})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="../results/hw/report.md")
    a = ap.parse_args()
    res = [r for r in (analyse(p) for p in a.runs) if r]
    ev = [e for r in res for e in r["events"]]
    hours = sum(r["hours"] for r in res)
    L = ["# [HW] Hardware results", "", f"Runs: {len(res)}, total {hours:.2f} h, {len(ev)} marked events.", "",
         "| Label | n | armed | reached ALARM | reached WARN+ | median latency to ALARM (s) |", "|---|---|---|---|---|---|"]
    for lab in sorted({e["label"] for e in ev}):
        E = [e for e in ev if e["label"] == lab]
        lat = [e["lat_alarm_s"] for e in E if e["lat_alarm_s"] is not None]
        L.append(f"| {lab}{' (control)' if lab in NEGATIVE else ''} | {len(E)} | {sum(e['armed'] for e in E)} | "
                 f"{sum(e['alarm'] for e in E)} | {sum(e['warn'] for e in E)} | "
                 f"{np.median(lat):.1f} |" if lat else
                 f"| {lab}{' (control)' if lab in NEGATIVE else ''} | {len(E)} | {sum(e['armed'] for e in E)} | "
                 f"{sum(e['alarm'] for e in E)} | {sum(e['warn'] for e in E)} | n/a |")
    fa = sum(r["false_alarms"] for r in res)
    L += ["", f"Unexplained ALARM onsets: {fa} in {hours:.2f} h = {fa / hours if hours else float('nan'):.2f} per hour.", "",
          "| Run | hours | read us (median / p99) | detect us (median / p99) | min free heap (B) | faults |",
          "|---|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {Path(r['file']).name} | {r['hours']:.2f} | {r['read_us_med']:.0f} / {r['read_us_p99']:.0f} | "
                 f"{r['detect_us_med']:.0f} / {r['detect_us_p99']:.0f} | {r['heap_min']} | {', '.join(r['faults']) or 'none'} |")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
