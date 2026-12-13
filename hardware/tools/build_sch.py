#!/usr/bin/env python3
"""Generate hardware/touch-snowflake.kicad_sch (one A4 sheet) and the project symbol library.

The sheet reads left to right in signal order: coin cell, touch electrode, Darlington
pair, PNP switch, six LED branches. Every net carries the same name as on the board
(design.py), so DRC's schematic-parity check compares like with like.
Re-running regenerates the sheet; UUIDs are deterministic so diffs stay small.
"""
import copy
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Q, parse, dump, find, findall  # noqa: E402
import design  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
SCH = os.path.join(HW, design.PROJECT + ".kicad_sch")
SYMLIB = os.path.join(HW, design.LIB + ".kicad_sym")
KISYM = "/usr/share/kicad/symbols"
NS = uuid.UUID("3b9d1c52-7e0a-4c1e-9a55-6f1d2a8e4b70")


def uid(*parts):
    return Q(str(uuid.uuid5(NS, "/".join(str(p) for p in parts))))


ROOT = uid("root")


def font(size=1.27, hide=False, justify=None, bold=False):
    f = ["font", ["size", size, size]]
    if bold:
        f.append(["bold", "yes"])
    e = ["effects", f]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


# ------------------------------------------------------------------ symbols
def touchpad_symbol():
    """Two interleaved combs: pin 1 (supply) on top, pin 2 (sense) below."""
    name = "TouchPad"
    g = []

    def pl(pts, w=0.254):
        g.append(["polyline", ["pts"] + [["xy", x, y] for x, y in pts],
                  ["stroke", ["width", w], ["type", "default"]], ["fill", ["type", "none"]]])
    pl([(-3.81, 2.54), (3.81, 2.54)])
    pl([(0, 2.54), (0, 5.08)])
    for x in (-3.81, -1.27, 1.27, 3.81):
        pl([(x, 2.54), (x, -0.635)])
    pl([(-3.81, -2.54), (3.81, -2.54)])
    pl([(0, -2.54), (0, -5.08)])
    for x in (-2.54, 0.0, 2.54):
        pl([(x, -2.54), (x, 0.635)])
    sym = ["symbol", Q(name),
           ["pin_names", ["offset", 0.254], ["hide", "yes"]],
           ["exclude_from_sim", "no"], ["in_bom", "no"], ["on_board", "yes"],
           ["property", Q("Reference"), Q("TP"), ["at", 5.08, 1.27, 0], font(justify="left")],
           ["property", Q("Value"), Q("TouchPad"), ["at", 5.08, -1.27, 0], font(justify="left")],
           ["property", Q("Footprint"), Q(design.FP_TOUCH), ["at", 0, 0, 0], font(hide=True)],
           ["property", Q("Datasheet"), Q(""), ["at", 0, 0, 0], font(hide=True)],
           ["property", Q("Description"), Q("Two-terminal touch electrode; a fingertip bridges the pads"),
            ["at", 0, 0, 0], font(hide=True)],
           ["symbol", Q(name + "_0_1")] + g,
           ["symbol", Q(name + "_1_1"),
            ["pin", "passive", "line", ["at", 0, 7.62, 270], ["length", 2.54],
             ["name", Q("A"), font()], ["number", Q("1"), font()]],
            ["pin", "passive", "line", ["at", 0, -7.62, 90], ["length", 2.54],
             ["name", Q("B"), font()], ["number", Q("2"), font()]]],
           ["embedded_fonts", "no"]]
    return sym


def write_symlib(sym):
    lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", Q("kicad_symbol_editor")],
           ["generator_version", Q("9.0")], sym]
    open(SYMLIB, "w").write(dump(lib) + "\n")


_libcache = {}


def libsym(lib, name):
    """Flattened copy of a library symbol, named lib:name, ready for lib_symbols."""
    if lib not in _libcache:
        _libcache[lib] = {s[1]: s for s in findall(parse(open(os.path.join(KISYM, lib + ".kicad_sym")).read()), "symbol")}
    syms = _libcache[lib]
    s = copy.deepcopy(syms[name])
    ext = find(s, "extends")
    if ext:
        base = copy.deepcopy(syms[ext[1]])
        props = {p[1]: p for p in findall(s, "property")}
        out = [x for x in base if not (isinstance(x, list) and x and x[0] == "property")]
        for p in findall(base, "property"):
            out.insert(len(out) - 0, props.pop(p[1], p))
        for p in props.values():
            out.append(p)
        for sub in findall(out, "symbol"):
            sub[1] = Q(sub[1].replace(ext[1], name, 1))
        s = out
        # keep property entries before sub-symbols, as KiCad writes them
        head = [x for x in s if not (isinstance(x, list) and x and x[0] in ("symbol", "embedded_fonts"))]
        tail = [x for x in s if isinstance(x, list) and x and x[0] in ("symbol", "embedded_fonts")]
        s = head + tail
    s[1] = Q(lib + ":" + name)
    return s


