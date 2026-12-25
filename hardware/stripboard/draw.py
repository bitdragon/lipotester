"""Write plan.html: component side, copper side, 1:1 template and lists."""
from check import PARTS, LINKS, CUTS, STRIPS, HOLES, SCREWS, SLOT, X, Y, bad, body, used

assert not bad, "fix the layout first"
COL = {"+3V3": "#d02020", "+5V": "#e07800", "VLOAD": "#8a1fb0", "GND": "#111"}
color = lambda n: COL.get(n, "#1560c0")
KIND = {"r": "#f3e3c3", "c": "#f6c667", "film5": "#e9a0a0", "film22": "#e9a0a0", "elko": "#b9c7e8", "d": "#cfcfcf",
        "dip": "#d9d9d9", "recom": "#d9d9d9", "xh": "#fbf7e6", "term": "#bfe3bf", "hdr": "#d9d9d9", "adc": "#cfe3f7", "esp": "#cfe3f7"}
links = [l for l in LINKS if l[3] == "link"]
wires = [l for l in LINKS if l[3] == "wire"]
links.sort(key=lambda l: (min(l[0][1], l[1][1]), l[0]))
names = {id(l): f"L{i}" for i, l in enumerate(links, 1)}
names.update({id(l): f"W{i}" for i, l in enumerate(wires, 1)})
pos = lambda p: f"{p[0]}.{p[1]}"


def txt(x, y, s, size=1.1, fill="#000", anchor="middle", extra=""):
    return f'<text x="{x:.2f}" y="{y + size * .35:.2f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def board(mirror=False, cuts_only=False):
    fx = (lambda x: 160 - x) if mirror else (lambda x: x)
    o = ['<rect x="0" y="0" width="160" height="100" rx="1" fill="%s" stroke="#555" stroke-width=".2"/>' % ("#fff" if cuts_only else "#eef3ea")]
    for s in range(1, STRIPS + 1):
        c = "#f0d2b0" if mirror else "#e3dccb"
        if not cuts_only:
            o.append(f'<rect x="1.4" y="{Y(s) - .95:.2f}" width="157.2" height="1.9" fill="{c}"/>')
        o += [txt(fx(0.1) + (-1.2 if not mirror else 1.2), Y(s), s, 1.3), txt(fx(159.9) + (1.2 if not mirror else -1.2), Y(s), s, 1.3)]
        o += [f'<circle cx="{fx(X(h)):.2f}" cy="{Y(s):.2f}" r=".35" fill="{"#bbb" if cuts_only else "#fff"}"/>' for h in range(1, HOLES + 1)]
    for h in range(1, HOLES + 1):
        o += [txt(fx(X(h)), y, h, 1.2, "#000" if h % 5 == 0 else "#777") for y in (-1.2, 101.2)]
    for sx, sy in SCREWS:
        o.append(f'<circle cx="{fx(sx)}" cy="{sy}" r="1.6" fill="#fff" stroke="#c00" stroke-width=".25"/>'
                 + (f'<circle cx="{fx(sx)}" cy="{sy}" r="3.5" fill="none" stroke="#c00" stroke-width=".15" stroke-dasharray=".6 .4"/>'))
    a = fx(SLOT[2]) if mirror else SLOT[0]
    o.append(f'<rect x="{a}" y="{SLOT[1]}" width="{SLOT[2] - SLOT[0]}" height="{SLOT[3] - SLOT[1]}" fill="#fff" stroke="#c00" stroke-width=".25"/>'
             + txt(a + (SLOT[2] - SLOT[0]) / 2, 97.8, "cut out: wires to the load plate", 1.4, "#c00"))
    for s, hs in CUTS.items():
        for h in hs:
            x, y = fx(X(h)), Y(s)
            if mirror:
                o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.15" fill="#fff" stroke="#c00" stroke-width=".25"/>'
                         f'<path d="M{x - .7:.2f} {y - .7:.2f}l1.4 1.4m0 -1.4l-1.4 1.4" stroke="#c00" stroke-width=".3"/>')
            else:
                o.append(f'<rect x="{x - .75:.2f}" y="{y - 1:.2f}" width="1.5" height="2" fill="#eef3ea"/>'
                         f'<path d="M{x - .45:.2f} {y - .45:.2f}l.9 .9m0 -.9l-.9 .9" stroke="#c00" stroke-width=".18"/>')
    return o, fx


