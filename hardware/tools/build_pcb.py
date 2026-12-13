#!/usr/bin/env python3
"""Generate hardware/touch-snowflake.kicad_pcb from design.py.

Everything is placed in polar coordinates around the board centre so the six arms
stay exactly symmetric:

  centre       gold snowflake touch electrode (TP1), CR2032 holder on the back
  r = 19 mm    LED_A ring on the front, through the inner pad of each LED resistor
  r = 24 mm    driver parts, in the gaps between the arms
  arms         47 Ω resistor (r 19 to 26.6), white LED (r 37), hanging hole (r 44)

Front copper carries the LED ring and the short links inside each gap; back copper
carries a GND pour plus the few links that have to pass under an arm.
Re-running regenerates the board from scratch.
"""
import math
import os
import sys
import uuid

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
PCB = os.path.join(HW, design.PROJECT + ".kicad_pcb")
FPDIR = "/usr/share/kicad/footprints"
PRETTY = os.path.join(HW, design.LIB + ".pretty")

CX, CY = 100.0, 100.0
ARMS = [90, 30, -30, -90, -150, 150]           # arm directions, degrees CCW from +x
R_RING = 19.0                                   # LED_A ring radius
R_PART = 24.0                                   # driver-part radius
R_LED = 37.0
R_HOLE = 44.0
ARM_HW = 4.6                                    # arm half-width
CORE_R = 32.0                                   # core hexagon circumradius
TIP_R = 5.4                                     # tip hexagon circumradius
T_OFF = 1.27                                    # resistor/LED-anode tangential offset
W_SIG, W_RING, W_PWR = 0.4, 0.5, 0.5
TRK_IN, TRK_MID, TRK_OUT = 20.6, 21.2, 21.8     # back-side arc radii
R_FRONT_ARC = 21.5                              # front link arcs inside a gap

mm = pcbnew.FromMM
SCH_NS = uuid.UUID("3b9d1c52-7e0a-4c1e-9a55-6f1d2a8e4b70")   # must match build_sch.py