# ------------------------------------------------------------------ placement model
PINS = {}       # lib_id -> {num: (x, y)} in symbol coordinates (y up)


def pins_of(sym):
    out = {}
    for sub in findall(sym, "symbol"):
        for p in findall(sub, "pin"):
            at = find(p, "at")
            out[str(find(p, "number")[1])] = (float(at[1]), float(at[2]))
    return out


ITEMS = []
SYMS = {}       # ref -> (lib_id, x, y, rot, mirror)


def world(ref, num):
    lib_id, x, y, rot, mirror = SYMS[ref]
    px, py = PINS[lib_id][num]
    u, w = px, -py
    if mirror == "x":
        w = -w
    if rot == 90:
        u, w = w, -u
    elif rot == 180:
        u, w = -u, -w
    elif rot == 270:
        u, w = -w, u
    return (round(x + u, 3), round(y + w, 3))


def symbol(ref, lib_id, x, y, value, rot=0, mirror=None, footprint="", ref_at=None, val_at=None,
           in_bom=True, on_board=True, hide_ref=False):
    SYMS[ref] = (lib_id, x, y, rot, mirror)
    fa = 90 if rot in (90, 270) else 0
    just = None if ref.startswith("#") else "left"
    rx, ry = ref_at or (x + 2.54, y - 1.27)
    vx, vy = val_at or (x + 2.54, y + 1.27)
    s = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]]
    if mirror:
        s.append(["mirror", mirror])
    s += [["unit", 1], ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
          ["on_board", "yes" if on_board else "no"], ["dnp", "no"], ["uuid", uid("sym", ref)],
          ["property", Q("Reference"), Q(ref), ["at", rx, ry, fa], font(justify=just, hide=hide_ref)],
          ["property", Q("Value"), Q(value), ["at", vx, vy, fa], font(justify=just)],
          ["property", Q("Footprint"), Q(footprint), ["at", x, y, 0], font(hide=True)],
          ["property", Q("Datasheet"), Q(""), ["at", x, y, 0], font(hide=True)]]
    if ref in design.PARTS:
        s.append(["property", Q("Description"), Q(design.PARTS[ref][3]), ["at", x, y, 0], font(hide=True)])
    for num in PINS[lib_id]:
        s.append(["pin", Q(num), ["uuid", uid("pin", ref, num)]])
    s.append(["instances", ["project", Q(design.PROJECT),
                            ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", 1]]]])
    ITEMS.append(s)


def part(ref, lib_id, x, y, rot=0, mirror=None, **kw):
    value, fp, _, _ = design.PARTS[ref]
    symbol(ref, lib_id, x, y, value, rot, mirror, footprint=fp, **kw)


_pwr = [0]


def power(kind, at, value=None):
    _pwr[0] += 1
    ref = "#PWR%02d" % _pwr[0] if kind != "PWR_FLAG" else "#FLG%02d" % _pwr[0]
    lib_id = "power:" + kind
    x, y = at
    val = value or kind
    if kind == "GND":
        symbol(ref, lib_id, x, y, val, ref_at=(x, y + 6.35), val_at=(x, y + 3.81),
               in_bom=False, on_board=False, hide_ref=True)
    else:
        symbol(ref, lib_id, x, y, val, ref_at=(x, y - 6.35), val_at=(x, y - 3.81),
               in_bom=False, on_board=False, hide_ref=True)


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        ITEMS.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                      ["stroke", ["width", 0], ["type", "default"]], ["uuid", uid("w", a, b)]])


def junction(p):
    ITEMS.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0], ["uuid", uid("j", p)]])


def label(name, p, rot=0, justify="left bottom"):
    ITEMS.append(["label", Q(name), ["at", p[0], p[1], rot], ["fields_autoplaced", "yes"],
                  font(justify=justify), ["uuid", uid("l", name, p)]])


