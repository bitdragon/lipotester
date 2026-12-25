#include "bench.h"

#include <math.h>

#include "ads1115.h"
#include "config.h"

using namespace cfg;

namespace {

constexpr uint16_t CFG_CELL = ads::config(ads::A0_A1, ads::FS_0V512);
constexpr uint16_t CFG_SUPPLY = ads::config(ads::A0_A1, ads::FS_1V024);
constexpr uint16_t CFG_CURRENT = ads::config(ads::A2_A3, ads::FS_0V256);

constexpr double lsb(ads::Range range) { return ads::fullScale(range) / 32768.0; }
constexpr double parallel(double a, double b) { return a * b / (a + b); }

// Input volts per ADC count. The ADC input loads the divider, which costs 1.3 % on the taps.
constexpr double CELL_V = lsb(ads::FS_0V512) * (R_DIV_TOP + R_DIV_CELL) / R_DIV_CELL *
                          (1 + 2 * parallel(R_DIV_TOP, R_DIV_CELL) / Z_FS_LOW);
constexpr double SUPPLY_V = lsb(ads::FS_1V024) * (R_DIV_TOP + R_DIV_PACK) / R_DIV_PACK *
                            (1 + parallel(R_DIV_TOP, R_DIV_PACK) / Z_FS_1V024);
constexpr double CURRENT_A = lsb(ads::FS_0V256) / R_SHUNT * (1 + 2 * R_SHUNT_SERIES / Z_FS_LOW);

constexpr int REST_ROUNDS = 16;

bool clipped(int16_t raw) { return raw >= 32767 || raw <= -32768; }

}  // namespace

const char *faultText(Fault f) {
  switch (f) {
    case Fault::None: return "ok";
    case Fault::Stopped: return "stopped by key press";
    case Fault::AdcMissing: return "ADC does not answer: check SDA, SCL, ADDR and 3.3 V";
    case Fault::AdcSlow: return "ADC conversion takes too long";
    case Fault::AdcRange: return "ADC input out of range: check dividers and tap wiring";
    case Fault::SupplyLow: return "supply below 4 V";
    case Fault::SupplyHigh: return "supply above 25.6 V";
    case Fault::RestCurrent:
      return "LOAD IS ON without FIRE: SWITCH THE SUPPLY OFF, both MOSFETs conduct";
    case Fault::OneShotStuck: return "one-shot output is high before the pulse";
    case Fault::OneShotMissing: return "one-shot did not start with FIRE";
    case Fault::OneShotShort: return "one-shot shorter than 13 ms";
    case Fault::OneShotLong: return "one-shot longer than 18 ms";
    case Fault::Retriggered: return "one-shot fired again while FIRE was held";
    case Fault::LockoutMissing: return "one-shot fired during the lockout";
    case Fault::LockoutShort: return "lockout shorter than 1.2 s";
    case Fault::LockoutLong: return "lockout longer than 2 s";
    case Fault::NoCurrent: return "no load current: check fuse, gate drive and shunt sense polarity";
    case Fault::Mosfet1On: return "MOSFET 1 stays on after FIRE went low";
    case Fault::Mosfet2On: return "current flows although the one-shot is off: check MOSFET 2";
    case Fault::Timing: return "conversion ended after the pulse, reading discarded";
  }
  return "?";
}

Fault Bench::fail(Fault f) {
  hal_.fire(false);
  nextShot_ = hal_.now() + LOCKOUT_WAIT_US;
  return f;
}

// The pack ADC measures either current or supply voltage, the cell ADC always the taps.
Fault Bench::startPair(bool current) {
  if (!hal_.adcStart(ADC_CELL, CFG_CELL)) return Fault::AdcMissing;
  if (!hal_.adcStart(ADC_PACK, current ? CFG_CURRENT : CFG_SUPPLY)) return Fault::AdcMissing;
  return Fault::None;
}

Fault Bench::readPair(bool current, Sample &out) {
  int16_t cell, pack;
  if (!hal_.adcRead(ADC_CELL, cell) || !hal_.adcRead(ADC_PACK, pack)) return Fault::AdcMissing;
  if (clipped(cell) || clipped(pack)) return Fault::AdcRange;
  out.cell = cell * CELL_V;
  out.pack = pack * (current ? CURRENT_A : SUPPLY_V);
  return Fault::None;
}

Fault Bench::convert(uint64_t start, bool current, Sample &out, uint64_t *done) {
  hal_.waitUntil(start);
  Fault f = startPair(current);
  if (f != Fault::None) return f;
  const uint64_t end = hal_.now() + CONVERSION_US;
  if (done) *done = end;
  hal_.waitUntil(end);
  return readPair(current, out);
}

