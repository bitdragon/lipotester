# Phase 2: breadboard test

Goal: a known 10 mΩ resistor reads within 5% through one load resistor, two ADC modules and the complete switch-off protection.

**Bench supply only. No LiPo pack in this phase.** With one load resistor, a load that stays on draws about 4.5 A, so the 5 A fuse does not open. The resistor then takes about 95 W and heats by roughly 7 K per second. Keep a hand on the supply's output switch during every test. If the firmware prints `SWITCH THE SUPPLY OFF`, do that first.

## Parts

Everything is on the [design check](https://claude.ai/artifact/1Yk9tRuMna7AbiPYxrseAT) order list except two breadboards and jumper wires. From the list you need:

- ESP32-S3-DevKitC-1, 2 ADS1115 modules, CD74HC4538E, TC4427ACPA
- 2 MOSFETs CSD18532KCS, 1 load resistor HS25 4R7, 1 Schottky diode, 1 TVS P6KE33A, 1 fuse with block
- 2 PBV shunts 10 mΩ: one measures the current, the other is the resistor under test
- Resistors: 3 × 49.9 kΩ, 2 × 5.11 kΩ, 1 × 2 kΩ, 4 × 47 Ω and 1 more for the lockout, 2 × 4.7 kΩ, 4 × 10 kΩ, 100 kΩ, 470 kΩ
- Capacitors: 220 nF and 4.7 µF film, 100 nF ceramic for each supply pin and ADC input

## Load path

![Load path and sense wiring](phase2-load-and-sense.svg)

- Wire the red path with 2.5 mm² and screw terminals. It never touches the breadboard.
- The resistor under test sits before the fuse, directly at the supply. There it sees the full supply voltage, like the top cell of a pack.
- PBV shunts: the current and sense pins are in the datasheet drawing. If you pair the wrong pins, the reading is close to zero. I could not read the drawing, so check it.
- Mount both 10 kΩ gate resistors and both 47 Ω resistors directly on the MOSFETs. A loose gate wire then leaves the MOSFET off. The tabs are connected to the drain: do not let them touch.
- Connect the TVS to supply minus at the load path, not through the breadboard ground.
- A0 of module 0x48 goes to the **load side** of the resistor under test. This gives a positive result with the same formula as for a cell.

## Breadboard

![One-shot, lockout and gate driver](phase2-control.svg)

| ESP32 pin | Goes to |
| --- | --- |
| 3V3 | Both ADC modules VDD, CD74HC4538 pin 16, all "3.3 V" points |
| 5V | TC4427A pin 6 |
| G | Breadboard ground, one wire from there to supply minus |
| GPIO4 | SDA of both ADC modules |
| GPIO5 | SCL of both ADC modules, ADDR of module 0x4B |
| GPIO21 | CD74HC4538 pin 4, TC4427A pin 2, 10 kΩ to ground |
| GPIO41 | CD74HC4538 pin 6 |

- **The CD74HC4538 runs on 3.3 V, not 5 V.** At 5 V it would need about 3.5 V for a high level, and the ESP32 only gives 3.3 V.
- Pulse: 0.7 × 100 kΩ × 220 nF = 15.4 ms. Lockout: 0.7 × 470 kΩ × 4.7 µF = 1.55 s.
- Q̅ on input B stops the pulse from being extended by further triggers. The lockout holds RESET low. It must not go to B: a falling B with A low would start another pulse.
- The 47 Ω in series with 4.7 µF limits the discharge into the chip at power-off.

## Firmware

Commands below are for Ubuntu. Use the USB port labelled UART.

```bash
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR=~/.local/bin sh
sudo usermod -aG dialout $USER    # once, then log in again
cd lipotester
arduino-cli compile --profile esp32s3 --upload --port /dev/ttyUSB0 firmware/phase2_breadboard
arduino-cli monitor --port /dev/ttyUSB0 --config baudrate=115200
```

In CLion, use the `flash` target instead, see the [README](../README.md#clion). The port can also be `/dev/ttyACM0`; `arduino-cli board list` shows it.

Each `r` pulse lasts 10 ms. The firmware refuses it if current flows at rest or the one-shot is still high. After every pulse it checks that MOSFET 1 is off, that the one-shot took 13 to 18 ms, and, during the lockout, that MOSFET 2 blocks. The first fault stops the series.

## Test order

Stop at the first `FAIL` and fix it before you go on. Switch the supply off before you unplug USB or change wiring.

| # | Supply | Do | Expected |
| --- | --- | --- | --- |
| 1 | off, load path open | Connect USB, measure TC4427A pin 6 | At least 4.5 V |
| 2 | off | `adc` | PASS, both modules about 1200 µs |
| 3 | off | Ohmmeter: gate to source of each MOSFET | About 10 kΩ |
| 4 | 5 V, limit 0.3 A | `rest` | 5 V within 1%, current below 5 mA, taps within ±15 mV |
| 5 | 5 V, limit 0.3 A | `hold` | PASS, pulse ended after 13 to 18 ms |
| 6 | 5 V, limit 0.3 A | `burst`, then `lockout` | PASS, 4 pulses; lockout 1.2 to 2 s |
| 7 | 22 V, limit 5 A | `rest`, then `hold` again | PASS |
| 8 | 22 V, limit 5 A | `r 10` | **PASS: within 5 %**, about 4.4 A |
| 9 | 24 V, limit 5 A | Measure the cold load resistor, `soak 100`, let it cool, measure again | PASS, multimeter value unchanged within 1% |

- **Steps 4 to 6 are safe with a fault:** at a 0.3 A limit a stuck load heats the resistor with less than 1 W.
- **Supply:** the steps fit Wolf's KORAD U203 (0–30 V, 0–10 A). Use constant current as the limit. If the supply also has an overcurrent shutdown (OCP), keep it off for steps 5 and 6, because the pulses reach the 0.3 A limit on purpose. Check beforehand how its output is switched off quickly.
- **A weaker supply also works:** with 12 V in steps 7 and 8 the current is about 2.4 A, which is still enough for the 5% verdict.
- **Another resistor value:** `known 4.7` sets the value in mΩ for the verdict.
- Step 8 closes phase 2. Send me its output and that of step 9.

Uncalibrated error, worst case: about 2%. That is 0.5% for each of the two shunts, 0.2% for the dividers, and the rest for ADC gain and input loading.

## Fuse test, before the first pack

This is separate from the breadboard and does not hold up phase 2. It decides whether the fuse protects against two shorted MOSFETs.

- **Source:** two 12 V lead batteries in series with all four load resistors in parallel, which gives about 19 to 20 A for up to 10 s. The KORAD U203 is not enough: at 10 A, twice the rating, the fuse may take up to 4 minutes (UL limit in the datasheet), so that test says little about 18 A.
- **Wiring:** battery plus, 30 A blade fuse (32 V) as backup, fuse under test, ammeter if it is rated for 20 A, resistors, battery minus. Keep the wire from battery plus to the backup fuse short and insulated: a car battery delivers several hundred amps into a short.
- **Switching:** close and open the circuit at the resistor end, at least 1 m from the batteries, because of the spark and the hydrogen they can give off. Ventilate the room, and connect battery plus last.
- **Do:** close the circuit, film the ammeter, and break the circuit by hand after 10 s if the fuse has not opened. Use a cable you can pull apart quickly, wear safety glasses, and keep the resistors on metal.
- **Pass:** the fuse opens within 10 s. By then each load resistor has taken about 1 kJ and is roughly 80 K warmer. The 10 s are my limit from that estimate, not a datasheet value.
- **Fail:** no pack gets connected, and I look for a faster fuse.

The [fuse datasheet](https://www.mouser.com/datasheet/2/240/KLKD_Datasheet-3311512.pdf) gives 34 A²s average melting energy, so normal pulses are no problem: 18 A for 15 ms is 5 A²s.

## Changes against the design check

- **Three conversions per pulse instead of two**, starting at 4.4, 6.25 and 8.1 ms. The order current, supply, current cancels a linear supply droop.
- **Correction for divider mismatch:** 0.1% dividers and 5% supply sag would otherwise add up to about 6% error in this test. The firmware measures the mismatch at rest and scales it. This works for a resistor, not for a cell, so the final firmware needs the tap calibration from the design check.

## What is tested so far

`ctest` ([README](../README.md)) runs the measurement and all refusal cases against a simulated circuit, including the CD74HC4538 at pin level. The firmware compiles for the ESP32-S3. Nothing has run on real hardware yet.
