// detector.h
// Smart Battery Leak and Anomaly Sentinel: portable detection core.
//
// This header has no Arduino dependency on purpose. The same file is compiled
// into the ESP32 firmware and into the host test harness (tests/host_harness.cpp),
// and simulation/python/sentinel_detector.py mirrors it line for line. The
// equivalence test (tests/test_equivalence.py) proves all three agree.
//
// Pipeline per sample (1 Hz):
//   QUIET window : Welford online mean/variance per channel
//   seal         : baseline mu, var (variance floored at sigma_min^2)
//   z-score      : z_i = (x_i - mu_i) / max(sigma_i, sigma_min_i)
//   fusion       : S = sum_i w_i * max(0, z_i)      (one-sided: faults only raise signals)
//   state machine: NORMAL -> WARN -> ALARM with debounce (nOn) and hysteresis (sClear, nOff)
//   baseline     : exponentially weighted update, drift-clamped, per channel: rate alpha while
//                  |z| < zFreeze, slow relearn rate alphaFrozen while the channel is anomalous.
//
// Revision history (see process/PROCESS_LOG.md, step 9):
//   v1 (synopsis spec): baseline updated only in NORMAL, frozen channels never relearn,
//       temperature sigma floor 0.07 C. Simulation showed v1 deadlocks: after the first
//       alarm, background drift on the frozen baseline keeps S above sClear, so the state
//       never returns to NORMAL. Temperature alone could also trip ALARM (2 C hand heat).
//   v2 (default here): per-channel freeze in every non-QUIET state, slow relearn
//       (alphaFrozen = 0.002, ~8 min time constant), temperature floor 0.5 C (DS18B20
//       accuracy), operator re-baseline via rebaseline(). Set Params::v1() to reproduce v1.
//
// Authors: Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan, Vivek Gowda BN
#pragma once
#include <math.h>
#include <stdint.h>

namespace sentinel {

constexpr int NCH = 3;              // 0 = gas (mV), 1 = force (mV), 2 = temperature (degC)
enum State : uint8_t { QUIET = 0, NORMAL = 1, WARN = 2, ALARM = 3 };
static const char* const STATE_NAME[] = {"QUIET", "NORMAL", "WARN", "ALARM"};

struct Params {
  uint32_t quietSamples = 90;       // boot quiet window, samples (90 s at 1 Hz)
  double alpha = 0.01;              // EW baseline rate; time constant ~ 1/alpha samples
  double alphaFrozen = 0.002;       // slow relearn while |z| >= zFreeze (0 = never relearn)
  bool adaptOnlyInNormal = false;   // v1 behaviour: freeze every channel outside NORMAL
  double zFreeze = 2.0;             // freeze a channel's baseline above this |z|
  double dmax[NCH] = {5.0, 5.0, 0.02};    // max baseline step per sample (drift clamp)
  double sigmin[NCH] = {8.0, 8.0, 0.5};   // sigma floors: ADC noise, ADC noise, DS18B20 accuracy
  double w[NCH] = {0.45, 0.35, 0.20};     // fusion weights: gas, force, temp
  double sWarn = 2.0, sTrip = 3.5, sClear = 1.5;
  double zCo = 3.0;                 // co-occurrence rule: z_gas > zCo AND z_force > zCo -> ALARM
  uint8_t nOn = 3, nOff = 10;       // debounce on, hysteresis off (samples)