def note(s, p, size=1.27, bold=False):
    ITEMS.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", p[0], p[1], 0],
                  font(size, justify="left top", bold=bold), ["uuid", uid("t", s[:40], p)]])


def box(x0, y0, x1, y1):
    ITEMS.append(["rectangle", ["start", x0, y0], ["end", x1, y1],
                  ["stroke", ["width", 0.1524], ["type", "dash"]], ["fill", ["type", "none"]],
                  ["uuid", uid("box", x0, y0)]])


# ------------------------------------------------------------------ the circuit
def draw():
    R, C, LED = "Device:R", "Device:C", "Device:LED"
    BAT, NPN, PNP = "Device:Battery_Cell", "Transistor_BJT:2N3904", "Transistor_BJT:2N3906"
    TP = design.LIB + ":TouchPad"
    VB = ("+BATT", "VBAT")
    Y = 114.3          # main signal line
    YT = 101.6         # Darlington collectors / PNP base line

    # coin cell + power flags
    part("BT1", BAT, 35.56, 99.06, ref_at=(39.37, 97.79), val_at=(39.37, 100.33))
    wire(world("BT1", "1"), (35.56, 86.36))
    power(VB[0], (35.56, 86.36), VB[1])
    power("PWR_FLAG", (25.4, 86.36))
    wire((25.4, 86.36), (35.56, 86.36))
    junction((35.56, 86.36))
    wire(world("BT1", "2"), (35.56, 111.76))
    power("GND", (35.56, 111.76))
    power("PWR_FLAG", (25.4, 111.76))
    wire((25.4, 111.76), (35.56, 111.76))
    junction((35.56, 111.76))

    # touch electrode and series resistor
    part("TP1", TP, 63.5, 99.06, ref_at=(68.58, 97.79), val_at=(68.58, 100.33), in_bom=False)
    power(VB[0], world("TP1", "1"), VB[1])
    part("R1", R, 78.74, Y, rot=90, ref_at=(76.2, Y - 3.81), val_at=(76.2, Y + 5.08))
    wire(world("TP1", "2"), (63.5, Y), world("R1", "1"))
    label("TOUCH", (64.77, Y))

    # BASE1 node: 10M pull-down, 100n afterglow capacitor, Q1 base
    part("Q1", NPN, 127.0, Y, ref_at=(132.08, Y - 1.27), val_at=(132.08, Y + 1.27))
    wire(world("R1", "2"), world("Q1", "2"))
    label("BASE1", (85.09, Y))
    for ref, lib, x in (("R2", R, 96.52), ("C1", C, 109.22)):
        part(ref, lib, x, Y + 10.16, ref_at=(x + 2.54, Y + 8.89), val_at=(x + 2.54, Y + 11.43))
        top, bot = world(ref, "1"), world(ref, "2")
        wire((x, Y), top)
        junction((x, Y))
        power("GND", bot)

    # Darlington: Q1 emitter -> Q2 base, collectors tied (DC)
    part("Q2", NPN, 144.78, Y + 10.16, ref_at=(149.86, Y + 8.89), val_at=(149.86, Y + 11.43))
    e1, b2 = world("Q1", "1"), world("Q2", "2")
    wire(e1, (e1[0], b2[1]), b2)
    label("BASE2", (e1[0], b2[1] - 2.54))
    part("R3", R, 134.62, b2[1] + 10.16, ref_at=(137.16, b2[1] + 8.89), val_at=(137.16, b2[1] + 11.43))
    wire((134.62, b2[1]), world("R3", "1"))
    junction((134.62, b2[1]))
    power("GND", world("R3", "2"))
    power("GND", world("Q2", "1"))
    c1, c2 = world("Q1", "3"), world("Q2", "3")
    wire(c1, (c1[0], YT), (c2[0], YT))
    wire(c2, (c2[0], YT))
    junction((c2[0], YT))

    # PNP high-side switch
    part("R4", R, 160.02, YT, rot=90, ref_at=(157.48, YT - 3.81), val_at=(157.48, YT + 5.08))
    wire((c2[0], YT), world("R4", "1"))
    label("DC", (c2[0] + 1.27, YT))
    part("Q3", PNP, 185.42, YT, mirror="x", ref_at=(190.5, YT - 1.27), val_at=(190.5, YT + 1.27))
    wire(world("R4", "2"), world("Q3", "2"))
    # rot 180 flips the field justification, so these anchors sit left of the body
    part("R5", R, 172.72, YT - 11.43, rot=180, ref_at=(170.18, YT - 12.7), val_at=(170.18, YT - 10.16))
    wire(world("R5", "1"), (172.72, YT))
    junction((172.72, YT))
    power(VB[0], world("R5", "2"), VB[1])
    power(VB[0], world("Q3", "1"), VB[1])
    label("Q3B", (165.1, YT))

    # LED_A bus and six LED branches
    cq = world("Q3", "3")
    xs = [205.74 + 12.7 * k for k in range(6)]
    wire(cq, (cq[0], Y), (xs[-1], Y))
    label("LED_A", (cq[0] + 1.27, Y))
    for k, x in enumerate(xs):
        rref, dref = "R%d" % (6 + k), "D%d" % (1 + k)
        part(rref, R, x, Y + 7.62, ref_at=(x + 2.54, Y + 6.35), val_at=(x + 2.54, Y + 8.89))
        part(dref, LED, x, Y + 21.59, rot=90, ref_at=(x + 5.08, Y + 20.32), val_at=(x + 5.08, Y + 22.86))
        wire((x, Y), world(rref, "1"))
        if k < 5:
            junction((x, Y))
        wire(world(rref, "2"), world(dref, "2"))
        label("A%d" % (k + 1), (x, Y + 13.97), 180, "right bottom")
        power("GND", world(dref, "1"))

    # annotations: a title inside each box, the explanation under it
    blocks = (
        ((17.78, 76.2, 48.26, 120.65), "Power", "One CR2032 (3 V).\nNo switch: when idle the\ncircuit draws only leakage (pA)."),
        ((53.34, 76.2, 152.4, 142.24), "Touch sense + Darlington amplifier",
         "A fingertip (about 0.5 to 10 MOhm) bridges TP1 and lets a few hundred nA into BASE1.\n"
         "Q1 and Q2 multiply it by roughly hFE1 x hFE2 (10^4 or more), enough to pull R4 low.\n"
         "R2 keeps the base off when nobody touches; C1 with R2 gives the ~1 s afterglow fade;\n"
         "R3 drains Q1's leakage so Q2 stays off when warm."),
        ((154.94, 76.2, 198.12, 109.22), "PNP high-side switch",
         "A Darlington cannot saturate (Vce >= 0.7 V), leaving\ntoo little for a 2.8 V white LED from 3 V.\n"
         "Q3 saturates (about 0.1 V) instead."),
        ((199.39, 109.22, 276.86, 147.32), "Six LEDs, one per arm",
         "Each LED has its own 47 Ohm resistor: white LEDs in\nparallel without them would hog current.\n"
         "About 2 to 3 mA each from a fresh cell."),
    )
    for (x0, y0, x1, y1), title, body in blocks:
        box(x0, y0, x1, y1)
        note(title, (x0 + 1.27, y0 + 1.27), 1.5, True)
        above = title.startswith("PNP")      # below it would collide with the LED bus
        note(body, (x0, y0 - 6.35) if above else (x0, y1 + 1.27), 1.1)


