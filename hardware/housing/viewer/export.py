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
    ("base", "Base", "housing", 0), ("lid", "Lid", "housing", 1),
    ("labels", "Lid", "housing", 1),
    ("qs_front", "QS8 holder, front part", "holder", 0.3),
    ("qs_rear", "QS8 holder, rear plate", "holder", 0.3),
    ("bars", "Display clamps", "holder", 0.8),
    ("qs8", "QS8 connector", "plate", 0.3), ("fuse", "Fuse block", "plate", 0),
    ("sheet", "Aluminium load plate", "plate", 0),
    ("resistors", "Load resistors, 4 × 4.7 Ω", "plate", 0),
    ("to220", "MOSFETs and Schottky diode", "plate", 0),
    ("oled", "Display", "board", 0.8), ("buttons", "Push buttons", "board", 1),
    ("board", "Stripboard", "board", 0.42),
]


def export(job):
    body, name, group, lift, i = job
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp, "x.stl")
        log = subprocess.run(
            ["openscad", "-D", f'body="{body}"', "-D", f"i={i}", "-o", out, HERE / "parts.scad"],
            check=True, capture_output=True, text=True).stderr
        mesh = trimesh.load(out)
    if body == "board_part":
        name = re.search(r'name = "(.*)"', log)[1].replace("uF", "µF")
    counts = np.round(mesh.vertices / STEP)
    assert abs(counts).max() < 2**15 and len(counts) < 2**16
    points = counts.astype("<i2")
    return dict(body=body, name=name, group=group, lift=lift,
                size=[round(float(v), 1) for v in mesh.extents],
                points=base64.b64encode(points.tobytes()).decode(),
                faces=base64.b64encode(mesh.faces.astype("<u2").tobytes()).decode())


count = len(re.search(r"board_parts = \[\n(.*?)\n\];", (HERE / "../lipotester_housing.scad").read_text(), re.S)[1].splitlines())
jobs = [(*b, 0) for b in BODIES] + [("board_part", "", "board", 0.42, i) for i in range(count)]
with ThreadPoolExecutor(4) as pool:
    parts = list(pool.map(export, jobs))
(HERE / "model.json").write_text(json.dumps(parts, ensure_ascii=False, indent=0))
print(len(parts), "bodies,", (HERE / "model.json").stat().st_size // 1024, "KB")
