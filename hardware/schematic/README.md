# Schematic

Draft for phase 3. It stays a draft until the breadboard results are in. [PDF](lipotester.pdf), [parts list](parts.csv).

| Sheet | Content |
| --- | --- |
| Load plate | QS8, fuse, diode, load resistors, MOSFETs, shunt: everything that carries 18 A |
| Measurement | Balance plug, dividers, four ADS1115 modules |
| Control | ESP32, one-shot with lockout, gate driver, 5 V supply, display, buttons, probe |

## Open and check

The files need KiCad 9 or newer. Ubuntu 24.04 ships KiCad 7, which cannot open them:

```bash
sudo add-apt-repository ppa:kicad/kicad-9.0-releases
sudo apt install kicad
kicad hardware/schematic/lipotester.kicad_pro
kicad-cli sch erc --severity-all --exit-code-violations hardware/schematic/lipotester.kicad_sch
```

All symbols are in `lipotester.kicad_sym`, so the result does not depend on the installed libraries.

## Added to the design check and the breadboard guide

- **R34, 10 kΩ at driver input B.** Without it the input floats if the one-shot is missing or badly seated in its socket, and MOSFET 2 could turn on.
- **R10, the 49.9 kΩ of the pack divider, sits at the QS8 contact.** The thin sense wire to the board then cannot carry a short-circuit current.
- **Seven screw terminals, and a pin header for the display.** The header is a piece of the strip that comes with the spare ADC module. The black probe wire shares the ground clamp of J8.

## Needed, but not in the schematic

| Part | Status |
| --- | --- |
| **Three TO-220 insulating kits** (pad and bushing) for D1, Q1, Q2 | **Not ordered.** The tabs are at three different voltages and sit on one aluminium plate |
| Fuse block, IC and module sockets, stripboard | Ordered |
| Second PBV shunt and spare fuse, for calibration and the fuse test | Ordered |

## Check on the bench

- Pin order of the PBV shunt: I could not read the datasheet drawing. In the symbol, 1 and 4 carry the current, 2 and 3 are the sense pins.
- TC4427A pin 6 with supply from the pack instead of USB: at least 4.5 V. By calculation it can be close to that limit, because the regulator may be 3% low and D3 takes about 0.3 V.
- Balance lead: pin 1 of J2 must be battery minus.