def main():
    write_symlib(touchpad_symbol())
    libsyms = []
    for lib, name in (("Device", "R"), ("Device", "C"), ("Device", "LED"), ("Device", "Battery_Cell"),
                      ("Transistor_BJT", "2N3904"), ("Transistor_BJT", "2N3906"),
                      ("power", "GND"), ("power", "+BATT"), ("power", "PWR_FLAG")):
        s = libsym(lib, name)
        libsyms.append(s)
        PINS[lib + ":" + name] = pins_of(s)
    tp = touchpad_symbol()
    tp[1] = Q(design.LIB + ":TouchPad")
    libsyms.append(tp)
    PINS[design.LIB + ":TouchPad"] = pins_of(tp)

    draw()
    sch = ["kicad_sch", ["version", "20250114"], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
           ["uuid", ROOT], ["paper", Q("A4")],
           ["title_block", ["title", Q("Touch Snowflake")], ["date", Q(design.YEAR + "-12-13")],
            ["rev", Q(design.REV)], ["company", Q("Harsimranjeet Singh")],
            ["comment", 1, Q("Through-hole touch-activated LED ornament, no microcontroller")],
            ["comment", 2, Q("harsimranjeet.com")]],
           ["lib_symbols"] + libsyms] + ITEMS + [
           ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
    open(SCH, "w").write(dump(sch) + "\n")
    print("wrote", SCH)


if __name__ == "__main__":
    main()
