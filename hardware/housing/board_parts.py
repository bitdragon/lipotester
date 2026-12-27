"""Write board_parts.scad from the stripboard plan. Run it again after a change to layout.py."""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stripboard"))
os.chdir(HERE.parent / "stripboard")  # check.py reads netlist.xml from there
from check import PARTS, SLOT, solids  # noqa: E402

rows = []
for ref, box in solids:
    part = PARTS[ref.split()[0]]
    name = ref if ref.endswith("socket") else f"{ref}, {part['value']}"
    rows.append(f'    ["{name}", "{part["kind"]}", {", ".join(f"{v:.2f}" for v in box)}],')
(HERE / "board_parts.scad").write_text(
    "// Written by board_parts.py from ../stripboard, do not edit.\n"
    "// name, kind, x0, yd0, x1, yd1, bottom, top above the board\n"
    "board_parts = [\n" + "\n".join(rows) + "\n];\n"
    f"wire_slot = [{', '.join(map(str, SLOT))}]; // x0, yd0, x1, yd1\n")
print(len(rows), "bodies")
