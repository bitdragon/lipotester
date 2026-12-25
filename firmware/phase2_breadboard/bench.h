// Phase 2 measurement and self-checks, independent of the ESP32.
#pragma once
#include "hal.h"

enum class Fault {
  None,
  Stopped,
  AdcMissing,
  AdcSlow,
  AdcRange,
  SupplyLow,
  SupplyHigh,
  RestCurrent,
  OneShotStuck,
  OneShotMissing,
  OneShotShort,
  OneShotLong,
  Retriggered,
  LockoutMissing,
  LockoutShort,
  LockoutLong,
  NoCurrent,
  Mosfet1On,
  Mosfet2On,
  Timing,
};

const char *faultText(Fault f);

struct Rest {
  double cell = 0;     // V between the two taps, + when A0 is higher
  double supply = 0;   // V
  double current = 0;  // A
};

struct Shot {
  Rest rest;
  double cell = 0, supply = 0, current = 0;  // during the pulse
  double r = 0;                              // ohms, resistor under test
  double path = 0;                           // ohms, supply voltage / current
  uint32_t oneShotUs = 0;
};

struct Series {
  int n = 0;
  double mean = 0, sd = 0;  // ohms
  double minCurrent = 0;
  double pathDrift = 0;  // relative, last shots against first shots
};

class Bench {
 public:
  explicit Bench(Hal &hal) : hal_(hal) {}

  Fault selfTest(uint32_t conversionUs[2]);
  Fault rest(Rest &out);
  // One 10 ms pulse with all checks around it.
  Fault shot(Shot &out);
  // onShot may be null.
  Fault series(int n, Series &out, void (*onShot)(int, const Shot &) = nullptr);

  // Hardware protection tests. They work against the protection on purpose.
  Fault holdTest(uint32_t &oneShotUs);
  Fault burstTest(int &pulses, uint32_t &longestUs);
  Fault lockoutTest(uint32_t &lockoutUs);

 private:
  struct Sample {
    double cell, pack;
  };
  Fault convert(uint64_t start, bool current, Sample &out, uint64_t *done = nullptr);
  Fault startPair(bool current);
  Fault readPair(bool current, Sample &out);
  Fault ready();
  Fault waitOneShotEnd(uint64_t t0, uint32_t &widthUs);
  Fault fail(Fault f);

  Hal &hal_;
  uint64_t nextShot_ = 3000000;  // power-up may have started the lockout
};
