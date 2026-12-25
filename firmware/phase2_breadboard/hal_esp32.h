#pragma once
#include <esp_timer.h>

#include "hal.h"

class HalEsp32 : public Hal {
 public:
  bool begin();
  uint64_t now() override;
  void waitUntil(uint64_t t) override;
  void fire(bool on, uint32_t cutoffUs = 0) override;
  bool oneShot() override;
  bool adcStart(uint8_t addr, uint16_t config) override;
  bool adcRead(uint8_t addr, int16_t &raw) override;
  bool adcBusy(uint8_t addr, bool &busy) override;
  bool stopRequested() override;

 private:
  bool readRegister(uint8_t addr, uint8_t reg, uint16_t &value);
  esp_timer_handle_t cutoff_ = nullptr;
};
