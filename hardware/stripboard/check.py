"""Check the layout against the schematic's netlist and against the housing."""
import itertools
import math
import sys
import xml.etree.ElementTree as ET
from layout import CUTS, HOLES, LINKS, PARTS, STRIPS

bad = 0


def fail(*t):
    global bad
    bad += 1
    print("FAIL", *t)


# ---- one lead per hole, nothing in a cut ----
used = {}
for ref, p in PARTS.items():
    for pin, h in p["pins"].items():
        used.setdefault(h, []).append(f"{ref}.{pin}")
for a, b, net, _ in LINKS:
    for h in (a, b):
        used.setdefault(h, []).append(f"link {net}")
for (s, h), who in used.items():
    if len(who) > 1:
        fail("hole", (s, h), "used by", who)
    if not (1 <= s <= STRIPS and 1 <= h <= HOLES):
        fail("off the board", (s, h), who)
    if h in CUTS.get(s, ()):
        fail("cut at an occupied hole", (s, h), who)

# ---- connectivity: strip segments joined by links ----
parent = {}


def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        x = parent[x]
    return x


def segment(pos):
    s, h = pos
    return s, sum(c < h for c in CUTS.get(s, ()))


for a, b, _, _ in LINKS:
    if find(segment(a)) == find(segment(b)):
        print("note: redundant link", a, b)
    parent[find(segment(a))] = find(segment(b))

nets = {}
seen = set()
for n in ET.parse("netlist.xml").getroot().find("nets"):
    name = n.get("name").split("/")[-1]
    name = "GND" if name == "GND_LINK" else name        # NT3 is a strip
    pins = {(x.get("ref"), x.get("pin")) for x in n if x.get("ref") in PARTS}
    seen |= pins
    if pins:
        nets.setdefault(name, set()).update(pins)
have = {(r, p) for r, d in PARTS.items() for p in d["pins"]}
if have != seen:
    fail("pins differ from the schematic:", sorted(have ^ seen))
cluster = {}
for name, pins in nets.items():
    roots = {}
    for r, p in pins:
        roots.setdefault(find(segment(PARTS[r]["pins"][p])), []).append(f"{r}.{p}")
    if len(roots) > 1:
        fail("net", name, "is split:", list(roots.values()))
    for x in roots:
        if x in cluster and cluster[x] != name:
            fail("short between", name, "and", cluster[x])
        cluster[x] = name
for a, b, net, _ in LINKS:
    real = cluster.get(find(segment(a)))
    if net not in ("Q1n",) and real not in (net, "~{%s}" % net, None) or real is None:
        fail("link", a, b, "labelled", net, "is on", real)

# ---- bodies in mm: x from the left edge, y from the USB edge ----
X = lambda h: (160 - 2.54 * (HOLES - 1)) / 2 + 2.54 * (h - 1)
Y = lambda s: (100 - 2.54 * (STRIPS - 1)) / 2 + 2.54 * (s - 1)


def body(ref):
    """(x0, y0, x1, y1, bottom, top)"""
    p = PARTS[ref]
    xy = [(X(h), Y(s)) for s, h in p["pins"].values()]
    xs, ys = [a for a, _ in xy], [b for _, b in xy]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy, k = (x0 + x1) / 2, (y0 + y1) / 2, p["kind"]
    box = lambda w, d, h, z=0: (cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2, z, h)
    along = x1 - x0 > y1 - y0
    if k in ("r", "d"):
        if p.get("stand"):
            return box(5.1 if along else 2.5, 2.5 if along else 5.1, 11)
        w = 5.2 if k == "d" else 7.2
        t = 2.7 if k == "d" else 2.5
        return box(w, t, 3) if along else box(t, w, 3)
    if k == "c":
        return box(2.5, 3.8, 6)
    if k == "film5":
        return box(4.5, 7.2, 9.5)
    if k == "film22":
        return box(7.5, 26, 18)
    if k == "elko":
        return box(8, 8, 12.5)
    if k == "dip":
        return box(10.2, y1 - y0 + 2.6, 9)
    if k == "recom":
        return (x0 - 6.5, y0 - 3.2, x0 + 2, y1 + 3.2, 0, 17.5)
    if k == "xh":
        return (x0 - 3.4, cy - 9.95, x0 + 2.4, cy + 9.95, 0, 18)
    if k == "term":
        return box(10.16, 8.15, 13.5)
    if k == "hdr":
        return box(2.6, y1 - y0 + 2.6, 17)
    if k == "adc":
        return (x0 - 1.3, y0 - 1.3, x0 + 16.5, y1 + 1.3, 8.5, 15)
    if k == "esp":
        return (cx - 13, y0 - 4, cx + 13, y1 + 10, 8.5, 17)
    raise KeyError(k)


def socket(ref):
    """Extra bodies below a plugged module."""
    p = PARTS[ref]
    for h in {h for _, h in p["pins"].values()}:
        ys = [Y(s) for s, _ in p["pins"].values()]
        yield (X(h) - 1.25, min(ys) - 1.3, X(h) + 1.25, max(ys) + 1.3, 0, 8.5)