def component_side(show_wires):
    o, _ = board()
    for ref in sorted(PARTS, key=lambda r: PARTS[r]["kind"] in ("adc", "esp"), reverse=True):
        p = PARTS[ref]
        k = p["kind"]
        b = body(ref)
        w, h = b[2] - b[0], b[3] - b[1]
        plug = k in ("adc", "esp")
        o.append(f'<rect x="{b[0]:.2f}" y="{b[1]:.2f}" width="{w:.2f}" height="{h:.2f}" rx=".4" fill="{KIND[k]}" '
                 f'fill-opacity="{.35 if plug else .85}" stroke="#444" stroke-width=".15" {"stroke-dasharray=\'1 .5\'" if plug else ""}/>')
        pts = list(p["pins"].items())
        if k in ("r", "d", "c", "film5", "film22", "elko"):
            (a1, q1), (a2, q2) = pts
            o.insert(-1, f'<path d="M{X(q1[1]):.2f} {Y(q1[0]):.2f}L{X(q2[1]):.2f} {Y(q2[0]):.2f}" stroke="#666" stroke-width=".35"/>')
        for pin, (s, hh) in pts:
            first = pin in ("1", "J1-1", "J3-1") and k not in ("r", "c", "film5", "film22")
            x, y = X(hh), Y(s)
            o.append(f'<rect x="{x - .55:.2f}" y="{y - .55:.2f}" width="1.1" height="1.1" fill="#222"/>' if first
                     else f'<circle cx="{x:.2f}" cy="{y:.2f}" r=".5" fill="#222"/>')
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if k in ("r", "d", "c", "film5"):
            vert = pts[0][1][1] == pts[1][1][1]
            if k == "c" or p.get("stand"):
                vert = False
            t = txt(cx, cy, ref, 1.25, extra=f'font-weight="bold" transform="rotate(-90 {cx:.2f} {cy:.2f})"' if vert else 'font-weight="bold"')
        elif k in ("adc", "esp"):
            ty = Y(8) if k == "adc" else b[3] - 3
            t = txt(cx + (1 if k == "adc" else 0), ty, f"{ref} {p['value']}", 1.5, "#0a4a8a", extra='font-weight="bold"')
            if k == "esp":
                t += txt(cx, b[1] + 1.6, "USB this side", 1.4, "#0a4a8a")
        else:
            rot = f'transform="rotate(-90 {cx:.2f} {cy:.2f})"' if h > w * 1.2 else ""
            if k == "term":
                cy -= 2.6
            if k in ("xh", "hdr"):
                cx = b[2] + 1 if k == "hdr" else b[2] - 1
                rot = f'transform="rotate(-90 {cx:.2f} {cy:.2f})"'
            t = txt(cx, cy, f"{ref} {p['value']}", 1.3 if k != "xh" else 1.5, extra=f'font-weight="bold" {rot}')
        o.append(t)
        if k == "elko":
            o.append(txt(X(pts[0][1][1]) - 1.6, Y(pts[0][1][0]), "+", 2.2, "#c00"))
        if k == "d":
            q = pts[0][1]
            o.append(f'<rect x="{b[2] - .9:.2f}" y="{b[1]:.2f}" width=".6" height="{h:.2f}" fill="#333"/>')
        if k == "term":
            lab = {"J3": ("VLOAD", "GND"), "J4": ("GATE1", "GATE2"), "J5": ("S+", "S-"), "J6": ("PACK_DIV", "PACK_S-"),
                   "J7": ("TEST", "UP"), "J8": ("DOWN", "GND"), "J9": ("3V3", "TEMP")}[ref]
            o += [txt(X(q[1]), b[3] - 1.2, n, 1.05) for (_, q), n in zip(pts, lab)]
        if k == "hdr":
            o += [txt(b[0] - .4, Y(q[0]), n, 1.0, anchor="end") for (_, q), n in zip(pts, ("3V3", "GND", "DIN", "CLK", "CS", "DC", "RST"))]
    for l in (links if not show_wires else wires):
        a, b_, net, kind = l
        x1, y1, x2, y2 = X(a[1]), Y(a[0]), X(b_[1]), Y(b_[0])
        c = color(net)
        if kind == "link":
            d = f"M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}"
        else:
            d = f"M{x1:.2f} {y1:.2f}Q{(x1 + x2) / 2 + (y2 - y1) * .06:.2f} {(y1 + y2) / 2 - abs(x2 - x1) * .06:.2f} {x2:.2f} {y2:.2f}"
        o.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width=".8" opacity=".7"/><path d="{d}" fill="none" stroke="{c}" stroke-width=".42"/>')
        o += [f'<circle cx="{x:.2f}" cy="{y:.2f}" r=".5" fill="{c}"/>' for x, y in ((x1, y1), (x2, y2))]
        if kind == "link":
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            o.append(f'<rect x="{mx - 1:.2f}" y="{my - .6:.2f}" width="2" height="1.2" fill="#fff" opacity=".9"/>' + txt(mx, my, names[id(l)], 1.05, c))
        else:
            o += [f'<rect x="{x - 1.1:.2f}" y="{y + .5:.2f}" width="2.2" height="1.1" fill="#fff" opacity=".9"/>' + txt(x, y + 1.05, names[id(l)], 1.05, c)
                  for x, y in ((x1, y1), (x2, y2))]
    return o


def copper_side():
    o, fx = board(mirror=True)
    for (s, h), who in used.items():
        o.append(f'<circle cx="{fx(X(h)):.2f}" cy="{Y(s):.2f}" r=".6" fill="#567"/>')
    return o


def svg(o, w):
    return f'<svg viewBox="-3 -3 166 106" width="{w}mm" height="{w * 106 / 166:.2f}mm" font-family="Liberation Sans, Arial, sans-serif">{"".join(o)}</svg>'


def table(head, rows):
    return ("<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")


