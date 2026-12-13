# Ordering a Touch Snowflake

You need two things: the bare PCB from a board house, and a handful of through-hole parts.
Everything in this guide is in the repository, so no CAD software is needed.

## 1. The PCB (JLCPCB, about five minutes)

1. Download **[`fabrication/touch-snowflake_rev-a_gerbers.zip`](../fabrication/touch-snowflake_rev-a_gerbers.zip)**. Don't unzip it.
2. Go to [jlcpcb.com](https://jlcpcb.com), choose **Instant Quote**, and upload the zip.
3. JLCPCB reads the layer count and the size (about 86 × 99 mm) from the files. Set only these:

| Option | Setting | Why |
|---|---|---|
| Base material | FR-4 | |
| Layers | 2 | detected from the files |
| PCB qty | 5 (the minimum) | one for you, four to give away |
| PCB thickness | 1.6 mm | stiff enough to hang |
| PCB color | **White** | the snowflake look; black silkscreen comes with it |
| Surface finish | **ENIG** | the gold touch pad, tips and branch lines. HASL also works but looks silver and is less smooth to touch |
| Mark on PCB | **Specify a location** | the back has a `JLCJLCJLCJLC` marker, so the order number lands there and not on the art |
| Everything else | leave the defaults | |

4. Check the preview: a white snowflake, gold centre, six gold hanging holes. Add it to the cart and pay.

Any other board house works with the same zip and the same settings (2 layers, 1.6 mm, white mask, ENIG).

## 2. The parts

The full list is in **[`fabrication/touch-snowflake_rev-a_bom.csv`](../fabrication/touch-snowflake_rev-a_bom.csv)**. Every part is a
common through-hole part, so any electronics supplier will have them (LCSC, Digi-Key, Mouser, or a local shop).

| Qty | Part | Where it goes |
|---|---|---|
| 6 | White LED, 5 mm, diffused, **typical Vf 3.1 V or less at 20 mA** (check the datasheet; 3.3 V+ parts work but are dim on a used cell) | D1–D6, one per arm |
| 6 | 47 Ω resistor, 1/4 W | R6–R11, one per arm |
| 1 | 10 kΩ resistor | R1 |
| 1 | 10 MΩ resistor | R2 |
| 1 | 1 MΩ resistor | R3 |
| 1 | 1 kΩ resistor | R4 |
| 1 | 47 kΩ resistor | R5 |
| 1 | 100 nF ceramic capacitor, 2.5 mm pitch | C1 |
| 2 | 2N3904 NPN transistor (TO-92) | Q1, Q2 |
| 1 | 2N3906 PNP transistor (TO-92) | Q3 |
| 1 | CR2032 holder, through-hole, 20.8 mm pin spacing (MYOUNG BS-07 or equivalent) | BT1, on the back |
| 1 | CR2032 coin cell | |

Ordering parts for several boards? Multiply by the number of boards. Resistors are usually cheaper by the strip of 50 or 100.

## 3. Build it

Follow **[ASSEMBLY.md](ASSEMBLY.md)**. It takes about 30 minutes for a first-time solderer.
