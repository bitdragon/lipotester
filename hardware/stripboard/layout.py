"""Stripboard layout: every part, cut and link by strip and hole.

Seen from the component side with the USB edge at the top: strips 1 to 38 from
top to bottom, holes 1 to 62 from left to right. A position is (strip, hole).
"""
STRIPS, HOLES = 38, 62

PARTS = {}   # ref -> dict(pins={pin: (strip, hole)}, kind, value, stand)
LINKS = []   # (from, to, net, kind); kind "link" = straight, "wire" = routed freely
CUTS = {}    # strip -> holes


def part(ref, kind, value, pins, **k):
    PARTS[ref] = dict(kind=kind, value=value, pins={str(p): h for p, h in pins.items()}, **k)


def two(ref, kind, value, a, b, **k):
    part(ref, kind, value, {1: a, 2: b}, **k)


def link(a, b, net, kind="link"):
    LINKS.append((a, b, net, kind))


def cut(hole, *strips):
    for s in strips:
        CUTS.setdefault(s, set()).add(hole)


def span(a, b):
    return range(a, b + 1)


# ---- balance plug and dividers, strips 3 to 9 ----
part("J2", "xh", "Balance", {k + 1: (3 + k, 4) for k in range(7)})
for k in range(7):
    two(f"R{11 + k}", "r", "49k9", (3 + k, 6), (3 + k, 10))
    two(f"R{18 + k}", "r", "5k11", (3 + k, 11 + k), (13, 11 + k))
cut(8, *span(3, 9))
cut(19, *span(3, 9))

# ---- ADC modules, strips 3 to 12: VDD GND SCL SDA ADDR ALRT A0 A1 A2 A3 ----
for n, h in enumerate((20, 28, 36, 44)):
    part(f"A{n + 1}", "adc", ("0x48", "0x49", "0x4A", "0x4B")[n], {p: (2 + p, h) for p in span(1, 10)})
    two(f"C{11 + n}", "c", "100n", (3, h + 1), (4, h + 1))
for h in (27, 35, 43):
    cut(h, *span(7, 12))
link((7, 22), (4, 22), "GND")
link((7, 30), (3, 30), "+3V3")
link((7, 38), (6, 38), "SDA")
link((7, 46), (5, 46), "SCL")

link((3, 18), (10, 21), "S0", "wire")
link((4, 18), (9, 21), "S1", "wire")
link((5, 18), (11, 21), "S2", "wire")
link((6, 18), (9, 29), "S3", "wire")
link((7, 18), (11, 29), "S4", "wire")
link((8, 18), (9, 37), "S5", "wire")
link((9, 18), (11, 37), "S6", "wire")
link((9, 22), (12, 22), "S1")
link((9, 31), (12, 31), "S3")
link((9, 39), (12, 39), "S5")
link((11, 26), (10, 29), "S2", "wire")
link((11, 34), (10, 37), "S4", "wire")
two("C1", "c", "100n", (10, 23), (13, 23))
two("C2", "c", "100n", (12, 24), (13, 24))
two("C3", "c", "100n", (11, 25), (13, 25))
two("C4", "c", "100n", (12, 32), (13, 32))
two("C5", "c", "100n", (11, 33), (13, 33))
two("C6", "c", "100n", (12, 40), (13, 40))
two("C7", "c", "100n", (11, 41), (13, 41))
two("R25", "r", "2k0", (9, 45), (13, 45))
two("C8", "c", "100n", (9, 46), (13, 46))
two("C9", "c", "100n", (11, 47), (13, 47))
two("C10", "c", "100n", (12, 48), (13, 48))

# I2C pull-ups on strips 1 and 2
two("R28", "r", "4k75", (1, 40), (5, 40))
two("R29", "r", "4k75", (2, 41), (6, 41))
link((1, 39), (2, 39), "+3V3")
link((2, 42), (3, 42), "+3V3")
# keeps 3.3 V away from the two screws in strip 1
cut(37, 1, 2)
cut(44, 1, 2)

# ---- ESP32 on sockets, USB towards the top edge ----
ESP_LEFT, ESP_RIGHT = 52, 61
esp = {f"J3-{i}": (26 - i, ESP_LEFT) for i in span(1, 22)}
esp.update({f"J1-{i}": (26 - i, ESP_RIGHT) for i in span(1, 22)})
part("A5", "esp", "ESP32-S3-DevKitC-1", esp)
cut(56, *span(5, 25))
cut(51, *span(5, 16), *span(21, 23))
link((4, 53), (5, 53), "GND")
link((24, 57), (3, 57), "+3V3")
link((24, 59), (25, 59), "+3V3")
link((25, 60), (31, 60), "+3V3")
link((22, 59), (6, 48), "SDA", "wire")
link((21, 59), (5, 48), "SCL", "wire")
link((5, 58), (27, 58), "+5V")
link((8, 53), (26, 53), "FIRE")

# ---- grounds and 3.3 V between the zones ----
link((4, 43), (13, 43), "GND")
link((3, 49), (14, 49), "+3V3")
link((3, 27), (15, 27), "+3V3")
cut(51, 13)