def length(a, b):
    return ((X(a[1]) - X(b[1])) ** 2 + (Y(a[0]) - Y(b[0])) ** 2) ** .5


BIG = 398
legend = ('<p>Positions are <b>strip.hole</b>. Component side: strip 1 at the USB edge, hole 1 at the left. '
          'Red ×: cut. Square: pin 1. Red circle: 3.2 mm screw hole, dashed: nylon washer on the copper side. '
          '<span style="color:#d02020">3.3 V</span>, <span style="color:#e07800">5 V</span>, '
          '<span style="color:#8a1fb0">VLOAD</span>, <b>ground</b>, <span style="color:#1560c0">signals</span>.</p>')
order = {"r": 1, "d": 2, "dip": 3, "adc": 4, "esp": 5, "c": 6, "film5": 7, "elko": 8, "recom": 9, "film22": 10, "xh": 11, "hdr": 12, "term": 13}
small = sorted((r for r in PARTS if PARTS[r]["kind"] in ("r", "d", "c", "film5", "film22", "elko")), key=lambda r: (order[PARTS[r]["kind"]], int(r[1:])))


def pins(r):
    p = PARTS[r]["pins"]
    v = list(p.values())
    return [r + (", standing" if PARTS[r].get("stand") else ""), PARTS[r]["value"],
            pos(v[0]) + {"C15": " (+)", "D3": " (band)"}.get(r, ""), pos(v[1])]


big = [[r, PARTS[r]["value"], "; ".join(f"{k} = {pos(PARTS[r]['pins'][k])}" for k in ks)] for r, ks in (
    ("U1", ("1", "8", "9", "16")), ("U2", ("1", "4", "5", "8")), ("A1", ("1", "10")), ("A2", ("1", "10")), ("A3", ("1", "10")), ("A4", ("1", "10")),
    ("A5", ("J1-1", "J1-22", "J3-1", "J3-22")), ("PS1", ("1", "3")), ("J2", ("1", "7")), ("J10", ("1", "7")),
    ("J3", ("1", "2")), ("J4", ("1", "2")), ("J5", ("1", "2")), ("J6", ("1", "2")), ("J7", ("1", "2")), ("J8", ("1", "2")), ("J9", ("1", "2")))]
ncuts = sum(map(len, CUTS.values()))
html = f"""<!DOCTYPE html><meta charset="utf-8"><title>LiPo tester stripboard plan</title><style>
@page {{ size: A3 landscape; margin: 9mm }} @page small {{ size: A4 landscape; margin: 9mm }}
body {{ font: 10pt "Liberation Sans", Arial, sans-serif; margin: 0 }} section {{ break-after: page }} section:last-child {{ break-after: auto }}
.s {{ page: small }} h1 {{ font-size: 14pt; margin: 0 0 1mm }} p {{ margin: 0 0 1.5mm }} svg {{ display: block }}
.cols {{ columns: 4; column-gap: 6mm }} table {{ border-collapse: collapse; font-size: 7.3pt; margin-bottom: 2mm; width: 100% }}
td, th {{ border-bottom: .2mm solid #bbb; text-align: left; padding: .12mm 1mm; vertical-align: top }} tr {{ break-inside: avoid }} h2 {{ font-size: 10.5pt; margin: 0 0 1mm }}
</style>
<section><h1>1. Component side: parts and {len(links)} straight links</h1>{legend}{svg(component_side(False), BIG)}</section>
<section><h1>2. Component side: {len(wires)} insulated wires, routed freely</h1>{legend}{svg(component_side(True), BIG)}</section>
<section><h1>3. Copper side, mirrored: {ncuts} cuts</h1><p>Seen from the solder side, USB edge at the top, hole 1 at the <b>right</b>. Gray dots are soldered holes. A cut goes exactly at a hole, with a 3.5 to 4 mm drill turned by hand.</p>{svg(copper_side(), BIG)}</section>
<section class="s"><h1>4. Copper side 1:1, to lay on the board</h1><p>Print at 100 %. The frame must measure 160 × 100 mm and the dots must match the holes.</p>{svg(board(mirror=True, cuts_only=True)[0], 166)}</section>
<section class="s"><h1>5. Lists</h1><div class="cols">
<h2>Cuts ({ncuts})</h2>{table(("Strip", "Holes"), [(s, ", ".join(map(str, sorted(CUTS[s])))) for s in sorted(CUTS)])}
<h2>Straight links ({len(links)})</h2>{table(("", "From", "To", "Net"), [(names[id(l)], pos(l[0]), pos(l[1]), l[2]) for l in links])}
<h2>Wires ({len(wires)})</h2>{table(("", "From", "To", "Net", "mm"), [(names[id(l)], pos(l[0]), pos(l[1]), l[2], f"{length(l[0], l[1]) + 15:.0f}") for l in wires])}
<h2>Resistors, diode, capacitors</h2>{table(("", "Value", "Pin 1", "Pin 2"), [pins(r) for r in small])}
<h2>Sockets, connectors, supply</h2>{table(("", "", "Pin = position"), big)}
</div></section>"""
open("plan.html", "w").write(html)
print("plan.html written")