solids = [(r, body(r)) for r in PARTS]
solids += [(r + " socket", b) for r in PARTS if PARTS[r]["kind"] in ("adc", "esp") for b in socket(r)]


def gap(a, b):
    d = [max(a[i] - b[i + 2], b[i] - a[i + 2]) for i in (0, 1)] + [max(a[4] - b[5], b[4] - a[5])]
    return max(d)


for (ra, a), (rb, b) in itertools.combinations(solids, 2):
    if gap(a, b) < -0.05 and ra.split()[0] != rb.split()[0]:
        fail("bodies overlap:", ra, rb, f"{-gap(a, b):.1f} mm")
# a lead must not come up under another part that sits on the board
for (s, h), who in used.items():
    for r, b in solids:
        if b[4] == 0 and PARTS[r.split()[0]]["kind"] not in ("r", "d") and not who[0].startswith(r.split()[0] + "."):
            if b[0] < X(h) < b[2] and b[1] < Y(s) < b[3]:
                fail("hole", (s, h), who, "is under", r)

# straight links must be able to lie flat on the board
for a, b, net, kind in LINKS:
    if kind != "link":
        continue
    for (s, h), who in used.items():
        if a[1] == b[1] == h and min(a[0], b[0]) < s < max(a[0], b[0]):
            fail("link", a, b, net, "runs over the lead of", who, "at", (s, h))
    for r, bx in solids:
        if bx[4] or PARTS[r.split()[0]]["kind"] in ("adc", "esp"):
            continue        # passes between the pins under a module
        for t in range(1, 40):
            x, y = (X(p[1]) for p in (a, b)), (Y(p[0]) for p in (a, b))
            (xa, xb), (ya, yb) = x, y
            if bx[0] < xa + (xb - xa) * t / 40 < bx[2] and bx[1] < ya + (yb - ya) * t / 40 < bx[3]:
                fail("link", a, b, net, "runs through", r)
                break

# ---- housing, numbers from lipotester_housing.scad; the clear panel is 24 mm above the board ----
LID = 24
SCREWS = [(16, 3), (129.5, 3), (4, 97), (69, 97), (156, 97)]
OX, OY = 83, 58
keep = [("display", (OX - 22.25, OY - 18.5, OX + 22.25, OY + 18.5, LID - 3.2, LID)),
        ("display plug", (OX - 15.25, OY - 10, OX + 15.25, OY + 10, LID - 9.2, LID))]
for sy in (-15.5, 15.5):
    keep.append(("display bar", (OX - 30.95, OY + sy - 3.25, OX + 30.95, OY + sy + 3.25, LID - 11, LID)))
for x0 in (-20, 12):     # lips on the display bars
    for y0 in (-20, 18.7):
        keep.append(("display bar", (OX + x0, OY + y0, OX + x0 + 8, OY + y0 + 1.6, LID - 11, LID)))
for bx, by in ((18, 77), (44, 77), (124, 77)):
    keep.append(("button", (bx - 6, by - 6, bx + 6, by + 6, LID - 18, LID)))
closest = {}
for r, b in solids:
    if b[0] < 0 or b[1] < 0 or b[2] > 160 or b[3] > 100:
        fail(r, "over the board edge")
    if b[5] > LID - 1:
        fail(r, "touches the panel")
    for name, k in keep:
        g = gap(b, k)
        closest[name] = min(closest.get(name, (99, "")), (g, r))
        if g < 0:
            fail(r, "hits", name, f"{-g:.1f} mm")
    for sx, sy in SCREWS:
        d = math.hypot(max(b[0] - sx, sx - b[2], 0), max(b[1] - sy, sy - b[3], 0)) - 3.2
        closest["screw post"] = min(closest.get("screw post", (99, "")), (d, r))
        if d < 0:
            fail(r, "hits the screw post at", (sx, sy))
# slot in the front edge for the eight wires down to the load plate
SLOT = (10, 95.5, 62, 100)
for (s, h), who in used.items():
    if SLOT[0] - 1 < X(h) < SLOT[2] + 1 and Y(s) > SLOT[1] - 1:
        fail("hole", (s, h), who, "is in the wire slot")
for r, b in solids:
    if b[0] < SLOT[2] and b[2] > SLOT[0] and b[3] > SLOT[1]:
        fail(r, "covers the wire slot")
for (s, h), who in used.items():
    for sx, sy in SCREWS:
        if math.hypot(X(h) - sx, Y(s) - sy) < 3.5 + 1:
            fail("solder joint", (s, h), who, "under the washer at", (sx, sy))
print("closest to the housing, mm:", {k: (round(v[0], 1), v[1]) for k, v in closest.items()})
if __name__ == "__main__":
    print(f"{len(PARTS)} parts, {len(nets)} nets, {sum(map(len, CUTS.values()))} cuts, "
          f"{sum(k == 'link' for *_, k in LINKS)} straight links, {sum(k == 'wire' for *_, k in LINKS)} wires, "
          f"{bad} problems")
    sys.exit(bad > 0)
