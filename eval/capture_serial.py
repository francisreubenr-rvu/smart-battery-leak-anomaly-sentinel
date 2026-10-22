#!/usr/bin/env python3
"""Record the firmware's 1 Hz JSON stream to a .jsonl file for later analysis.

usage:
  python capture_serial.py --port COM5 --out runs/2026-11-02_null_1.jsonl
  python capture_serial.py --port /dev/ttyUSB0 --out runs/events_1.jsonl

While it runs, type a label and press Enter to mark an event start, for example
  gas | force | both | breath | knock | hand_heat | humidity
The mark is sent to the board ("m <label>"), so it is also written to the on-device
CSV log, and it is recorded here with the host timestamp. Ctrl+C stops the capture.
"""
import argparse
import json
import sys
import threading
import time

import serial  # pip install pyserial


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ser = serial.Serial(a.port, a.baud, timeout=1)
    f = open(a.out, "a", encoding="utf-8")
    stop = threading.Event()

    def keyboard():
        for line in sys.stdin:
            label = line.strip().replace(",", " ")
            if not label:
                continue
            ser.write(f"m {label}\n".encode())
            f.write(json.dumps({"host_t": time.time(), "host_mark": label}) + "\n")
            f.flush()
            print(f"  marked: {label}")
        stop.set()

    threading.Thread(target=keyboard, daemon=True).start()
    print(f"recording {a.port} -> {a.out}; type a label + Enter to mark an event, Ctrl+C to stop")
    n = 0
    try:
        while not stop.is_set():
            raw = ser.readline().decode("utf-8", "replace").strip()
            if not raw.startswith("{"):
                continue
            try:
                d = json.loads(raw)
            except json.JSONDecodeError:
                continue
            d["host_t"] = time.time()
            f.write(json.dumps(d) + "\n")
            n += 1
            if "st" in d and n % 10 == 0:
                print(f"  t={d['t']:>6}s  {d['st']:<6}  S={d['S']:.2f}  z={d['z']}")
    except KeyboardInterrupt:
        pass
    f.close()
    print(f"saved {n} samples")


if __name__ == "__main__":
    main()
