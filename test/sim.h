// Simulated breadboard. The one-shot is modelled at pin level, so the tests also check that the
// CD74HC4538 wiring in docs/phase2-breadboard.md does what the firmware expects.
#pragma once
#include <math.h>

#include <random>

#include "../firmware/phase2_breadboard/ads1115.h"
#include "../firmware/phase2_breadboard/config.h"
#include "../firmware/phase2_breadboard/hal.h"

// One half of a CD74HC4538: A rising while B is high, or B falling while A is low, starts a pulse
// and restarts a running one. RESET low ends it.
struct Hc4538 {
  double width;
  bool q = false;
  bool armed = true;
  double left = 0;
  void step(bool a, bool b, bool reset, double dt) {
    const bool trigger = a || !b;
    if (!reset) {
      q = false;
    } else if (trigger && !armed) {
      q = true;
      left = width;
    } else if (q && (left -= dt) <= 0) {
      q = false;
    }
    armed = trigger;
  }
};

struct Circuit {
  double supply = 22, sourceR = 0.05, loadR = 4.7, dut = 0.010, leadR = 0.08;
  double droopPerSecond = 0;       // relative fall of the supply while loaded
  double topP = 1, topN = 1;       // divider errors, 1.001 = +0.1 %
  double pulse = 0.0154, lockout = 1.55;
  double noise = 1;                // times the datasheet value
  double conversion = 1.0 / 860;
  double i2cByte = 23e-6;
  bool mosfet1Short = false, mosfet2Short = false;
  bool oneShotDead = false, lockoutOpen = false, retriggerable = false, swapTaps = false;
  bool adcMissing = false;
};

struct Sim : Hal {
  explicit Sim(Circuit circuit = {}) : c(circuit), pulse{c.pulse}, lock{c.lockout} {}

  Circuit c;
  Hc4538 pulse, lock;
  double t = 0, amps = 0, onTime = 0, longestOn = 0, loaded = 0;
  bool pin = false;
  double cutoffAt = -1;
  double tapP = 0, tapN = 0, pack = 0;  // after the RC filters, at the ADC inputs
  std::mt19937 rng{1};

  struct Adc {
    uint16_t config = 0;
    double start = -1, sum = 0;
    int count = 0;
    int16_t result = 0;
  } cell, supplyAdc;

  static constexpr double DT = 10e-6;

  void step() {
    if (cutoffAt >= 0 && t >= cutoffAt) { pin = false; cutoffAt = -1; }
    // Two passes, so that a pulse end reaches the lockout and its reset in the same step.
    for (int i = 0; i < 2; i++) {
      const double dt = i ? 0 : DT;
      if (!c.oneShotDead) pulse.step(pin, c.retriggerable || !pulse.q, c.lockoutOpen || !lock.q, dt);
      lock.step(false, pulse.q, true, dt);
    }
    const bool on = (pin || c.mosfet1Short) && (pulse.q || c.mosfet2Short);
    loaded = on ? loaded + DT : 0;
    const double source = c.supply * (1 - c.droopPerSecond * loaded);
    // 0.4 V is the series Schottky diode
    amps = on ? (source - 0.4) / (c.sourceR + c.dut + c.leadR + c.loadR + cfg::R_SHUNT + 0.01) : 0;
    onTime = on ? onTime + DT : 0;
    if (onTime > longestOn) longestOn = onTime;

    const double v = source - amps * c.sourceR;
    const double p = v - (c.swapTaps ? 0 : amps * c.dut), n = v - (c.swapTaps ? amps * c.dut : 0);
    const auto divide = [](double in, double top, double bottom) { return in * bottom / (top + bottom); };
    const double tau = 1 / (1 / cfg::R_DIV_TOP + 1 / cfg::R_DIV_CELL) * 100e-9;
    const double k = t == 0 ? 1 : 1 - exp(-DT / tau);
    tapP += (divide(p, cfg::R_DIV_TOP * c.topP, cfg::R_DIV_CELL) - tapP) * k;
    tapN += (divide(n, cfg::R_DIV_TOP * c.topN, cfg::R_DIV_CELL) - tapN) * k;
    pack += (divide(v, cfg::R_DIV_TOP, cfg::R_DIV_PACK) - pack) * k;
    convert(cell, true);
    convert(supplyAdc, false);
    t += DT;
  }

  void convert(Adc &a, bool isCell) {
    if (a.start < 0) return;
    const double source = 1 / (1 / cfg::R_DIV_TOP + 1 / cfg::R_DIV_CELL);
    const double packR = 1 / (1 / cfg::R_DIV_TOP + 1 / cfg::R_DIV_PACK);
    double in, full;
    if (isCell) {
      in = (tapP - tapN) * 710e3 / (710e3 + 2 * source);
      full = 0.512;
    } else if (((a.config >> 12) & 7) == ads::A0_A1) {
      in = pack * 2.4e6 / (2.4e6 + packR);
      full = 1.024;
    } else {
      in = amps * cfg::R_SHUNT * 710e3 / (710e3 + 2 * cfg::R_SHUNT_SERIES);
      full = 0.256;
    }
    a.sum += in;
    a.count++;
    if (t - a.start < c.conversion) return;
    const double lsb = full / 32768;
    std::normal_distribution<double> noise(0, c.noise + 1e-12);
    const double raw = round(a.sum / a.count / lsb + noise(rng) + 2 /* offset */);
    a.result = raw > 32767 ? 32767 : raw < -32768 ? -32768 : int16_t(raw);
    a.start = -1;
  }

  void pass(double seconds) { for (const double end = t + seconds; t < end;) step(); }

  uint64_t now() override { return uint64_t(t * 1e6); }
  void waitUntil(uint64_t us) override { do step(); while (t * 1e6 < us); }
  void fire(bool on, uint32_t cutoffUs = 0) override {
    pin = on;
    cutoffAt = on && cutoffUs ? t + cutoffUs * 1e-6 : -1;
  }
  bool oneShot() override { return pulse.q; }
  Adc &adc(uint8_t addr) { return addr == cfg::ADC_CELL ? cell : supplyAdc; }
  bool adcStart(uint8_t addr, uint16_t config) override {
    pass(4 * c.i2cByte);
    if (c.adcMissing) return false;
    adc(addr) = Adc{config, t, 0, 0, adc(addr).result};
    return true;
  }
  bool adcRead(uint8_t addr, int16_t &raw) override {
    pass(5 * c.i2cByte);
    raw = adc(addr).result;
    return !c.adcMissing;
  }
  bool adcBusy(uint8_t addr, bool &busy) override {
    pass(5 * c.i2cByte);
    busy = adc(addr).start >= 0;
    return !c.adcMissing;
  }
  bool stopRequested() override { return false; }
};
