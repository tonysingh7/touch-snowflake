# Assembling the Touch Snowflake

About 30 minutes. Every part goes in from the **front** (the side with the gold snowflake) and is
soldered on the **back**, except the coin-cell holder, which sits on the back.

**You need:** a soldering iron (around 330 °C), solder, side cutters, and the parts from [ORDER.md](ORDER.md).
Kids: solder with an adult, wear safety glasses, and keep the iron in its stand.

The value of every part is printed next to its holes on the front, so you don't need a lookup table.
The [assembly drawing](touch-snowflake_assembly.pdf) shows the same thing on one page.

## Order of assembly (lowest parts first)

The board rests flat on the table while you solder if you start with the shortest parts.

1. **The six 47 Ω resistors (R6–R11)**, yellow-violet-black-gold, lying flat on each arm.
   Resistors have no direction. Bend the legs, push them through, solder both, and trim the legs.
2. **The five standing resistors** in the gaps between the arms. Each one stands on end, with one leg folded down
   beside the body. Check each value against the printing:
   - `10k` brown-black-orange (R1)
   - `10M` brown-black-blue (R2)
   - `1M` brown-black-green (R3)
   - `1k` brown-black-red (R4)
   - `47k` yellow-violet-orange (R5)
3. **The 100 nF capacitor (C1)**, marked `104`. It has no direction.
4. **The three transistors.** These have a direction, and two of them look alike:
   - `2N3904` (Q1, Q2) and `2N3906` (Q3) are printed on the flat face. **Read them before you solder.**
   - Match the flat face of the transistor to the flat side of the outline on the board.
   - Leave about 3 mm of leg above the board; don't push them all the way down.
5. **The six LEDs (D1–D6).** These have a direction:
   - The long leg is the **+** (anode). The short leg, next to the flat edge of the rim, goes in the **square** pad.
   - The outline on the board has a flat side too: match it to the flat edge of the LED.
6. **The coin-cell holder (BT1)** goes on the **back**, with its round body over the outline printed there.
   Solder its two pins from the front; they are the two pads either side of the gold snowflake.
7. **Trim** every leg on the back to about 1 mm.
8. **Clean the flux** off both sides, especially around the gold snowflake, with isopropyl alcohol and an old toothbrush. The
   touch input is so sensitive that sticky flux bridging the electrode can leak enough to dim or flicker the LEDs.

## Test it

1. Slide a CR2032 into the holder, **+ side up** (the printed side facing away from the board).
2. Touch the gold snowflake in the centre with a fingertip. All six LEDs should light. Let go: they fade out over about a second.

There's no power switch because nothing is drawn while nobody is touching it. The cell lasts until it runs down by itself.

## If it doesn't light

| Symptom | Likely cause |
|---|---|
| Nothing lights | Cell in upside down; Q1/Q2 swapped with Q3; a transistor rotated 180° |
| Some LEDs light, others don't | Those LEDs are in backwards (long leg must be in the round pad), or a resistor on that arm is unsoldered |
| LEDs stay on or glow faintly without touching | Flux residue across the gold snowflake (clean it, step 8), a solder bridge across the gold pads, or R2 (10M) missing |
| Only works when pressing hard | Dry skin; try a slightly damp fingertip. Or the 10M and 1M resistors are swapped |
| Very dim | Cell nearly flat (below about 2.7 V), high-voltage LEDs (over 3.1 V at 20 mA), or 47 Ω resistors swapped with the 47k |
