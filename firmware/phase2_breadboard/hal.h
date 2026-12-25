// Everything the measurement logic needs from the hardware. The host tests replace it with a
// simulated circuit.
#pragma once
#include <stdint.h>

struct Hal {
  virtual ~Hal() = default;
  virtual uint64_t now() = 0;  // microseconds
  virtual void waitUntil(uint64_t t) = 0;
  // cutoffUs: a timer forces FIRE low after this time; 0 disables it (hold test only)
  virtual void fire(bool on, uint32_t cutoffUs = 0) = 0;
  virtual bool oneShot() = 0;
  virtual bool adcStart(uint8_t addr, uint16_t config) = 0;
  virtual bool adcRead(uint8_t addr, int16_t &raw) = 0;
  virtual bool adcBusy(uint8_t addr, bool &busy) = 0;
  virtual bool stopRequested() = 0;
};
