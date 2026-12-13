# How the Touch Snowflake works

There's no microcontroller and no code: three transistors amplify the tiny current that flows
through your fingertip until it is big enough to light six LEDs.
The schematic is in [touch-snowflake_schematic.pdf](touch-snowflake_schematic.pdf).

## 1. Your finger is a resistor

The gold snowflake in the centre is two separate copper shapes: a six-spoke star (connected to +3 V)
and the ring around it (connected to the amplifier). They are 0.5 mm apart, so a fingertip always
covers both. Skin between them measures roughly **0.5 to 10 MΩ**, depending on how dry it is.

With 3 V across a few megohms, only about **a microamp** flows. That's far too little to light an LED.

## 2. A Darlington pair multiplies it

Q1 and Q2 (2N3904) are connected as a **Darlington pair**: Q1's emitter current is Q2's base current.
Each transistor multiplies current by its gain hFE (about 100 to 300), so together they multiply
by hFE1 × hFE2, roughly **10,000 or more**. A microamp in becomes milliamps out.

- **R1 (10 kΩ)** sits between the pad and Q1. It limits the current if someone touches the pad with
  something charged, and protects Q1's base from static.
- **R2 (10 MΩ)** pulls the base to 0 V when nobody is touching. Without it, the base would float
  and the LEDs would flicker from stray electric fields.
- **R3 (1 MΩ)** drains Q1's leakage current. At room temperature it's tiny, but Q2 multiplies it,
  and in a warm room the LEDs could glow faintly without it.

## 3. Why there's a third transistor

A Darlington can't switch all the way on: the voltage across it never falls below about 0.7 V
(Q2's base-emitter drop plus Q1's saturation voltage). From a 3 V coin cell that leaves about
2.3 V, and a white LED needs about 2.8 V. It would barely glow.

So the Darlington doesn't drive the LEDs. It pulls down the base of **Q3**, a 2N3906 PNP transistor,
through **R4 (1 kΩ)**. Q3 connects the LEDs to the +3 V rail and saturates properly, dropping only about
0.1 V. **R5 (47 kΩ)** keeps Q3 off when the Darlington is off.

## 4. Six LEDs, six resistors

Each LED has its own **47 Ω** resistor. LEDs in parallel without them would "hog": the one with
the lowest forward voltage takes most of the current. With a fresh cell each LED gets about 2 to 3 mA.

## 5. The afterglow

**C1 (100 nF)** charges through your finger while you touch, then discharges slowly into Q1's base
when you let go. The LEDs fade out over about a second instead of snapping off.

## 6. Why it needs no power switch

With no finger on the pad, every transistor is off. The only current is leakage: picoamps.
A CR2032 loses more than that to self-discharge, so the cell lasts as long as it would sitting in a drawer.

## Simulated numbers

The circuit was checked in SPICE ([sim/touch.cir](../sim/touch.cir), run with `ngspice -b sim/touch.cir`).
These are simulated values, not bench measurements.

| Cell voltage | Skin resistance | Total current while touched |
|---|---|---|
| 3.2 V (fresh) | 2 MΩ | 16.6 mA |
| 3.0 V | 2 MΩ | 11.0 mA |
| 3.0 V | 10 MΩ (dry skin) | 8.5 mA |
| 2.7 V (nearly flat) | 2 MΩ | 4.2 mA |
| any | 30 MΩ | doesn't turn on |

- Idle current: about **20 pA**
- Fade-out after release: about **1.2 s**

### Worst case

Typical parts prove little, so [sim/corners.py](../sim/corners.py) (`python3 sim/corners.py`) also runs the bad cases:
transistors with 40 % of their typical gain, 15 to 35 °C, a fresh cell (3.0 V, 15 Ω) and a tired one (2.8 V, 40 Ω),
and a dry finger (10 MΩ).

| LEDs | Cell | Worst dry-finger current | Needed |
|---|---|---|---|
| 3.1 V at 20 mA (the parts-list spec) | fresh | 6.2 mA | 3 mA, clearly lit |
| 3.1 V at 20 mA | tired | 2.3 mA | 1 mA, visibly lit |
| 3.3 V at 20 mA (out of spec) | tired | 1.0 mA | dim |

Untouched at 70 °C the circuit draws 0.03 nA on a clean board and 47 nA with 100 MΩ of surface leakage across the
electrode (humid air or flux residue), against a 1 µA limit. Leakage much worse than that, like a thick film of flux,
starts to turn it on, which is why the assembly guide ends with cleaning.

Transistor gain hardly matters: the Darlington has gain to spare. What sets the brightness is how much of the
cell's voltage is left over after a white LED's forward voltage, which is why the parts list limits the LEDs' voltage.

## Experiments

**For anyone**
- Touch with one finger, then with a damp finger, then hold hands with a friend and have each of you touch one half of the pad.
  The current flows through both of you.
- Try a metal spoon, a pencil line drawn on paper, a banana. What conducts well enough to light it?

**For engineering students**
- Measure the skin resistance with a multimeter on its 20 MΩ range and compare with the table above.
- Remove C1 and watch the fade disappear. Then replace it with 1 µF: how long is the fade now? Predict it first from the RC time constant.
- Measure the voltage across Q2 (collector to emitter) and across Q3 (emitter to collector) while touching.
  That shows why Q3 is there.
- Replace one LED with a red one. Red LEDs need only about 1.9 V: what happens to the current in that arm, and why?
- Run the SPICE model, then change hFE (`BF`) in the transistor models and see how sensitive the circuit is.
