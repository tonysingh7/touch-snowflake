# Touch Snowflake

A through-hole PCB ornament that lights up when you touch it. Six white LEDs, three transistors,
a coin cell and no microcontroller: a fingertip bridges the gold snowflake in the centre, and a
Darlington pair plus a PNP switch turn about a microamp through your skin into enough current for
six LEDs. Let go and it fades out over a second.

It's designed as a first soldering kit (every part is through-hole, every value is printed on the
board) that still has real circuit theory in it for engineering students.

![Touch Snowflake with its LEDs lit](docs/img/blender_hero.png)

Touch demo (an animation timed from the circuit simulation): [touch-demo.mp4](docs/img/touch-demo.mp4)

| | |
|---|---|
| Size | 86 × 99 mm, 1.6 mm, 2 layers |
| Finish | White solder mask, black silkscreen, ENIG (gold) |
| Parts | 23 through-hole parts: 6 LEDs, 11 resistors, 3 transistors, 1 capacitor, 1 coin-cell holder, 1 CR2032 |
| Power | CR2032; draws only leakage (pA) when idle, so there's no switch |
| Status | Rev A designed and checked (ERC 0, DRC 0, schematic parity 0); not yet built |

## Build one

1. **Order the PCB:** upload [`fabrication/touch-snowflake_rev-a_gerbers.zip`](fabrication/touch-snowflake_rev-a_gerbers.zip)
   to JLCPCB or any other board house. [docs/ORDER.md](docs/ORDER.md) lists the exact options to pick.
2. **Get the parts:** [`fabrication/touch-snowflake_rev-a_bom.csv`](fabrication/touch-snowflake_rev-a_bom.csv). All of them are common parts.
   Or have JLC assemble the boards: the BOM and CPL with LCSC part numbers are in `fabrication/`, see [docs/ORDER.md](docs/ORDER.md#or-have-jlcpcb-assemble-it-pcba).
3. **Solder it:** [docs/ASSEMBLY.md](docs/ASSEMBLY.md), about 30 minutes.

How the circuit works, the simulated numbers and some experiments to try are in [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Repository

```
hardware/                 KiCad 10 project (schematic, board, project symbol + footprint library)
hardware/tools/           Python scripts that generate the whole design
  design.py               the single parts + nets table both generators read
  build_sch.py            writes the schematic
  build_pcb.py            writes the board: outline, placement, routing, art, pour
  fab.py                  ERC/DRC gate, Gerbers, BOM, PDFs
  models3d.py             3D model of the coin-cell holder (renders only)
  render_hd.sh            4K KiCad renders into docs/img
  render_blender.py       photoreal Blender stills and the touch animation
  jlc.py                  JLCPCB assembly BOM and CPL
  render_all.sh           runs render_blender.py for every shot and encodes the video
fabrication/              the order package: Gerber zip, BOM, and JLC assembly BOM + CPL
docs/                     ordering, assembly, theory, schematic and assembly PDFs, check reports, renders
sim/touch.cir             ngspice model of the circuit
sim/corners.py            worst-case check: part spread, temperature, cell age, leakage
```

The design is generated from code: edit `hardware/tools/design.py` or the generators, then run

```sh
cd hardware
python3 tools/build_sch.py && python3 tools/build_pcb.py && python3 tools/fab.py
```

`fab.py` stops if ERC, DRC or the schematic-to-board parity check reports anything.

## Licence

MIT: see [LICENSE](LICENSE). Build them, sell kits, change them.

More projects at [harsimranjeet.com](https://harsimranjeet.com).
