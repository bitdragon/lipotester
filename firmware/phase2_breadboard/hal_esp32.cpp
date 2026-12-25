#include "hal_esp32.h"

#include <Arduino.h>
#include <Wire.h>

#include "ads1115.h"
#include "config.h"

static void fireOff(void *) { digitalWrite(cfg::PIN_FIRE, LOW); }

bool HalEsp32::begin() {
  pinMode(cfg::PIN_FIRE, OUTPUT);
  digitalWrite(cfg::PIN_FIRE, LOW);
  pinMode(cfg::PIN_ONESHOT, INPUT);

  esp_timer_create_args_t args = {};
  args.callback = fireOff;
  args.name = "fire_off";
  if (esp_timer_create(&args, &cutoff_) != ESP_OK) return false;

  if (!Wire.begin(cfg::PIN_SDA, cfg::PIN_SCL, cfg::I2C_HZ)) return false;
  Wire.setTimeOut(5);
  return true;
}

uint64_t HalEsp32::now() { return esp_timer_get_time(); }

void HalEsp32::waitUntil(uint64_t t) {
  while (true) {
    const int64_t left = int64_t(t) - esp_timer_get_time();
    if (left <= 0) return;
    // Sleep through long waits, spin through the last few milliseconds for exact timing.
    if (left > 5000) vTaskDelay(pdMS_TO_TICKS(left / 1000 - 3));
  }
}

void HalEsp32::fire(bool on, uint32_t cutoffUs) {
  esp_timer_stop(cutoff_);  // fails harmlessly if it is not running
  if (on && cutoffUs && esp_timer_start_once(cutoff_, cutoffUs) != ESP_OK) on = false;
  digitalWrite(cfg::PIN_FIRE, on ? HIGH : LOW);
}

bool HalEsp32::oneShot() { return digitalRead(cfg::PIN_ONESHOT) == HIGH; }

bool HalEsp32::adcStart(uint8_t addr, uint16_t config) {
  Wire.beginTransmission(addr);
  Wire.write(ads::REG_CONFIG);
  Wire.write(config >> 8);
  Wire.write(config & 0xFF);
  return Wire.endTransmission() == 0;
}

bool HalEsp32::readRegister(uint8_t addr, uint8_t reg, uint16_t &value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, uint8_t(2)) != 2) return false;
  const uint8_t high = Wire.read();
  value = uint16_t(high) << 8 | uint8_t(Wire.read());
  return true;
}

bool HalEsp32::adcRead(uint8_t addr, int16_t &raw) {
  uint16_t value;
  if (!readRegister(addr, ads::REG_CONVERSION, value)) return false;
  raw = int16_t(value);
  return true;
}

bool HalEsp32::adcBusy(uint8_t addr, bool &busy) {
  uint16_t value;
  if (!readRegister(addr, ads::REG_CONFIG, value)) return false;
  busy = !(value & ads::OS);
  return true;
}

bool HalEsp32::stopRequested() {
  if (!Serial.available()) return false;
  while (Serial.available()) Serial.read();
  return true;
}