Fault Bench::selfTest(uint32_t conversionUs[2]) {
  const uint8_t addr[2] = {ADC_CELL, ADC_PACK};
  for (int i = 0; i < 2; i++) {
    const uint64_t t0 = hal_.now();
    if (!hal_.adcStart(addr[i], CFG_CELL)) return Fault::AdcMissing;
    bool busy = true;
    while (busy) {
      if (!hal_.adcBusy(addr[i], busy)) return Fault::AdcMissing;
      if (hal_.now() - t0 > 3000) return Fault::AdcSlow;
    }
    conversionUs[i] = hal_.now() - t0;
  }
  return hal_.oneShot() ? Fault::OneShotStuck : Fault::None;
}

Fault Bench::rest(Rest &out) {
  out = Rest{};
  for (int i = 0; i < REST_ROUNDS; i++) {
    Sample a, b;
    Fault f = convert(hal_.now(), true, a);
    if (f == Fault::None) f = convert(hal_.now(), false, b);
    if (f != Fault::None) return f;
    out.cell += (a.cell + b.cell) / (2 * REST_ROUNDS);
    out.current += a.pack / REST_ROUNDS;
    out.supply += b.pack / REST_ROUNDS;
  }
  if (fabs(out.current) > I_OFF_MAX) return Fault::RestCurrent;
  if (out.supply < V_MIN) return Fault::SupplyLow;
  if (out.supply > V_MAX) return Fault::SupplyHigh;
  return Fault::None;
}

Fault Bench::ready() {
  hal_.fire(false);
  hal_.waitUntil(nextShot_);
  return hal_.oneShot() ? Fault::OneShotStuck : Fault::None;
}

Fault Bench::waitOneShotEnd(uint64_t t0, uint32_t &widthUs) {
  while (hal_.oneShot()) {
    if (hal_.now() - t0 > ONESHOT_MAX_US) return Fault::OneShotLong;
    hal_.waitUntil(hal_.now() + 20);
  }
  widthUs = hal_.now() - t0;
  return widthUs < ONESHOT_MIN_US ? Fault::OneShotShort : Fault::None;
}

Fault Bench::shot(Shot &out) {
  out = Shot{};
  Fault f = ready();
  if (f == Fault::None) f = rest(out.rest);
  if (f != Fault::None) return fail(f);

  const uint64_t t0 = hal_.now();
  hal_.fire(true, CUTOFF_US);
  hal_.waitUntil(t0 + 100);
  if (!hal_.oneShot()) return fail(Fault::OneShotMissing);

  // Current, supply, current: a linear supply droop cancels in the averages.
  Sample s[3];
  uint64_t done;
  for (int i = 0; i < 2; i++) {
    f = convert(t0 + SLOT_US[i], i != 1, s[i]);
    if (f != Fault::None) return fail(f);
  }
  hal_.waitUntil(t0 + SLOT_US[2]);
  f = startPair(true);
  done = hal_.now() + CONVERSION_US;
  if (f != Fault::None) return fail(f);
  hal_.waitUntil(t0 + PULSE_US);
  hal_.fire(false);
  if (done > t0 + PULSE_US) return fail(Fault::Timing);
  f = readPair(true, s[2]);
  if (f != Fault::None) return fail(f);

  // MOSFET 2 is still on: current now means MOSFET 1 did not switch off.
  Sample off;
  f = convert(hal_.now(), true, off);
  if (f != Fault::None) return fail(f);
  const bool judged = hal_.oneShot();
  const bool mosfet1On = judged && fabs(off.pack) > I_OFF_MAX;
  f = waitOneShotEnd(t0, out.oneShotUs);
  nextShot_ = hal_.now() + LOCKOUT_WAIT_US;
  if (mosfet1On) return fail(Fault::Mosfet1On);
  if (f != Fault::None) return fail(f);

  // Lockout: MOSFET 1 alone must not carry current, and the one-shot must stay off.
  const uint64_t t1 = hal_.now() + 1000;
  hal_.waitUntil(t1);
  hal_.fire(true, CUTOFF_US);
  Sample alone;
  f = convert(t1 + 500, true, alone);
  const bool refired = hal_.oneShot();
  hal_.fire(false);
  if (f != Fault::None) return fail(f);
  if (refired) return fail(Fault::LockoutMissing);
  if (fabs(alone.pack) > I_OFF_MAX) return fail(Fault::Mosfet2On);

  out.cell = (s[0].cell + s[1].cell + s[2].cell) / 3;
  out.current = (s[0].pack + s[2].pack) / 2;
  out.supply = s[1].pack;
  const double di = out.current - out.rest.current;
  if (di < I_ON_MIN) return Fault::NoCurrent;

  // At rest both taps carry the same voltage, so a reading there is divider mismatch. It scales
  // with the tap voltage, which sags in the pulse. Only valid for a resistor, not for a cell.
  const double mismatch = out.rest.cell * out.supply / out.rest.supply;
  out.r = (mismatch - out.cell) / di;
  out.path = out.supply / di;
  return Fault::None;
}

