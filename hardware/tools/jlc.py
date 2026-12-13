#!/usr/bin/env python3
"""JLCPCB assembly (PCBA) files: a BOM with LCSC part numbers and a placement (CPL) file.

  fabrication/touch-snowflake_rev-a_jlc_bom.csv   upload as the BOM
  fabrication/touch-snowflake_rev-a_jlc_cpl.csv   upload as the CPL

Only the front is assembled: the coin-cell holder (BT1) is on the back, and having JLC fit it would
make the order double-sided, which adds a second setup fee. It's two joints, solder it yourself.
`--with-holder` writes *_jlc-all_* files that include it.

Coordinates match the Gerbers: relative to the board's drill/aux origin, Y pointing up, in mm.
Each part's position is the centre of its pads, which is where JLC centres its own footprints.
"""
import csv
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
ROOT = os.path.dirname(HW)
FAB = os.path.join(ROOT, "fabrication")
STEM = "%s_rev-%s" % (design.PROJECT, design.REV.lower())


def ref_key(r):
    head = r.rstrip("0123456789")
    return (head, int(r[len(head):]))


def main(with_holder=False):
    board = pcbnew.LoadBoard(os.path.join(HW, design.PROJECT + ".kicad_pcb"))
    origin = board.GetDesignSettings().GetAuxOrigin()
    skip = {"TP1"} | set(design.HOLES) | (set() if with_holder else {"BT1"})
    cpl, groups = [], {}
    for fp in sorted(board.GetFootprints(), key=lambda f: ref_key(f.GetReference())):
        ref = fp.GetReference()
        if ref in skip:
            continue
        value, fpname, _, desc = design.PARTS[ref]
        lcsc = design.LCSC[value]
        xs = [p.GetPosition().x for p in fp.Pads()]
        ys = [p.GetPosition().y for p in fp.Pads()]
        x = pcbnew.ToMM((min(xs) + max(xs)) / 2 - origin.x)
        y = pcbnew.ToMM(origin.y - (min(ys) + max(ys)) / 2)
        rot = round(fp.GetOrientationDegrees(), 2) % 360 + 0.0   # +0.0 turns -0.0 into 0
        cpl.append([ref, "%.3fmm" % x, "%.3fmm" % y, "Bottom" if fp.IsFlipped() else "Top", "%g" % rot])
        groups.setdefault((value, fpname.split(":")[1], lcsc), []).append(ref)
    tag = "jlc-all" if with_holder else "jlc"
    bom = os.path.join(FAB, "%s_%s_bom.csv" % (STEM, tag))
    with open(bom, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (value, fpname, lcsc), refs in sorted(groups.items(), key=lambda kv: ref_key(kv[1][0])):
            w.writerow([value, ",".join(refs), fpname, lcsc])
    pos = os.path.join(FAB, "%s_%s_cpl.csv" % (STEM, tag))
    with open(pos, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl)
    print("wrote", os.path.relpath(bom, ROOT), "and", os.path.relpath(pos, ROOT),
          "(%d parts, %d part types)" % (len(cpl), len(groups)))


if __name__ == "__main__":
    main(with_holder="--with-holder" in sys.argv)
