"""Draw the clear panel: stl/panel.dxf for a laser cutter, stl/panel.pdf as a 1:1 drill template."""
import json
import pathlib
import re
import subprocess
import tempfile

import ezdxf
import matplotlib
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Polygon  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    text = pathlib.Path(tmp, "text.dxf")
    log = subprocess.run(["openscad", "-D", 'part="panel_text"', "-o", text, HERE / "lipotester_housing.scad"],
                         check=True, capture_output=True, text=True).stderr
    letters = [loop.tolist() for loop in trimesh.load(text).discrete]
(w, h, r, t), *holes = [json.loads(m) for m in re.findall(r'"PANEL(\[.*?\])"', log)]

doc = ezdxf.new("R2000", units=ezdxf.units.MM)
doc.layers.add("CUT", color=1)
doc.layers.add("ENGRAVE", color=5)
msp = doc.modelspace()
b = 2 ** 0.5 - 1  # bulge of a quarter circle
msp.add_lwpolyline([(r, 0, 0), (w - r, 0, b), (w, r, 0), (w, h - r, b), (w - r, h, 0), (r, h, b), (0, h - r, 0), (0, r, b)],
                   format="xyb", close=True, dxfattribs={"layer": "CUT"})
for x, y, d in holes:
    msp.add_circle((x, y), d / 2, dxfattribs={"layer": "CUT"})
for loop in letters:
    msp.add_lwpolyline(loop[:-1], close=True, dxfattribs={"layer": "ENGRAVE"})
doc.saveas(HERE / "stl/panel.dxf")

fig = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
ax = fig.add_axes((0, 0, 1, 1))
ax.set(xlim=(-(297 - w) / 2, (297 + w) / 2), ylim=(-70, 140))
ax.axis("off")
ax.add_patch(FancyBboxPatch((r, r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}", fill=False, lw=.6))
for x, y, d in holes:
    ax.add_patch(Circle((x, y), d / 2, fill=False, lw=.6))
    k = d / 2 + 2.5
    ax.plot([x - k, x + k], [y, y], "k", lw=.3)
    ax.plot([x, x], [y - k, y + k], "k", lw=.3)
    side = -1 if d > 5 else 1
    ax.text(x + side * (1 + d / 2), y + 1.2 + d / 3, f"Ø {d:g}", fontsize=7, ha="right" if d > 5 else "left")
for loop in letters:
    ax.add_patch(Polygon(loop, fill=False, lw=.3))
ax.plot([0, 100], [-20, -20], "k", lw=.6)
for x in (0, 100):
    ax.plot([x, x], [-22, -18], "k", lw=.6)
ax.text(50, -18, "This line must measure 100 mm", ha="center", fontsize=9)
ax.text(0, 116, f"Clear panel, seen from above. {w:.1f} × {h:.1f} × {t:g} mm acrylic or polycarbonate, corners R{r:g}. "
        "Print on A4 at 100 %.", fontsize=9)
fig.savefig(HERE / "stl/panel.pdf")
print(f"panel: {w:.1f} x {h:.1f} mm, {len(holes)} holes")
