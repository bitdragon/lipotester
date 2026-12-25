// Phase 2 breadboard: pins, part values and limits. Wiring: docs/phase2-breadboard.md
#pragma once
#include <stdint.h>

namespace cfg {

// ESP32-S3-DevKitC-1, same pins as the final design
constexpr int PIN_SDA = 4;
constexpr int PIN_SCL = 5;
constexpr int PIN_FIRE = 21;     // to MOSFET 1 driver and one-shot trigger
constexpr int PIN_ONESHOT = 41;  // one-shot output Q1, read back
constexpr uint32_t I2C_HZ = 400000;

// I2C addresses, same as the final design (0x49 and 0x4A are cells 3-6)
constexpr uint8_t ADC_CELL = 0x48;  // ADDR to GND, resistor under test on A0-A1
constexpr uint8_t ADC_PACK = 0x4B;  // ADDR to SCL, supply on A0-A1, shunt on A2-A3

// Part values, ohms
constexpr double R_DIV_TOP = 49900.0;
constexpr double R_DIV_CELL = 5110.0;
constexpr double R_DIV_PACK = 2000.0;
constexpr double R_SHUNT = 0.010;
constexpr double R_SHUNT_SERIES = 47.0;  // one in each shunt sense wire

// ADS1115 typical differential input impedance per range, ohms (datasheet)
constexpr double Z_FS_LOW = 710e3;   // +-0.512 V and +-0.256 V
constexpr double Z_FS_1V024 = 2.4e6;

// Pulse timing, microseconds after FIRE goes high
constexpr uint32_t SLOT_US[3] = {4400, 6250, 8100};
constexpr uint32_t PULSE_US = 10000;
constexpr uint32_t CUTOFF_US = 12000;       // timer switches FIRE off even if the code hangs
constexpr uint32_t CONVERSION_US = 1350;    // 860 SPS -10 %, plus 25 us wake-up
constexpr uint32_t ONESHOT_MIN_US = 13000;
constexpr uint32_t ONESHOT_MAX_US = 18000;
constexpr uint32_t LOCKOUT_MIN_US = 1200000;
constexpr uint32_t LOCKOUT_WAIT_US = 2000000;  // 1.55 s nominal plus tolerance

// Limits
constexpr double V_MIN = 4.0;
constexpr double V_MAX = 25.6;
constexpr double I_OFF_MAX = 0.05;   // more than this counts as "load is on"
constexpr double I_ON_MIN = 0.2;     // less than this counts as "no load current"
constexpr double I_VERDICT_MIN = 1.0;  // below this the 5 % verdict is not meaningful
constexpr double PASS_LIMIT = 0.05;
constexpr double SOAK_DRIFT_LIMIT = 0.02;

}  // namespace cfg