# ---- one-shot, strips 14 to 21 ----
part("U1", "dip", "CD74HC4538E", {**{p: (13 + p, 38) for p in span(1, 8)}, **{p: (30 - p, 41) for p in span(9, 16)}})
cut(39, 14, 15, 16, 17, 18, 20, 21)          # strip 19 stays: PULSE is on both sides
two("C18", "c", "100n", (14, 44), (13, 44))
link((14, 37), (13, 37), "GND")
link((15, 42), (13, 42), "GND")
link((17, 43), (14, 43), "+3V3")
link((18, 44), (25, 44), "GND")
two("R31", "r", "100k", (15, 29), (15, 33))
cut(31, 15)
two("C16", "film5", "220n", (15, 35), (13, 35))
link((18, 36), (20, 36), "Q1n")
two("R30", "r", "10k", (17, 35), (21, 35))
two("R32", "r", "470k", (17, 44), (16, 44), stand=True)
two("R33", "r", "47R5", (16, 45), (16, 47), stand=True)
cut(46, 16)
two("C17", "film22", "4u7", (16, 49), (25, 49))
cut(45, 17, 18, 20)
link((21, 42), (22, 42), "LOCKOUT")
link((22, 37), (16, 37), "LOCKOUT")
cut(35, 18, 22)
cut(32, 17, 21)
cut(33, 20)
link((26, 33), (17, 33), "FIRE")
link((21, 36), (23, 36), "GND")
link((23, 43), (25, 43), "GND")

# ---- gate driver, turned by 180 degrees: inputs on the right ----
part("U2", "dip", "TC4427ACPA", {4: (19, 27), 3: (20, 27), 2: (21, 27), 1: (22, 27),
                                 5: (19, 24), 6: (20, 24), 7: (21, 24), 8: (22, 24)}, turned=True)
cut(25, 19, 20, 21, 22)
link((26, 28), (21, 28), "FIRE")
two("R34", "r", "10k", (19, 29), (23, 29))
link((20, 30), (23, 30), "GND")
two("C19", "c", "100n", (20, 22), (23, 22))
link((27, 21), (20, 21), "+5V")

# ---- 5 V supply ----
part("PS1", "recom", "R-78HB5.0-0.5", {1: (16, 8), 2: (17, 8), 3: (18, 8)})
two("C15", "elko", "47u 63V", (16, 14), (14, 14))
two("D3", "d", "1N5817", (18, 15), (18, 11))   # 1 = cathode
cut(13, 18)
cut(18, 16)
link((18, 17), (20, 17), "+5V")
link((17, 10), (23, 10), "GND")
link((14, 11), (17, 11), "GND")

# ---- terminals to the load plate, strip 35 ----
for ref, h, name in (("J3", 3, "Supply"), ("J4", 11, "Gates"), ("J5", 19, "Shunt"), ("J6", 27, "Pack sense")):
    part(ref, "term", name, {1: (35, h), 2: (35, h + 2)})
    cut(h + 1, 35)
    cut(h + 5, 35)
link((35, 1), (16, 1), "VLOAD")
link((35, 7), (23, 7), "GND")
link((35, 9), (21, 9), "GATE1")
link((35, 15), (19, 15), "GATE2")
link((35, 17), (31, 16), "SHUNT_S+")
link((35, 23), (32, 22), "SHUNT_S-")
two("R26", "r", "47R5", (31, 17), (31, 21))
two("R27", "r", "47R5", (32, 23), (32, 27))
cut(19, 31)
cut(25, 32)
cut(30, 31, 32)
link((31, 23), (11, 50), "I+", "wire")
link((32, 28), (12, 50), "I-", "wire")
link((35, 25), (9, 50), "PACK_DIV", "wire")
link((35, 31), (10, 50), "PACK_S-", "wire")

# ---- panel: display header, buttons, probe ----
part("J10", "hdr", "Display", {p: (30 + p, 34) for p in span(1, 7)})
cut(36, 35)
for ref, h, name in (("J7", 39, "Test, up"), ("J8", 47, "Down, GND"), ("J9", 55, "Probe")):
    part(ref, "term", name, {1: (35, h), 2: (35, h + 2)})
    cut(h + 1, 35)
    if ref != "J9":
        cut(h + 5, 35)
for pin, a in ((3, 17), (4, 16), (5, 18), (6, 19), (7, 20)):
    net = {3: "OLED_DIN", 4: "OLED_CLK", 5: "OLED_CS", 6: "OLED_DC", 7: "OLED_RST"}[pin]
    link((a, 59), (30 + pin, 35), net, "wire")
link((25, 46), (32, 46), "GND")
link((35, 51), (32, 51), "GND")
link((35, 53), (31, 53), "+3V3")
link((14, 59), (35, 37), "BTN_TEST", "wire")
link((17, 46), (35, 43), "BTN_UP", "wire")
link((18, 46), (35, 45), "BTN_DOWN", "wire")
link((20, 47), (29, 47), "TEMP")
link((29, 59), (35, 59), "TEMP")
two("R35", "r", "4k75", (29, 41), (29, 45))
cut(43, 29)
link((31, 40), (29, 40), "+3V3")
