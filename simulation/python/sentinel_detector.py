"""Python mirror of firmware/sentinel/detector.h.

Every arithmetic step follows the C++ order of operations so that the two
implementations agree to floating-point precision. tests/test_equivalence.py
feeds the same traces through both and checks states and scores.

Authors: Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan, Vivek Gowda BN
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

QUIET, NORMAL, WARN, ALARM = 0, 1, 2, 3
STATE_NAME = ["QUIET", "NORMAL", "WARN", "ALARM"]
NCH = 3


@dataclass
class Params:
    quiet_samples: int = 90
    alpha: float = 0.01
    alpha_frozen: float = 0.002
    adapt_only_in_normal: bool = False
    z_freeze: float = 2.0
    dmax: tuple = (5.0, 5.0, 0.02)
    sigmin: tuple = (8.0, 8.0, 0.5)
    w: tuple = (0.45, 0.35, 0.20)
    s_warn: float = 2.0
    s_trip: float = 3.5
    s_clear: float = 1.5
    z_co: float = 3.0
    n_on: int = 3
    n_off: int = 10
    # Python-only ablation switches (not in detector.h; defaults reproduce the firmware)
    adapt: bool = True          # False = static boot baseline (ablation / hobby baseline)
    co_rule: bool = True        # False = disable gas+force co-occurrence rule

    @staticmethod
    def v1():
        """Original synopsis specification (mirrors Params::v1() in detector.h)."""
        return Params(alpha_frozen=0.0, adapt_only_in_normal=True, sigmin=(8.0, 8.0, 0.07))


@dataclass
class Channel:
    n: float = 0.0
    m: float = 0.0
    M2: float = 0.0
    mu: float = 0.0
    var: float = 0.0
    x: float = 0.0
    z: float = 0.0


class Detector:
    def __init__(self, p: Params | None = None):
        self.p = p or Params()
        self.ch = [Channel() for _ in range(NCH)]
        self.state = QUIET
        self.S = 0.0
        self.co = False
        self.on_cnt = 0
        self.off_cnt = 0
        self.samples = 0

    # -- internals mirror detector.h --
    def _welford(self, c: Channel):
        c.n += 1.0
        d = c.x - c.m
        c.m += d / c.n
        c.M2 += d * (c.x - c.m)

    def _seal(self, c: Channel, i: int):
        c.mu = c.m
        c.var = c.M2 / (c.n - 1.0) if c.n > 1.0 else 0.0
        f = self.p.sigmin[i] * self.p.sigmin[i]
        if c.var < f:
            c.var = f

    def _ew(self, c: Channel, i: int, a: float, update_var: bool):
        d = c.x - c.mu
        step = a * d
        lo, hi = -self.p.dmax[i], self.p.dmax[i]
        step = lo if step < lo else (hi if step > hi else step)
        c.mu += step
        if update_var:
            c.var = (1.0 - a) * (c.var + a * d * d)
        f = self.p.sigmin[i] * self.p.sigmin[i]
        if c.var < f:
            c.var = f

    def step(self, x) -> bool:
        p = self.p
        self.samples += 1
        for i in range(NCH):
            self.ch[i].x = float(x[i])

        if self.state == QUIET:
            for c in self.ch:
                self._welford(c)
            if self.samples >= p.quiet_samples:
                for i, c in enumerate(self.ch):
                    self._seal(c, i)
                self.state = NORMAL
                return True
            return False

        S = 0.0
        for i, c in enumerate(self.ch):
            sd = math.sqrt(c.var)
            c.z = (c.x - c.mu) / (sd if sd > p.sigmin[i] else p.sigmin[i])
            S += p.w[i] * (c.z if c.z > 0.0 else 0.0)
        self.S = S
        self.co = p.co_rule and (self.ch[0].z > p.z_co) and (self.ch[1].z > p.z_co)

        if S >= p.s_warn or self.co:
            self.off_cnt = 0
            if self.on_cnt < 255:
                self.on_cnt += 1
        else:
            self.on_cnt = 0
        if S < p.s_clear:
            if self.off_cnt < 255:
                self.off_cnt += 1
        else:
            self.off_cnt = 0

        nxt = self.state
        if self.on_cnt >= p.n_on and (S >= p.s_trip or self.co):
            nxt = ALARM
        elif self.on_cnt >= p.n_on and self.state == NORMAL:
            nxt = WARN
        if nxt != NORMAL and self.off_cnt >= p.n_off:
            nxt = NORMAL
        changed = nxt != self.state
        self.state = nxt

        if p.adapt and (self.state == NORMAL or not p.adapt_only_in_normal):
            for i, c in enumerate(self.ch):
                if abs(c.z) < p.z_freeze:
                    self._ew(c, i, p.alpha, True)
                elif p.alpha_frozen > 0.0:
                    self._ew(c, i, p.alpha_frozen, False)
        return changed


    def rebaseline(self):
        self.ch = [Channel() for _ in range(NCH)]
        self.state = QUIET
        self.S = 0.0
        self.co = False
        self.on_cnt = self.off_cnt = 0
        self.samples = 0


def run(X, p: Params | None = None):
    """Run a detector over an (n, 3) array. Returns (states, scores, z) lists."""
    d = Detector(p)
    states, scores, zs = [], [], []
    for row in X:
        d.step(row)
        states.append(d.state)
        scores.append(d.S)
        zs.append([c.z for c in d.ch])
    return states, scores, zs
