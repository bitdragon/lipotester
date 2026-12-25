// Commands over USB serial.
#include <Arduino.h>

#include "bench.h"
#include "config.h"
#include "hal_esp32.h"

static HalEsp32 hal;
static Bench bench(hal);
static double known = 0.010;  // ohms, resistor under test

static bool report(Fault f) {
  if (f == Fault::None) return true;
  Serial.printf("FAIL: %s\n", faultText(f));
  return false;
}

static void help() {
  Serial.println(
      "adc        check both ADC modules and the one-shot output\n"
      "rest       supply, current and tap voltage, no pulse\n"
      "hold       hold FIRE high for 2.5 s: the one-shot must end the pulse\n"
      "burst      toggle FIRE for 5 s: the one-shot must not stay on\n"
      "lockout    measure the lockout time\n"
      "r [n]      measure the resistor under test with n pulses (default 10)\n"
      "soak [n]   n pulses through the load resistor (default 100)\n"
      "known x    value of the resistor under test in milliohm (default 10)\n"
      "Any key stops r and soak.");
}

static void printShot(int i, const Shot &s) {
  Serial.printf("%4d  %6.3f V  %6.3f A  %7.3f mOhm  path %6.3f Ohm  one-shot %5.2f ms\n", i, s.supply,
                s.current, s.r * 1e3, s.path, s.oneShotUs / 1e3);
}

static void cmdAdc() {
  uint32_t us[2];
  if (report(bench.selfTest(us)))
    Serial.printf("PASS: 0x%02X converts in %u us, 0x%02X in %u us\n", cfg::ADC_CELL, unsigned(us[0]),
                  cfg::ADC_PACK, unsigned(us[1]));
}

static void cmdRest() {
  Rest r;
  const Fault f = bench.rest(r);
  Serial.printf("supply %.3f V, current %.1f mA, taps %.2f mV\n", r.supply, r.current * 1e3,
                r.cell * 1e3);
  report(f);
}

static void cmdHold() {
  uint32_t us;
  if (report(bench.holdTest(us)))
    Serial.printf("PASS: pulse ended after %.2f ms, no second pulse\n", us / 1e3);
}

static void cmdBurst() {
  int pulses;
  uint32_t us;
  if (report(bench.burstTest(pulses, us)))
    Serial.printf("PASS: %d pulses in 5 s, longest %.2f ms\n", pulses, us / 1e3);
}

static void cmdLockout() {
  uint32_t us;
  if (report(bench.lockoutTest(us))) Serial.printf("PASS: lockout %.2f s\n", us / 1e6);
}

static void cmdR(int n) {
  Series s;
  if (!report(bench.series(n, s, printShot))) return;
  const double error = s.mean / known - 1;
  Serial.printf("mean %.3f mOhm, sd %.3f mOhm, known %.3f mOhm, error %+.2f %%\n", s.mean * 1e3,
                s.sd * 1e3, known * 1e3, error * 100);
  if (s.mean < 0)
    Serial.println("FAIL: negative value, swap the two tap wires");
  else if (s.minCurrent < cfg::I_VERDICT_MIN)
    Serial.println("No verdict: less than 1 A, raise the supply voltage or current limit");
  else
    Serial.println(fabs(error) <= cfg::PASS_LIMIT ? "PASS: within 5 %" : "FAIL: outside 5 %");
}

static void cmdSoak(int n) {
  Series s;
  if (!report(bench.series(n, s, printShot))) return;
  Serial.printf("load path changed by %+.2f %% over %d pulses\n", s.pathDrift * 100, s.n);
  Serial.println(fabs(s.pathDrift) <= cfg::SOAK_DRIFT_LIMIT
                     ? "PASS: now compare the cold resistance with the multimeter"
                     : "FAIL: more than 2 %");
}

void setup() {
  const bool ok = hal.begin();
  Serial.begin(115200);
  delay(200);
  Serial.println("\nLiPo tester phase 2. BENCH SUPPLY ONLY, no LiPo pack. 'help' lists commands.");
  if (!ok) Serial.println("FAIL: I2C or timer did not start");
}

void loop() {
  static String line;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c != '\n' && c != '\r') {
      if (line.length() < 40) line += c;
      continue;
    }
    line.trim();
    if (line.isEmpty()) continue;
    // Drop the rest of a CR LF pair, or it would count as a stop key.
    delay(5);
    while (Serial.available() && (Serial.peek() == '\n' || Serial.peek() == '\r')) Serial.read();

    const int space = line.indexOf(' ');
    const String name = space < 0 ? line : line.substring(0, space);
    const double arg = space < 0 ? 0 : line.substring(space + 1).toFloat();
    line = "";
    Serial.printf("> %s\n", name.c_str());
    if (name == "adc") cmdAdc();
    else if (name == "rest") cmdRest();
    else if (name == "hold") cmdHold();
    else if (name == "burst") cmdBurst();
    else if (name == "lockout") cmdLockout();
    else if (name == "r") cmdR(arg >= 1 ? min(int(arg), 1000) : 10);
    else if (name == "soak") cmdSoak(arg >= 1 ? min(int(arg), 1000) : 100);
    else if (name == "known" && arg > 0) { known = arg / 1000; Serial.printf("known %.3f mOhm\n", arg); }
    else help();
  }
}