Fault Bench::series(int n, Series &out, void (*onShot)(int, const Shot &)) {
  out = Series{};
  const int edge = n >= 10 ? 5 : 1;
  double m2 = 0, first = 0, last = 0;
  for (int i = 0; i < n; i++) {
    if (hal_.stopRequested()) return Fault::Stopped;
    Shot s;
    const Fault f = shot(s);
    if (f != Fault::None) return f;
    if (onShot) onShot(i + 1, s);
    const double d = s.r - out.mean;
    out.n = i + 1;
    out.mean += d / out.n;
    m2 += d * (s.r - out.mean);
    if (i == 0 || s.current < out.minCurrent) out.minCurrent = s.current;
    if (i < edge) first += s.path / edge;
    if (i >= n - edge) last += s.path / edge;
  }
  out.sd = out.n > 1 ? sqrt(m2 / (out.n - 1)) : 0;
  out.pathDrift = last / first - 1;
  return Fault::None;
}

// FIRE stays high for 2.5 s. The one-shot must end the pulse and must not start another one, not
// even when the lockout runs out.
Fault Bench::holdTest(uint32_t &oneShotUs) {
  oneShotUs = 0;
  Rest r;
  Fault f = ready();
  if (f == Fault::None) f = rest(r);
  if (f != Fault::None) return fail(f);

  const uint64_t t0 = hal_.now();
  hal_.fire(true);
  hal_.waitUntil(t0 + 100);
  if (!hal_.oneShot()) return fail(Fault::OneShotMissing);
  Sample s;
  f = convert(t0 + 5000, true, s);
  if (f != Fault::None) return fail(f);
  if (s.pack < I_OFF_MAX) return fail(Fault::NoCurrent);
  f = waitOneShotEnd(t0, oneShotUs);
  if (f != Fault::None) return fail(f);

  hal_.waitUntil(hal_.now() + 1000);
  while (hal_.now() - t0 < 2500000) {
    if (hal_.oneShot()) return fail(Fault::Retriggered);
    f = convert(hal_.now(), true, s);
    if (f != Fault::None) return fail(f);
    if (fabs(s.pack) > I_OFF_MAX) return fail(hal_.oneShot() ? Fault::Retriggered : Fault::Mosfet2On);
  }
  return fail(Fault::None);
}

// FIRE toggles every 4 ms for 5 s, faster than the one-shot runs out. A retriggerable one-shot
// would stay on.
Fault Bench::burstTest(int &pulses, uint32_t &longestUs) {
  pulses = 0;
  longestUs = 0;
  Rest r;
  Fault f = ready();
  if (f == Fault::None) f = rest(r);
  if (f != Fault::None) return fail(f);

  const uint64_t t0 = hal_.now();
  uint64_t rise = 0, lastFall = 0, nextToggle = t0;
  bool level = false, before = false;
  while (hal_.now() - t0 < 5000000) {
    if (hal_.now() >= nextToggle) {
      level = !level;
      hal_.fire(level, CUTOFF_US);
      nextToggle += 4000;
    }
    const bool q = hal_.oneShot();
    const uint64_t t = hal_.now();
    if (q && !before) {
      if (pulses && t - lastFall < LOCKOUT_MIN_US) return fail(Fault::LockoutShort);
      rise = t;
      pulses++;
    }
    if (q && t - rise > ONESHOT_MAX_US) return fail(Fault::OneShotLong);
    if (!q && before) {
      lastFall = t;
      if (t - rise > longestUs) longestUs = t - rise;
    }
    before = q;
    hal_.waitUntil(t + 50);
  }
  fail(Fault::None);
  return pulses ? Fault::None : Fault::OneShotMissing;
}

// Tries to fire every 20 ms after a pulse and reports when the one-shot answers again.
Fault Bench::lockoutTest(uint32_t &lockoutUs) {
  lockoutUs = 0;
  Rest r;
  Fault f = ready();
  if (f == Fault::None) f = rest(r);
  if (f != Fault::None) return fail(f);

  const uint64_t t0 = hal_.now();
  hal_.fire(true, 1000);
  hal_.waitUntil(t0 + 100);
  if (!hal_.oneShot()) return fail(Fault::OneShotMissing);
  hal_.fire(false);
  uint32_t width;
  f = waitOneShotEnd(t0, width);
  if (f != Fault::None) return fail(f);
  const uint64_t end = hal_.now();
  while (hal_.now() - end < LOCKOUT_WAIT_US) {
    hal_.waitUntil(hal_.now() + 20000);
    hal_.fire(true, 1000);
    hal_.waitUntil(hal_.now() + 100);
    const bool q = hal_.oneShot();
    hal_.fire(false);
    if (q) {
      lockoutUs = hal_.now() - end;
      return fail(lockoutUs < LOCKOUT_MIN_US ? Fault::LockoutShort : Fault::None);
    }
  }
  return fail(Fault::LockoutLong);
}
