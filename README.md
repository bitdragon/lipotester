# LiPo tester

Bench tester for 6S LiPo packs: cell voltages on plug-in, internal resistance from a short 18 A pulse.

| Folder | Content |
| --- | --- |
| [docs/phase2-breadboard.md](docs/phase2-breadboard.md) | Phase 2: breadboard wiring and test order |
| firmware/phase2_breadboard | Phase 2 test firmware for the ESP32-S3-DevKitC-1 |
| test | Host tests against a simulated circuit: `cmake -B build && cmake --build build && ctest --test-dir build` |
| [hardware/housing](hardware/housing/README.md) | Printable housing, OpenSCAD, first draft |
| [hardware/schematic](hardware/schematic/README.md) | KiCad schematic and parts list, draft |
| [hardware/stripboard](hardware/stripboard/README.md) | Hole-by-hole stripboard plan, draft |

## CLion

1. Install arduino-cli, see [Firmware](docs/phase2-breadboard.md#firmware).
2. Open the repository folder. CLion loads `CMakeLists.txt`.
3. Pick a target and build it (Ctrl+F9):
   - `test_bench`: tests on the PC, also with Run and Debug
   - `firmware`: compiles for the ESP32-S3; the first run downloads the toolchain
   - `flash`: compiles and uploads
4. For a port other than `/dev/ttyUSB0`, add `-DPORT=/dev/ttyACM0` to the CMake options in Settings > Build, Execution, Deployment > CMake.
5. For the commands, use the Serial Port Monitor plugin or `arduino-cli monitor` at 115200 baud. Close it before flashing.

Limit: CLion does not find the Arduino headers in `cli.cpp` and `hal_esp32.cpp`, so it marks errors there that are none. The other firmware files are fully indexed through the tests.
