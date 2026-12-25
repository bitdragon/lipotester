# Host tests, plus targets that build and flash the ESP32 firmware through arduino-cli.
cmake_minimum_required(VERSION 3.20)
project(lipotester CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

set(SKETCH ${CMAKE_SOURCE_DIR}/firmware/phase2_breadboard)

enable_testing()
add_executable(test_bench test/test_bench.cpp test/sim.h ${SKETCH}/bench.cpp)
target_compile_options(test_bench PRIVATE -Wall -Wextra)
add_test(NAME test_bench COMMAND test_bench)

set(PORT /dev/ttyUSB0 CACHE STRING "Serial port of the ESP32 board")
# An IDE started from the desktop often does not have ~/.local/bin in its PATH.
find_program(ARDUINO_CLI arduino-cli HINTS $ENV{HOME}/.local/bin $ENV{HOME}/bin)
if(ARDUINO_CLI)
  file(GLOB SKETCH_FILES CONFIGURE_DEPENDS ${SKETCH}/*)
  set(COMPILE ${ARDUINO_CLI} compile --profile esp32s3 --warnings all)
  add_custom_target(firmware COMMAND ${COMPILE} ${SKETCH} SOURCES ${SKETCH_FILES} USES_TERMINAL VERBATIM)
  add_custom_target(flash COMMAND ${COMPILE} --upload --port ${PORT} ${SKETCH} USES_TERMINAL VERBATIM)
else()
  message(STATUS "arduino-cli not found: no firmware and flash targets, host tests only")
endif()