  // Original synopsis specification, kept for the ablation study.
  static Params v1() {
    Params p;
    p.alphaFrozen = 0.0;
    p.adaptOnlyInNormal = true;
    p.sigmin[2] = 0.07;
    return p;
  }
};

struct Channel {
  double n = 0, m = 0, M2 = 0;      // Welford accumulators (quiet window only)
  double mu = 0, var = 0;           // live baseline
  double x = 0, z = 0;              // last sample and its z-score
};

inline double clampd(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline double maxd(double a, double b) { return a > b ? a : b; }

class Detector {
 public:
  explicit Detector(const Params& p = Params()) : p_(p) {}

  // Feed one sample per channel. Returns true when the state changed.
  bool step(const double x[NCH]) {
    samples_++;
    for (int i = 0; i < NCH; i++) ch_[i].x = x[i];

    if (state_ == QUIET) {
      for (int i = 0; i < NCH; i++) welford(ch_[i]);
      if (samples_ >= p_.quietSamples) {
        for (int i = 0; i < NCH; i++) seal(ch_[i], i);
        state_ = NORMAL;
        return true;
      }
      return false;
    }

    // z-scores and one-sided weighted fusion
    S_ = 0.0;
    for (int i = 0; i < NCH; i++) {
      ch_[i].z = (ch_[i].x - ch_[i].mu) / maxd(sqrt(ch_[i].var), p_.sigmin[i]);
      S_ += p_.w[i] * maxd(0.0, ch_[i].z);
    }
    co_ = (ch_[0].z > p_.zCo) && (ch_[1].z > p_.zCo);

    // debounce counters
    if (S_ >= p_.sWarn || co_) { offCnt_ = 0; if (onCnt_ < 255) onCnt_++; }
    else onCnt_ = 0;
    if (S_ < p_.sClear) { if (offCnt_ < 255) offCnt_++; }
    else offCnt_ = 0;

    // state machine
    State next = state_;
    if (onCnt_ >= p_.nOn && (S_ >= p_.sTrip || co_)) next = ALARM;
    else if (onCnt_ >= p_.nOn && state_ == NORMAL) next = WARN;
    if (next != NORMAL && offCnt_ >= p_.nOff) next = NORMAL;
    bool changed = (next != state_);
    state_ = next;

    // baseline adaptation, per channel. Quiet channels track drift at alpha; an
    // anomalous channel relearns only at the slow alphaFrozen rate.
    if (state_ == NORMAL || !p_.adaptOnlyInNormal) {
      for (int i = 0; i < NCH; i++) {
        if (fabs(ch_[i].z) < p_.zFreeze) ewUpdate(ch_[i], i, p_.alpha, true);
        else if (p_.alphaFrozen > 0.0) ewUpdate(ch_[i], i, p_.alphaFrozen, false);
      }
    }
    return changed;
  }

  // Operator re-baseline (long press on the ACK button): forget everything and
  // re-enter the quiet window. Used after a confirmed benign shift.
  void rebaseline() {
    for (int i = 0; i < NCH; i++) ch_[i] = Channel();
    state_ = QUIET;
    S_ = 0.0;
    co_ = false;
    onCnt_ = offCnt_ = 0;
    samples_ = 0;
  }

  State state() const { return state_; }
  double score() const { return S_; }
  bool coOccurrence() const { return co_; }
  const Channel& channel(int i) const { return ch_[i]; }
  uint32_t samples() const { return samples_; }
  const Params& params() const { return p_; }

 private:
  void welford(Channel& c) {
    c.n += 1.0;
    double d = c.x - c.m;
    c.m += d / c.n;
    c.M2 += d * (c.x - c.m);
  }
  void seal(Channel& c, int i) {
    c.mu = c.m;
    c.var = (c.n > 1.0) ? c.M2 / (c.n - 1.0) : 0.0;
    double f = p_.sigmin[i] * p_.sigmin[i];
    if (c.var < f) c.var = f;
  }
  // Mean always moves (drift-limited). Variance is updated only for a quiet channel:
  // feeding anomalous deviations into the variance would inflate sigma and hide the
  // very anomaly being relearned (found in simulation, see PROCESS_LOG step 10).
  void ewUpdate(Channel& c, int i, double a, bool updateVar) {
    double d = c.x - c.mu;
    c.mu += clampd(a * d, -p_.dmax[i], p_.dmax[i]);   // drift-limited step
    if (updateVar) c.var = (1.0 - a) * (c.var + a * d * d);   // EW variance (Finch 2009 form)
    double f = p_.sigmin[i] * p_.sigmin[i];
    if (c.var < f) c.var = f;
  }

  Params p_;
  Channel ch_[NCH];
  State state_ = QUIET;
  double S_ = 0.0;
  bool co_ = false;
  uint8_t onCnt_ = 0, offCnt_ = 0;
  uint32_t samples_ = 0;
};

}  // namespace sentinel
