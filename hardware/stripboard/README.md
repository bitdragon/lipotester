# Stripboard plan

Draft for the BusBoard ST3U (160 × 100 mm, 38 strips with 62 holes). It follows the [schematic](../schematic/README.md) and may change with the breadboard results. **Do not cut or solder before those are in.**

[plan.pdf](plan.pdf) has five pages: parts and straight links, free wires, cuts from the copper side, a 1:1 template of the copper side, and all lists. Positions are strip.hole, so 16.49 is strip 16, hole 49.

114 cuts, 46 straight links, 23 free wires, about 3 m of thin insulated wire.

## Measure before you cut

| What | Assumed | If it differs |
| --- | --- | --- |
| Holes of the ST3U | Centred: first hole 2.5 mm from the left edge and 3 mm from the top edge | Check with the 1:1 page. The screw holes must match the housing, not the hole grid |
| ESP32 pin rows | 22.86 mm apart, 9 holes | Sources disagree. At 25.4 mm, put the right socket in hole 62 instead of 61. Nothing else changes |
| ESP32 USB edge | 4 mm beyond the last pin | Move only the housing opening |
| ADC module | Pins in the order VDD, GND, SCL, SDA, ADDR, ALRT, A0 to A3; board lies to the right of the socket, chip up | Another pin order needs a new plan |

## Order of work

1. Drill the five 3.2 mm screw holes and cut the wire slot in the front edge. The board fills the housing, so the eight wires to the load plate need that slot.
2. Make the cuts and check each one with a meter.
3. Straight links and lying resistors, then the DIP and pin sockets, then capacitors, terminals and the tall parts, then the free wires.
4. Before you plug in any module, measure between +3.3 V, +5 V, VLOAD and ground: no short.
5. Supply VLOAD from the bench supply with 0.1 A limit. Without the ESP32, 20.21 must show about 4.7 V or more. Then plug in the modules.

## Notes

- Use insulated wire for all links. Many run over other strips and under the modules.
- W12 with W13 (current sense), and W14 with W15 (pack sense), are pairs: twist each pair.
- Terminal openings face the front edge.
- R32 and R33 stand upright. The leads of C1, C3, C5, C7, C8, C9, C15 and C19 must be bent wider.
- U2 is turned by 180°: its pin 1 is at the bottom right.

## Change it

`layout.py` holds the layout. After a change in the schematic, export the netlist again.

```bash
cd hardware/stripboard
kicad-cli sch export netlist --format kicadxml -o netlist.xml ../schematic/lipotester.kicad_sch
python3 check.py    # connections, double-used holes, collisions, housing
python3 draw.py     # writes plan.html; print it to PDF with Chromium
```

`check.py` compares every pin with the schematic's netlist. Its housing numbers are copied from `lipotester_housing.scad`; part heights are partly assumed.
