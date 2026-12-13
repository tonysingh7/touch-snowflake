#!/usr/bin/env python3
"""Everything needed to order and build a Touch Snowflake, regenerated from the KiCad files.

  fabrication/touch-snowflake_rev-a_gerbers.zip   upload this to JLCPCB (or any fab) as-is
  fabrication/touch-snowflake_rev-a_bom.csv       parts list for the hand-soldered kit
  fabrication/touch-snowflake_rev-a_jlc_*.csv     BOM and CPL for JLCPCB assembly (see jlc.py)
  docs/touch-snowflake_schematic.pdf
  docs/touch-snowflake_assembly.pdf               where every part goes, with its value
  docs/DRC_report.json, docs/ERC_report.json      both must be clean before an order

Fails loudly if ERC, DRC or schematic parity reports anything.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402
import jlc  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
ROOT = os.path.dirname(HW)
PCB = os.path.join(HW, design.PROJECT + ".kicad_pcb")
SCH = os.path.join(HW, design.PROJECT + ".kicad_sch")
FAB = os.path.join(ROOT, "fabrication")
DOCS = os.path.join(ROOT, "docs")
STEM = "%s_rev-%s" % (design.PROJECT, design.REV.lower())

# Where to buy each line. Search links rather than part numbers: any equivalent part fits.
SOURCES = {
    "CR2032": "MYOUNG BS-07-A1BJ001 or any through-hole CR2032 holder with 20.8 mm pin spacing",
    "2N3904": "onsemi 2N3904BU or equivalent",
    "2N3906": "onsemi 2N3906BU or equivalent",
}


def run(*args):
    r = subprocess.run(list(args), capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(" ".join(args) + "\n" + r.stdout + r.stderr)
    return r.stdout


def checks():
    erc = os.path.join(DOCS, "ERC_report.json")
    drc = os.path.join(DOCS, "DRC_report.json")
    run("kicad-cli", "sch", "erc", "--format", "json", "-o", erc, SCH)
    run("kicad-cli", "pcb", "drc", "--schematic-parity", "--format", "json", "-o", drc, PCB)
    e = json.load(open(erc))
    d = json.load(open(drc))
    n_erc = sum(len(s["violations"]) for s in e["sheets"])
    n_drc = len(d["violations"]) + len(d.get("unconnected_items", [])) + len(d.get("schematic_parity", []))
    for path in (erc, drc):        # keep reports reproducible: drop the run timestamp
        j = json.load(open(path))
        j.pop("date", None)
        json.dump(j, open(path, "w"), indent=2)
    if n_erc or n_drc:
        raise SystemExit("ERC %d / DRC %d problems: see docs/*_report.json" % (n_erc, n_drc))
    print("ERC 0, DRC 0, schematic parity 0")


def gerbers():
    gdir = os.path.join(FAB, "gerbers")
    shutil.rmtree(gdir, ignore_errors=True)
    os.makedirs(gdir)
    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
        "--no-x2", "--use-drill-file-origin", "-o", gdir + "/", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--drill-origin", "plot", "--generate-map", "--map-format", "gerberx2", "-o", gdir + "/", PCB)
    z = os.path.join(FAB, STEM + "_gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(gdir)):
            info = zipfile.ZipInfo(f, date_time=(2026, 12, 13, 0, 0, 0))   # stable zip bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, open(os.path.join(gdir, f), "rb").read())
    shutil.rmtree(gdir)
    print("wrote", os.path.relpath(z, ROOT))


def ref_key(r):
    return (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):]))


def bom():
    groups = {}
    for ref, (value, fp, _, desc) in design.PARTS.items():
        if ref == "TP1":            # copper on the PCB, nothing to buy
            continue
        groups.setdefault((desc, value, fp), []).append(ref)
    rows = sorted(groups.items(), key=lambda kv: ref_key(sorted(kv[1], key=ref_key)[0]))
    path = os.path.join(FAB, STEM + "_bom.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "Value", "Part", "Footprint", "Suggested part"])
        for (desc, value, fp), refs in rows:
            refs = sorted(refs, key=ref_key)
            w.writerow([len(refs), " ".join(refs), value, desc, fp.split(":")[1], SOURCES.get(value, "any")])
    print("wrote", os.path.relpath(path, ROOT))


def pdfs():
    run("kicad-cli", "sch", "export", "pdf", "-o", os.path.join(DOCS, design.PROJECT + "_schematic.pdf"), SCH)
    run("kicad-cli", "pcb", "export", "pdf", "--layers", "Edge.Cuts,F.Silkscreen,F.Fab,F.Cu",
        "--black-and-white", "--include-border-title", "--mode-single",
        "-o", os.path.join(DOCS, design.PROJECT + "_assembly.pdf"), PCB)
    print("wrote docs/*_schematic.pdf, docs/*_assembly.pdf")


if __name__ == "__main__":
    os.makedirs(FAB, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    checks()
    gerbers()
    bom()
    jlc.main()
    jlc.main(with_holder=True)
    pdfs()
