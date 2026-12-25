#include <stdio.h>

#include "../firmware/phase2_breadboard/bench.h"
#include "sim.h"

static int failures = 0;

#define CHECK(cond) \
  do { \
    if (!(cond)) { printf("%s:%d: %s\n", __func__, __LINE__, #cond); failures++; } \
  } while (0)

static void expectShot(const char *name, const Circuit &c, Fault want, double maxOn = 0.0185) {
  Sim sim(c);
  Bench bench(sim);
  Shot s;
  const Fault got = bench.shot(s);
  sim.pass(0.05);
  if (got != want || sim.pin || sim.longestOn > maxOn) {
    printf("%s: got '%s', load on for %.1f ms\n", name, faultText(got), sim.longestOn * 1e3);
    failures++;
  }
}

static Series measure(const Circuit &c, int n) {
  Sim sim(c);
  Bench bench(sim);
  Series s;
  const Fault f = bench.series(n, s);
  if (f != Fault::None) { printf("series: %s\n", faultText(f)); failures++; }
  return s;
}

static void testConfigWords() {
  // Worked out by hand from the register table in the datasheet
  CHECK(ads::config(ads::A0_A1, ads::FS_0V512) == 0x89E3);
  CHECK(ads::config(ads::A0_A1, ads::FS_1V024) == 0x87E3);
  CHECK(ads::config(ads::A2_A3, ads::FS_0V256) == 0xBBE3);
}

static void testResistor() {
  Circuit c;
  Series s = measure(c, 10);
  printf("10 mOhm, 22 V: %.3f mOhm, sd %.3f\n", s.mean * 1e3, s.sd * 1e3);
  CHECK(fabs(s.mean / c.dut - 1) < 0.005);
  CHECK(s.sd / s.mean < 0.01);

  c.supply = 12;
  s = measure(c, 10);
  printf("10 mOhm, 12 V: %.3f mOhm, sd %.3f\n", s.mean * 1e3, s.sd * 1e3);
  CHECK(fabs(s.mean / c.dut - 1) < 0.01);

  c.dut = 0.002;
  c.supply = 25;
  s = measure(c, 10);
  CHECK(fabs(s.mean / c.dut - 1) < 0.02);
}

// Weak supply and the worst 0.1 % divider pair: 5 % sag at once, then 3 % droop in 10 ms.
static void testSagAndMismatch() {
  Circuit c;
  c.sourceR = 0.25;
  c.droopPerSecond = 3;
  c.topP = 1.001;
  c.topN = 0.999;
  const Series s = measure(c, 10);
  printf("weak supply, 0.2 %% divider mismatch: %.3f mOhm\n", s.mean * 1e3);
  CHECK(fabs(s.mean / c.dut - 1) < 0.02);
}

static void testFaults() {
  Circuit c;
  expectShot("healthy", c, Fault::None);
  c = {}; c.adcMissing = true; expectShot("no adc", c, Fault::AdcMissing);
  c = {}; c.supply = 3; expectShot("low supply", c, Fault::SupplyLow);
  c = {}; c.supply = 26; expectShot("high supply", c, Fault::SupplyHigh);
  c = {}; c.oneShotDead = true; expectShot("dead one-shot", c, Fault::OneShotMissing);
  c = {}; c.pulse = 0.011; expectShot("short one-shot", c, Fault::OneShotShort);
  c = {}; c.pulse = 0.030; expectShot("long one-shot", c, Fault::OneShotLong);
  c = {}; c.mosfet1Short = true; expectShot("mosfet 1 shorted", c, Fault::Mosfet1On);
  c = {}; c.mosfet2Short = true; expectShot("mosfet 2 shorted", c, Fault::Mosfet2On);
  c = {}; c.lockoutOpen = true; expectShot("no lockout", c, Fault::LockoutMissing);
  c = {}; c.loadR = 1e6; expectShot("open load", c, Fault::NoCurrent);
  c = {}; c.i2cByte = 90e-6; expectShot("slow bus", c, Fault::Timing);
  c = {}; c.mosfet1Short = c.mosfet2Short = true;
  expectShot("both shorted", c, Fault::RestCurrent, 1e9);
}

static void testSwappedTaps() {
  Circuit c;
  c.swapTaps = true;
  CHECK(measure(c, 2).mean < 0);
}

static Fault hold(const Circuit &c, double &longest) {
  Sim sim(c);
  Bench bench(sim);
  uint32_t us;
  const Fault f = bench.holdTest(us);
  longest = sim.longestOn;
  CHECK(!sim.pin);
  return f;
}

static Fault burst(const Circuit &c, int &pulses) {
  Sim sim(c);
  Bench bench(sim);
  uint32_t us;
  const Fault f = bench.burstTest(pulses, us);
  CHECK(!sim.pin);
  return f;
}

static void testProtection() {
  Circuit c;
  double on;
  int pulses;
  uint32_t us;
  CHECK(hold(c, on) == Fault::None && on < 0.016);
  CHECK(burst(c, pulses) == Fault::None && pulses == 4);
  {
    Sim sim(c);
    Bench bench(sim);
    CHECK(bench.lockoutTest(us) == Fault::None && us > 1500000 && us < 1650000);
  }
  c = {}; c.mosfet2Short = true;
  CHECK(hold(c, on) == Fault::Mosfet2On && on < 0.03);
  c = {}; c.retriggerable = true;
  CHECK(burst(c, pulses) == Fault::OneShotLong);
  c = {}; c.lockoutOpen = true;
  CHECK(burst(c, pulses) == Fault::LockoutShort);
}

static void testSelfTest() {
  Sim sim;
  Bench bench(sim);
  uint32_t us[2];
  CHECK(bench.selfTest(us) == Fault::None);
  CHECK(us[0] > 1000 && us[0] < 1500);
}

int main() {
  testConfigWords();
  testResistor();
  testSagAndMismatch();
  testFaults();
  testSwappedTaps();
  testProtection();
  testSelfTest();
  printf(failures ? "%d FAILED\n" : "all tests passed\n", failures);
  return failures != 0;
}