def v(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def polar(r, deg):
    a = math.radians(deg)
    return (CX + r * math.cos(a), CY - r * math.sin(a))


def unit(deg):
    a = math.radians(deg)
    return (math.cos(a), -math.sin(a))


def tang(deg):
    """Counter-clockwise tangent at angle deg (board coordinates, y down)."""
    a = math.radians(deg)
    return (-math.sin(a), -math.cos(a))


def add(p, q, s=1.0):
    return (p[0] + s * q[0], p[1] + s * q[1])


def ang_of(p):
    return math.degrees(math.atan2(-(p[1] - CY), p[0] - CX))


# ------------------------------------------------------------------ geometry
def poly_from(points):
    s = pcbnew.SHAPE_POLY_SET()
    s.NewOutline()
    for x, y in points:
        s.Append(mm(x), mm(y))
    return s


def ngon(cx, cy, r, n, rot=0.0):
    return [(cx + r * math.cos(math.radians(rot + 360 * i / n)),
             cy - r * math.sin(math.radians(rot + 360 * i / n))) for i in range(n)]


def capsule(p, q, hw, n=12):
    """Stadium from p to q with half-width hw, as a polygon."""
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    pts = []
    for i in range(n + 1):                      # cap around q
        a = ang - math.pi / 2 + math.pi * i / n
        pts.append((q[0] + hw * math.cos(a), q[1] + hw * math.sin(a)))
    for i in range(n + 1):                      # cap around p
        a = ang + math.pi / 2 + math.pi * i / n
        pts.append((p[0] + hw * math.cos(a), p[1] + hw * math.sin(a)))
    return pts


def union(polys):
    acc = pcbnew.SHAPE_POLY_SET()
    for p in polys:
        acc.BooleanAdd(poly_from(p))
    acc.Simplify()
    return acc


def rounded(s, r):
    """Round concave corners (close) then convex corners (open) by radius r."""
    e = mm(0.005)
    s.Inflate(mm(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, e)
    s.Inflate(-mm(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, e)
    s.Inflate(-mm(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, e)
    s.Inflate(mm(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, e)
    s.Simplify()
    return s


def branch_pairs(arm):
    """(root, tip, half-width) for the dendrite branches of one arm."""
    out = []
    for r0, length, hw, spread in ((30.5, 12.5, 1.7, 58), (38.6, 6.2, 1.25, 52)):
        root = polar(r0, arm)
        for side in (+spread, -spread):
            out.append((root, add(root, unit(arm + side), length), hw))
    return out


def outline():
    polys = [ngon(CX, CY, CORE_R, 6, 90)]
    for a in ARMS:
        polys.append(capsule((CX, CY), polar(R_HOLE - 1.0, a), ARM_HW))
        polys.append(ngon(*polar(R_HOLE, a), TIP_R, 6, a))
        for root, tip, hw in branch_pairs(a):
            polys.append(capsule(root, tip, hw))
    return rounded(union(polys), 0.8)


# ------------------------------------------------------------------ touch electrode
def touch_polys():
    """(A, B) electrode polygons in footprint-local mm (y down).

    A (VBAT) is a six-spoke star with barbs; B (TOUCH) is the disc around it minus
    A grown by the 0.5 mm gap, so the two interleave everywhere a fingertip lands.
    """
    a_parts = [ngon(0, 0, 1.9, 32)]
    for k in range(6):
        d = 90 + 60 * k
        u = (math.cos(math.radians(d)), -math.sin(math.radians(d)))
        a_parts.append(capsule((0, 0), (6.6 * u[0], 6.6 * u[1]), 0.5))
        for r0, ln in ((3.6, 2.2), (5.4, 1.5)):
            root = (r0 * u[0], r0 * u[1])
            for s in (+50, -50):
                w = (math.cos(math.radians(d + s)), -math.sin(math.radians(d + s)))
                a_parts.append(capsule(root, (root[0] + ln * w[0], root[1] + ln * w[1]), 0.35))
    A = pcbnew.SHAPE_POLY_SET()
    for p in a_parts:
        A.BooleanAdd(pcbnew.SHAPE_POLY_SET(poly_from([(x + CX, y + CY) for x, y in p])))
    A.Simplify()
    grown = pcbnew.SHAPE_POLY_SET(A)
    grown.Inflate(mm(0.5), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
    B = poly_from(ngon(CX, CY, 8.6, 96))
    B.BooleanSubtract(grown)
    # round every sharp tip (0.2 mm) so no copper sliver is left near the hub
    B.Inflate(-mm(0.2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
    B.Inflate(mm(0.2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
    B.Simplify()
    B.Fracture()       # the star is a hole in B: fold it into a single outline

    def local(s):
        out = []
        for i in range(s.OutlineCount()):
            ol = s.Outline(i)
            out.append([((ol.CPoint(j).x - mm(CX)), (ol.CPoint(j).y - mm(CY))) for j in range(ol.PointCount())])
        return out
    return local(A), local(B)


TOUCH_B_VIA = (8.05, 165.0)    # (r, deg): where the TOUCH ring drops to the back


def build_touch_footprint(board):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID(design.LIB, "TouchPad_Snowflake"))
    fp.SetLibDescription("Interdigitated snowflake touch electrode, 17.2 mm, bare copper. "
                         "Pad 1: star (supply side). Pad 2: surrounding ring (sense side).")
    fp.SetKeywords("touch electrode snowflake")
    fp.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    A, B = touch_polys()
    bx, by = (TOUCH_B_VIA[0] * math.cos(math.radians(TOUCH_B_VIA[1])),
              -TOUCH_B_VIA[0] * math.sin(math.radians(TOUCH_B_VIA[1])))
    for num, polys, anchor in (("1", A, (0.0, 0.0)), ("2", B, (bx, by))):
        for poly in polys:
            pad = pcbnew.PAD(fp)
            pad.SetNumber(num)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.F_Cu)
            ls.AddLayer(pcbnew.F_Mask)
            pad.SetLayerSet(ls)
            pad.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CUSTOM)
            pad.SetAnchorPadShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.F_Cu, v(0.4, 0.4))
            pad.SetPosition(v(*anchor))
            pad.SetLocalSolderMaskMargin(0)
            vec = pcbnew.VECTOR_VECTOR2I()
            for x, y in poly:
                vec.append(pcbnew.VECTOR2I(int(x - mm(anchor[0])), int(y - mm(anchor[1]))))
            pad.AddPrimitivePoly(pcbnew.F_Cu, vec, 0, True)
            pad.SetCustomShapeInZoneOpt(pcbnew.CUSTOM_SHAPE_ZONE_MODE_OUTLINE)
            fp.Add(pad)
    for f in (fp.Reference(), fp.Value()):
        f.SetLayer(pcbnew.F_Fab)
        f.SetVisible(False)
    cy = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
    cy.SetLayer(pcbnew.F_CrtYd)
    cy.SetCenter(v(0, 0))
    cy.SetEnd(v(8.85, 0))
    cy.SetWidth(mm(0.05))
    fp.Add(cy)
    fab = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
    fab.SetLayer(pcbnew.F_Fab)
    fab.SetCenter(v(0, 0))
    fab.SetEnd(v(8.6, 0))
    fab.SetWidth(mm(0.1))
    fp.Add(fab)
    os.makedirs(PRETTY, exist_ok=True)
    io = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
    io.FootprintSave(PRETTY, fp)


# ------------------------------------------------------------------ board assembly
board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
NETS = {}


def net(name):
    if name not in NETS:
        # power nets are global; the rest are local labels on the root sheet, hence "/"
        n = pcbnew.NETINFO_ITEM(board, name if name in ("VBAT", "GND") else "/" + name)
        board.Add(n)
        NETS[name] = n
    return NETS[name]


FPS = {}


def load_fp(libref):
    lib, name = libref.split(":")
    path = PRETTY if lib == design.LIB else os.path.join(FPDIR, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def place(ref, pin1, direction, back=False):
    """Place ref with pad 1 at pin1 and the pad row pointing along direction."""
    value, fpref, pads, desc = design.PARTS[ref] if ref in design.PARTS else ("", design.FP_HOLE, {}, "")
    fp = load_fp(fpref)
    fp.SetReference(ref)
    fp.SetValue(value)
    if ref in design.PARTS:      # link to the schematic symbol (same uuid5 as build_sch.py)
        fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(SCH_NS, "sym/" + ref))))
        fp.SetSheetname("Root")
        fp.SetSheetfile(design.PROJECT + ".kicad_sch")
    else:
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
    if desc:
        fp.SetField("Description", desc) if hasattr(fp, "SetField") else None
    board.Add(fp)
    if back:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    theta = math.degrees(math.atan2(-direction[1], direction[0]))
    if back:
        theta = 180 - theta
    fp.SetOrientationDegrees(theta)
    fp.SetPosition(v(*pin1))
    for p in fp.Pads():
        if p.GetNumber() in pads:
            p.SetNet(net(pads[p.GetNumber()]))
    FPS[ref] = fp
    return fp


def pad_xy(ref, num):
    for p in FPS[ref].Pads():
        if p.GetNumber() == num:
            q = p.GetPosition()
            return (pcbnew.ToMM(q.x), pcbnew.ToMM(q.y))
    raise KeyError(ref + "." + num)


def track(a, b, netname, layer=pcbnew.F_Cu, w=W_SIG):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(v(*a))
    t.SetEnd(v(*b))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net(netname))
    board.Add(t)


def arc(r, a0, a1, netname, layer, w=W_SIG):
    """Track arc of radius r from angle a0 to a1 (degrees)."""
    if abs(a1 - a0) < 1e-6:
        return
    t = pcbnew.PCB_ARC(board)
    t.SetStart(v(*polar(r, a0)))
    t.SetMid(v(*polar(r, (a0 + a1) / 2)))
    t.SetEnd(v(*polar(r, a1)))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net(netname))
    board.Add(t)


def via(p, netname):
    t = pcbnew.PCB_VIA(board)
    t.SetPosition(v(*p))
    t.SetDrill(mm(0.3))
    t.SetWidth(pcbnew.F_Cu, mm(0.6))
    t.SetNet(net(netname))
    board.Add(t)


def stub_to_arc(ref, num, r, netname, layer):
    """Radial stub from a pad to radius r; returns the pad's polar angle."""
    p = pad_xy(ref, num)
    a = ang_of(p)
    track(p, polar(r, a), netname, layer)
    return a


def gap_part(ref, angle, span, direction=+1):
    """Driver part centred at angle on R_PART, pads along the CCW tangent (direction=-1 reverses)."""
    c = polar(R_PART, angle)
    t = tang(angle)
    pin1 = add(c, t, -direction * span / 2)
    return place(ref, pin1, (direction * t[0], direction * t[1]))


def main():
    build_touch_footprint(board)

    # outline
    ol = outline()
    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    edge.SetPolyShape(ol)
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(0.1))
    edge.SetFilled(False)
    board.Add(edge)

    # centre: electrode on the front, coin cell on the back
    place("TP1", (CX, CY), (1, 0))
    # pads symmetric at +-10.4 mm so the two solder joints on the front frame the electrode;
    # the round holder body then sits 2 mm left of centre on the back
    bat = place("BT1", (CX, CY), (1, 0), back=True)
    p1, p2 = pad_xy("BT1", "1"), pad_xy("BT1", "2")
    if p1[0] < p2[0]:
        bat.Rotate(v(*p1), pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))
        p1 = pad_xy("BT1", "1")
    bat.Move(v(CX + 10.4 - p1[0], CY - p1[1]))
    bat.Models()[0].m_Filename = "${KIPRJMOD}/3dmodels/BS-07_CR2032.wrl"

    # arms
    for k, a in enumerate(ARMS):
        u, t = unit(a), tang(a)
        r_in = math.sqrt(R_RING ** 2 - T_OFF ** 2)
        place("R%d" % (6 + k), add(add((CX, CY), u, r_in), t, T_OFF), u)
        led = place("D%d" % (1 + k), add(add((CX, CY), u, R_LED), t, -T_OFF), t)
        led.Models()[0].m_Filename = "${KICAD10_3DMODEL_DIR}/LED_THT.3dshapes/LED_D5.0mm_Clear.step"
        place(design.HOLES[k], polar(R_HOLE, a), (1, 0))
        track(pad_xy("R%d" % (6 + k), "2"), pad_xy("D%d" % (1 + k), "2"), "A%d" % (k + 1))

    # driver parts in the gaps (gap centres at 0, 60, ... 300 degrees)
    P2, P25, P508 = 2.54, 2.5, 5.08
    gap_part("R1", 170, P2)              # TOUCH -> BASE1
    gap_part("R2", 190, P2)              # BASE1 -> GND
    gap_part("C1", 230, P25)             # BASE1 -> GND
    gap_part("Q1", 250, P508, -1)        # C, B, E counter-clockwise
    gap_part("Q2", 290, P508)            # E, B, C
    gap_part("R3", 310, P2)              # BASE2 -> GND
    gap_part("R4", 0, P2)                # DC -> Q3B
    gap_part("R5", 50, P2)               # Q3B -> VBAT
    gap_part("Q3", 70, P508)             # E, B, C

    F, B = pcbnew.F_Cu, pcbnew.B_Cu

    # LED_A ring (front): arcs between the six resistor inner pads, split at Q3's collector
    ring_pts = sorted(ang_of(pad_xy("R%d" % (6 + k), "1")) % 360 for k in range(6))
    q3c = stub_to_arc("Q3", "3", R_RING, "LED_A", F) % 360
    cuts = sorted(ring_pts + [q3c])
    for i in range(len(cuts)):
        a0, a1 = cuts[i], cuts[(i + 1) % len(cuts)]
        if a1 <= a0:
            a1 += 360
        arc(R_RING, a0, a1, "LED_A", F, W_RING)

    # TOUCH: electrode ring -> via -> back -> R1
    vb = polar(*TOUCH_B_VIA)
    via(vb, "TOUCH")
    track(vb, pad_xy("R1", "1"), "TOUCH", B)

    # VBAT: electrode hub via -> back -> coin cell + ; then out to R5 and Q3 emitter
    via((CX, CY), "VBAT")
    bp = pad_xy("BT1", "1")
    track((CX, CY), bp, "VBAT", B, W_PWR)
    knee = polar(16.0, 58.0)
    track(bp, knee, "VBAT", B, W_PWR)
    track(knee, pad_xy("R5", "2"), "VBAT", B, W_PWR)
    track(knee, pad_xy("Q3", "1"), "VBAT", B, W_PWR)

    # BASE1: R1.2 - R2.1 (front chord); R2.1 -> back arc under the 210 deg arm -> C1.1;
    # C1.1 -> front arc -> Q1 base
    track(pad_xy("R1", "2"), pad_xy("R2", "1"), "BASE1", F)
    a0 = stub_to_arc("R2", "1", TRK_MID, "BASE1", B)
    a1 = stub_to_arc("C1", "1", TRK_MID, "BASE1", B)
    arc(TRK_MID, a0 % 360, a1 % 360, "BASE1", B)
    a0 = stub_to_arc("C1", "1", R_FRONT_ARC, "BASE1", F)
    a1 = stub_to_arc("Q1", "2", R_FRONT_ARC, "BASE1", F)
    arc(R_FRONT_ARC, a0 % 360, a1 % 360, "BASE1", F)

    # BASE2: Q1 emitter -> back outer arc under the 270 deg arm -> Q2 base; Q2 base -> front arc -> R3
    a0 = stub_to_arc("Q1", "1", TRK_OUT, "BASE2", B)
    a1 = stub_to_arc("Q2", "2", TRK_OUT, "BASE2", B)
    arc(TRK_OUT, a0 % 360, a1 % 360, "BASE2", B)
    a0 = stub_to_arc("Q2", "2", R_FRONT_ARC, "BASE2", F)
    a1 = stub_to_arc("R3", "1", R_FRONT_ARC, "BASE2", F)
    arc(R_FRONT_ARC, a0 % 360, a1 % 360, "BASE2", F)

    # DC (Darlington collectors): Q1.C -> Q2.C -> R4.1 on the inner back arc
    a0 = stub_to_arc("Q1", "3", TRK_IN, "DC", B) % 360
    a1 = stub_to_arc("Q2", "3", TRK_IN, "DC", B) % 360
    a2 = stub_to_arc("R4", "1", TRK_IN, "DC", B) % 360
    arc(TRK_IN, a0, a1, "DC", B)
    arc(TRK_IN, a1, a2 + 360 if a2 < a1 else a2, "DC", B)

    # Q3B: R4.2 -> back arc under the 30 deg arm -> R5.1; R5.1 -> front arc -> Q3 base
    a0 = stub_to_arc("R4", "2", TRK_MID, "Q3B", B)
    a1 = stub_to_arc("R5", "1", TRK_MID, "Q3B", B)
    arc(TRK_MID, a0, a1, "Q3B", B)
    a0 = stub_to_arc("R5", "1", R_FRONT_ARC, "Q3B", F)
    a1 = stub_to_arc("Q3", "2", R_FRONT_ARC, "Q3B", F)
    arc(R_FRONT_ARC, a0, a1, "Q3B", F)

    art()
    silk()
    gnd_pour(ol)
    finish()


