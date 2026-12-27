# Housing

First draft, for the 160 × 100 mm stripboard and the separate load plate.
Outside: 166.8 × 106.8 × 84.6 mm plus the QS8. Every part fits the 180 × 180 mm bed of the Prusa MINI.

```sh
sudo apt install openscad python3-pip
pip install trimesh manifold3d ezdxf matplotlib
./build.sh      # writes stl/ with the panel drawing, then checks meshes, bed size and collisions
```

Open `lipotester_housing.scad` in OpenSCAD for the assembly; `explode=70` lifts the frame.
`board_parts.py` copies the component positions from the stripboard plan; run it after a change there.

`viewer/` holds an interactive 3D page. `python3 viewer/export.py` writes its `model.json`, then
`python3 -m http.server -d viewer` serves it at http://localhost:8000.

## Layout

- **Base:** load plate at the back, fuse block at the front next to the QS8, so the unfused wire is short.
- **Frame:** printed ring that carries the stripboard (component side up). Six screws at the sides,
  then it lifts off together with the panel, and the fuse and load plate are open.
- **Clear panel:** 3 mm sheet, screwed on top of the frame, so the board stays visible. Display and
  buttons are mounted on it. The display needs no window; two printed bars hold it from behind.
- **QS8 holder:** two loose parts dropped into the base. Pulling presses the front part against the
  housing wall, pushing presses the rear plate against two ribs. No screw carries the plug force.
- **Balance lead and probe:** in the two slots at the left; a cable tie inside each stops the pull.

## Measure before printing

The variables under "Measure these" in the model are partly assumptions.

| What             | Status                                                                                                                                                         |
|------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| QS8 male         | Size from one shop, "approximately". That the wide 13.5 mm part is at the solder end is assumed; the hold against pulling depends on it                        |
| OLED             | Outline 44.5 × 37 mm is published. Thickness and position of the picture are assumed                                                                           |
| Fuse block       | Room for 95 × 21 × 41 mm without a cover, meant for the Eaton BMM603-1SQ or the Littelfuse L60030M1PQ. Taken as upper bounds from drawings read without labels |
| Buttons          | 12 mm panel type, at most 18 mm deep, assumed                                                                                                                  |
| ESP32 USB height | Assumed 14.2 mm above the board, on sockets                                                                                                                    |

## Printing

PETG, 0.4 mm nozzle, 0.2 mm layers, no supports, skirt off. `stl/` is already in print orientation.
Not PLA: the "firmware oscillates" fault puts 6 W into the plate, roughly 65 °C by estimate.
`oled_bar` is needed twice.

PrusaSlicer 2.7.2, "0.20mm QUALITY @MINI", Generic PETG:

| Part           | Time       | Filament |
|----------------|------------|----------|
| base           | 9 h 5 min  | 108 g    |
| frame          | 4 h 49 min | 55 g     |
| qs8_front      | 39 min     | 8 g      |
| qs8_rear       | 14 min     | 3 g      |
| oled_bar, each | 19 min     | 2.5 g    |

The slicer warns about a long bridge in the frame. The USB opening is the widest one, 27 mm.

Hardware: 6 M3 heat-set inserts (5.7 mm) and M3×8 for the frame; M3×8 straight into the plastic for the
stripboard (5) and load plate (4); M3×10 from above for the panel (5) and display bars (4); 2 M3×8 with washers on top of the QS8 holder.
Screw the fuse block down through its own holes; the floor there is 6 mm thick.

## Clear panel

166.8 × 106.8 × 3 mm, corners R4, nine 3.4 mm and three 12.2 mm holes.

- Laser cut acrylic (PMMA): `stl/panel.dxf`, layer CUT, and ENGRAVE for the button names.
- By hand: `stl/panel.pdf` is a 1:1 drill template. Polycarbonate cracks less easily than acrylic.
  Do not laser cut polycarbonate.

The three button holes depend on the real buttons, so measure those before cutting.

## What the board plan (phase 3) must keep

- 3.2 mm holes at x/y from the back left corner: 16/3, 129.5/3, 4/97, 69/97, 156/97 mm, with
  nylon washers on the copper side.
- ESP32 at the back right, USB facing the back edge.
- 4.7 µF film capacitor (26 × 7.5 × 18 mm) between the one-shot and the ESP32, at x 122.5 to 130,
  y 38 to 64 mm. It is too tall for the space under the display.
- At most 18 mm component height, 9 mm under the display and nothing tall under the buttons.
