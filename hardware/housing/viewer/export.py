"""Export every body of the housing model to viewer/model.json for viewer/index.html."""
import base64
import json
import pathlib
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import trimesh

HERE = pathlib.Path(__file__).parent
STEP = 0.01  # mm per count, stored as int16

# body, name, group, lift when pulled apart (0..1)
BODIES = [
    ("base", "Base", "base", 0), ("frame", "Frame", "frame", 0.6),
    ("panel", "Clear panel, 3 mm", "panel", 1), ("labels", "Clear panel, 3 mm", "panel", 1),
    ("qs_front", "QS8 holder, front part", "holder", 0.2),
    ("qs_rear", "QS8 holder, rear plate", "holder", 0.2),
    ("bars", "Display clamps", "panel", 1),
    ("qs8", "QS8 connector", "plate", 0.2), ("fuse", "Fuse block", "plate", 0),
    ("sheet", "Aluminium load plate", "plate", 0),
    ("resistors", "Load resistors, 4 × 4.7 Ω", "plate", 0),
    ("to220", "MOSFETs and Schottky diode", "plate", 0),
    ("oled", "Display", "panel", 1), ("picture", "Display picture, position assumed", "panel", 1),
    ("buttons", "Push buttons", "panel", 1),
    ("board", "Stripboard", "board", 0.3),
]


def export(job):
    body, name, group, lift, i, kind = job
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp, "x.stl")
        subprocess.run(
            ["openscad", "-D", f'body="{body}"', "-D", f"i={i}", "-o", out, HERE / "parts.scad"],
            check=True, capture_output=True)
        mesh = trimesh.load(out)
    counts = np.round(mesh.vertices / STEP)
    assert abs(counts).max() < 2**15 and len(counts) < 2**16
    points = counts.astype("<i2")
    return dict(body=body, kind=kind, name=name, group=group, lift=lift,
                size=[round(float(v), 1) for v in mesh.extents],
                points=base64.b64encode(points.tobytes()).decode(),
                faces=base64.b64encode(mesh.faces.astype("<u2").tobytes()).decode())


rows = re.findall(r'\["(.*?)", "(.*?)",', (HERE / "../board_parts.scad").read_text())
jobs = [(*b, 0, "") for b in BODIES]
jobs += [("board_part", name, "board", 0.3, i, kind) for i, (name, kind) in enumerate(rows)]
with ThreadPoolExecutor(4) as pool:
    parts = list(pool.map(export, jobs))
(HERE / "model.json").write_text(json.dumps(parts, ensure_ascii=False, indent=0))
print(len(parts), "bodies,", (HERE / "model.json").stat().st_size // 1024, "KB")