# ------------------------------------------------------------------ art + silk
def gold_line(a, b, w):
    """Bare (ENIG) copper line: copper plus a matching mask opening, no net."""
    for layer, ww in ((pcbnew.F_Cu, w), (pcbnew.F_Mask, w)):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(*a))
        s.SetEnd(v(*b))
        s.SetWidth(mm(ww))
        s.SetLayer(layer)
        board.Add(s)


def art():
    for a in ARMS:
        for root, tip, hw in branch_pairs(a)[:2]:      # the long pair only
            d = (tip[0] - root[0], tip[1] - root[1])
            n = math.hypot(*d)
            d = (d[0] / n, d[1] / n)
            start = add(root, d, ARM_HW / math.sin(math.radians(58)) + 1.2)
            end = add(tip, d, -0.2)
            if math.hypot(end[0] - start[0], end[1] - start[1]) > 0.8:
                gold_line(start, end, 0.45)


def text(s, pos, size, layer, angle=0.0, thick=None, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(v(*pos))
    t.SetLayer(layer)
    t.SetTextSize(v(size, size))
    t.SetTextThickness(mm(thick or round(size * 0.15, 3)))
    t.SetTextAngleDegrees(angle)
    if mirror:
        t.SetMirrored(True)
    board.Add(t)


def silk():
    FS, BS = pcbnew.F_SilkS, pcbnew.B_SilkS
    # values next to every part; references go to the fab layer for the assembly drawing
    for ref, fp in FPS.items():
        fp.Reference().SetLayer(pcbnew.F_Fab if not fp.IsFlipped() else pcbnew.B_Fab)
        fp.Reference().SetTextSize(v(0.8, 0.8))
        fp.Reference().SetTextThickness(mm(0.12))
        fp.Value().SetVisible(False)
    labels = {"R1": 170, "R2": 190, "C1": 230, "Q1": 250, "Q2": 290, "R3": 310, "R4": 0, "R5": 50, "Q3": 70}
    for ref, a in labels.items():
        val = design.PARTS[ref][0]
        rot = a - 90 if 0 <= (a % 360) <= 180 else a + 90
        if ref.startswith("Q"):
            # label on the side away from the body's bulge
            bc = FPS[ref].GetBoundingBox(False, False).GetCenter()
            outward = math.hypot(pcbnew.ToMM(bc.x) - CX, pcbnew.ToMM(bc.y) - CY) > R_PART
            text(val, polar(20.9 if outward else 26.9, a), 0.8, FS, rot % 360, 0.12)
        else:
            text(val, polar(26.55, a), 0.8, FS, rot % 360, 0.13)
    for k, a in enumerate(ARMS):
        rot = a if -90 < a <= 90 else a + 180
        text("47", add(polar(22.8, a), tang(a), -1.6), 0.8, FS, rot % 360, 0.13)
    # fine silkscreen dendrites joining the gold star to the LED ring along each arm
    for a in ARMS:
        def seg(p, q):
            s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(v(*p))
            s.SetEnd(v(*q))
            s.SetWidth(mm(0.15))
            s.SetLayer(FS)
            board.Add(s)
        seg(polar(9.8, a), polar(17.6, a))
        for r0, ln in ((12.2, 2.0), (14.8, 1.4)):
            for side in (+48, -48):
                seg(polar(r0, a), add(polar(r0, a), unit(a + side), ln))
    # back
    text("TOUCH SNOWFLAKE", (CX, CY + 14.6), 1.5, BS, 0, 0.25, mirror=True)
    text("harsimranjeet.com", (CX, CY - 15.0), 1.2, BS, 0, 0.18, mirror=True)
    text("Rev %s  %s  |  CR2032, + side up" % (design.REV, design.YEAR), (CX, CY + 16.9), 0.9, BS, 0, 0.14, mirror=True)
    # JLCPCB prints its order number here when "Specify a location" is chosen, keeping it off the art
    text("JLCJLCJLCJLC", (CX, CY - 17.2), 0.8, BS, 0, 0.13, mirror=True)


def gnd_pour(ol):
    z = pcbnew.ZONE(board)
    z.SetLayer(pcbnew.B_Cu)
    z.SetNet(net("GND"))
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.45))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    ol0 = ol.Outline(0)
    for j in range(ol0.PointCount()):
        p = ol0.CPoint(j)
        o.Append(p.x, p.y)
    board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def finish():
    ds = board.GetDesignSettings()
    ds.SetAuxOrigin(v(CX - 50, CY + 50))
    tb = board.GetTitleBlock()
    tb.SetTitle("Touch Snowflake")
    tb.SetRevision(design.REV)
    tb.SetDate(design.YEAR + "-12-13")
    tb.SetCompany("Harsimranjeet Singh")
    board.Save(PCB)
    set_stackup(PCB)


STACKUP = """	(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "Black"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "White") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (color "FR4 natural") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "White") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "Black"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
"""


def set_stackup(path):
    """White mask, black silk, ENIG: the colours the 3D renders and the fab notes use."""
    s = open(path).read()
    i = s.index("\t(setup")
    j = s.index("\n", i)
    if "(stackup" in s[i:i + 4000]:
        k0 = s.index("(stackup", i)
        depth, k = 0, k0
        while True:
            if s[k] == "(":
                depth += 1
            elif s[k] == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        s = s[:k0] + s[k + 1:]
    s = s[:i] + STACKUP + s[j + 1:]
    open(path, "w").write(s)


if __name__ == "__main__":
    main()
    print("wrote", PCB)
