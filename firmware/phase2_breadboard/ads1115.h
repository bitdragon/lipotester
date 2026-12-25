// ADS1115 config words: single shot, 860 SPS, comparator off.
#pragma once
#include <stdint.h>

namespace ads {

enum Mux : uint16_t { A0_A1 = 0, A2_A3 = 3 };
enum Range : uint16_t { FS_1V024 = 3, FS_0V512 = 4, FS_0V256 = 5 };

constexpr uint8_t REG_CONVERSION = 0;
constexpr uint8_t REG_CONFIG = 1;
constexpr uint16_t OS = 0x8000;  // write 1: start; read 0: conversion running

constexpr uint16_t config(Mux mux, Range range) {
  return OS | (mux << 12) | (range << 9) | (1 << 8) /*single shot*/ | (7 << 5) /*860 SPS*/ | 3;
}

constexpr double fullScale(Range range) {
  return range == FS_1V024 ? 1.024 : range == FS_0V512 ? 0.512 : 0.256;
}

}  // namespace ads
