#!/usr/bin/env python3
"""Simple VRML model of the MYOUNG BS-07 CR2032 holder with a cell fitted.

KiCad's library has the BS-07 footprint but no 3D model; this one is only for
renders. Frame: footprint origin at pad 1 (+), body centre at x = 12.4 mm.
VRML units are 0.1 inch.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "3dmodels", "BS-07_CR2032.wrl")
U = 1 / 2.54

BLACK = "0.06 0.06 0.07", "0.25 0.25 0.25", "0.25"
STEEL = "0.55 0.56 0.58", "0.6 0.6 0.6", "0.4"
CELL = "0.70 0.71 0.74", "0.8 0.8 0.8", "0.55"
CELL_MARK = "0.62 0.63 0.66", "0.7 0.7 0.7", "0.5"


def mat(m):
    d, s, sh = m
    return "appearance Appearance { material Material { diffuseColor %s specularColor %s shininess %s } }" % (d, s, sh)


def mesh(points, faces, m):
    pts = ", ".join("%.4f %.4f %.4f" % (x * U, y * U, z * U) for x, y, z in points)
    idx = ", ".join(" ".join(str(i) for i in f) + " -1" for f in faces)
    return ("Shape { %s geometry IndexedFaceSet { solid FALSE creaseAngle 0.6 "
            "coord Coordinate { point [ %s ] } coordIndex [ %s ] } }" % (mat(m), pts, idx))


def cyl(x, y, z0, h, r, m, n=64):
    """Closed cylinder as a triangle mesh (KiCad's VRML reader ignores Cylinder nodes)."""
    pts = []
    for z in (z0, z0 + h):
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((x + r * math.cos(a), y + r * math.sin(a), z))
    pts += [(x, y, z0), (x, y, z0 + h)]
    c0, c1 = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j], [i, n + j, n + i], [c0, j, i], [c1, n + i, n + j]]
    return mesh(pts, faces, m)


def box(x0, x1, y0, y1, z0, z1, m):
    pts = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return mesh(pts, faces, m)


def main():
    cx = 12.4
    parts = [
        cyl(cx, 0, 0, 1.2, 11.6, BLACK),                 # moulded base
        cyl(cx, 0, 1.2, 0.6, 11.6, BLACK, 64),           # rim
        cyl(cx, 0, 1.2, 3.2, 10.0, CELL),                # CR2032
        cyl(cx, 0, 4.4, 0.05, 6.0, CELL_MARK),           # embossed face ring on the cell
    ]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("#VRML V2.0 utf8\n")
        for p in parts:
            f.write(p + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
