"""Check the exported parts: closed meshes, one body each, on the MINI's bed, no collisions."""
import itertools
import sys
import trimesh

BED = (180, 180, 180)
bad = 0


def report(ok, text):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", text)


for name in ("base", "frame", "qs8_front", "qs8_rear", "oled_bar"):
    m = trimesh.load(f"stl/{name}.stl")
    size = m.extents
    report(m.is_watertight and m.body_count == 1 and all(s <= b for s, b in zip(size, BED)),
           f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, "
           f"{m.volume / 1000:.0f} cm3, bodies {m.body_count}")

names = ("a_base", "a_frame", "a_panel", "a_holder", "a_bars", "hw_base", "hw_qs8", "hw_frame")
mesh = {n: trimesh.load(f"build/{n}.stl") for n in names}
for a, b in itertools.combinations(names, 2):
    v = trimesh.boolean.intersection([mesh[a], mesh[b]], engine="manifold").volume
    report(v < 1, f"{a} / {b}: overlap {v:.2f} mm3")
sys.exit(bad > 0)
