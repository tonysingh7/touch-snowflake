"""Single source of truth for the Touch Snowflake: parts, values, footprints and nets.

build_sch.py and build_pcb.py both read this file, so the schematic and the board
cannot drift apart.
"""

PROJECT = "touch-snowflake"
LIB = "touch-snowflake"          # project symbol + footprint library nickname
REV = "A"
YEAR = "2026"

# Footprints
FP_R_AXIAL = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FP_R_VERT = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm"
FP_TO92 = "Package_TO_SOT_THT:TO-92_Inline_Wide"
FP_LED = "LED_THT:LED_D5.0mm"
FP_BAT = "Battery:BatteryHolder_MYOUNG_BS-07-A1BJ001_CR2032"
FP_TOUCH = LIB + ":TouchPad_Snowflake"
FP_HOLE = "MountingHole:MountingHole_3.2mm_M3_Pad"

# ref: (value, footprint, {pad: net}, description for the BOM)
# Transistor pads follow the TO-92 E-B-C order of the 2N3904 / 2N3906 symbols.
PARTS = {
    "BT1": ("CR2032", FP_BAT, {"1": "VBAT", "2": "GND"}, "CR2032 coin-cell holder, through-hole (MYOUNG BS-07 or equivalent)"),
    "TP1": ("Touch", FP_TOUCH, {"1": "VBAT", "2": "TOUCH"}, "Touch electrode, bare ENIG copper on the PCB (no part)"),
    "R1": ("10k", FP_R_VERT, {"1": "TOUCH", "2": "BASE1"}, "Resistor 10 kΩ, 1/4 W, 5 %"),
    "R2": ("10M", FP_R_VERT, {"1": "BASE1", "2": "GND"}, "Resistor 10 MΩ, 1/4 W, 5 %"),
    "C1": ("100n", FP_C, {"1": "BASE1", "2": "GND"}, "Ceramic capacitor 100 nF, 2.5 mm pitch"),
    "Q1": ("2N3904", FP_TO92, {"1": "BASE2", "2": "BASE1", "3": "DC"}, "NPN transistor 2N3904, TO-92"),
    "Q2": ("2N3904", FP_TO92, {"1": "GND", "2": "BASE2", "3": "DC"}, "NPN transistor 2N3904, TO-92"),
    "R3": ("1M", FP_R_VERT, {"1": "BASE2", "2": "GND"}, "Resistor 1 MΩ, 1/4 W, 5 %"),
    "R4": ("1k", FP_R_VERT, {"1": "DC", "2": "Q3B"}, "Resistor 1 kΩ, 1/4 W, 5 %"),
    "R5": ("47k", FP_R_VERT, {"1": "Q3B", "2": "VBAT"}, "Resistor 47 kΩ, 1/4 W, 5 %"),
    "Q3": ("2N3906", FP_TO92, {"1": "VBAT", "2": "Q3B", "3": "LED_A"}, "PNP transistor 2N3906, TO-92"),
}
for k in range(6):
    PARTS["R%d" % (6 + k)] = ("47", FP_R_AXIAL, {"1": "LED_A", "2": "A%d" % (k + 1)}, "Resistor 47 Ω, 1/4 W, 5 %")
    PARTS["D%d" % (1 + k)] = ("White", FP_LED, {"1": "GND", "2": "A%d" % (k + 1)}, "LED 5 mm white, diffused, Vf 3.1 V or less (typical, at 20 mA)")

# JLCPCB / LCSC part numbers for factory assembly (PCBA), by value. All in stock when chosen (December 2026);
# all through-hole, so JLC hand-solders them. The resistors are one metal-film series that fits the footprints.
LCSC = {
    "10k": "C119347",     # MF1/4W-10KΩ±1%
    "10M": "C136529",     # MF1/4W-10MΩ±1%
    "1M": "C119389",      # MF1/4W-1MΩ±1%
    "1k": "C119324",      # MF1/4W-1KΩ±1%
    "47k": "C119362",     # MF1/4W-47KΩ±1%
    "47": "C119296",      # MF1/4W-47Ω±1%
    "100n": "C5632430",   # 100 nF 50 V X7R, 2.54 mm leaded MLCC
    "2N3904": "C124482",  # onsemi 2N3904BU, E-B-C
    "2N3906": "C124483",  # onsemi 2N3906BU, E-B-C
    "White": "C52034717", # 5A4WUC, 5 mm white, 2.8 to 3.2 V at 20 mA
    "CR2032": "C2979167", # MYOUNG BS-07-A1BJ001, the footprint's own part
}

HOLES = ["H%d" % (k + 1) for k in range(6)]   # board-only hanging holes at the six tips
