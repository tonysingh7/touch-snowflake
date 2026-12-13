"""Worst-case check for the Touch Snowflake circuit (same netlist as touch.cir).

One ngspice operating point per corner. Pass criteria, for LEDs inside the parts-list spec
(white 5 mm, typical forward voltage 3.1 V or less at 20 mA):
  ON, fresh cell   (3.0 V, 15 ohm), dry finger (10 Mohm): total LED current >= 3 mA (clearly lit)
  ON, tired cell   (2.8 V, 40 ohm), dry finger:            total LED current >= 1 mA (still visibly lit)
  OFF, clean board: < 1 nA; humid/dirty board (100 Mohm across the electrode): < 1 uA, both at 70 C
Corners: transistor gain (typical, 40 % of typical), room temperature (15, 25, 35 C).
3.3 V LEDs (outside the spec) are listed for information.
    python3 corners.py
"""
import itertools
import math
import re
import subprocess
import tempfile

NET = """* corner
.model Q2N3904 NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF={bfn} NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5 BR=.7371 NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p ITF=.4 VTF=4 XTF=2 RB=10)
.model Q2N3906 PNP(IS=1.41f XTI=3 EG=1.11 VAF=18.7 BF={bfp} NE=1.5 ISE=0 IKF=80m XTB=1.5 BR=4.977 NC=2 ISC=0 IKR=0 RC=2.5 CJC=9.728p MJC=.5776 VJC=.75 FC=.5 CJE=8.063p MJE=.3677 VJE=.75 TR=33.42n TF=179.3p ITF=.4 VTF=4 XTF=6 RB=10)
.model DWHT D(IS={isd} N=3.6 RS=8 EG=3.5 XTI=3)
.temp {temp}
VCELL cell 0 {vbat}
RINT cell vbat {rint}
RSK vbat touch {rskin}
R1 touch b1 10k
R2 b1 0 10meg
Q1 dc b1 b2 Q2N3904
R3 b2 0 1meg
Q2 dc b2 0 Q2N3904
R4 q3b dc 1k
R5 vbat q3b 47k
Q3 leda q3b vbat Q2N3906
""" + "".join(f"R{5+k} leda a{k} 47\nD{k} a{k} 0 DWHT\n" for k in range(1, 7)) + """
.control
op
print -i(vcell)
.endc
.end
"""
IS_TYP = 4.5e-16                                        # 3.1 V at 20 mA, 2.8 V at 5 mA
IS_HIGH = IS_TYP / math.exp(0.2 / (3.6 * 0.02585))     # 0.2 V higher: a 3.3 V-class LED


def run(**p):
    with tempfile.NamedTemporaryFile("w", suffix=".cir") as f:   # ngspice -b won't read a netlist from stdin
        f.write(NET.format(**p))
        f.flush()
        out = subprocess.run(["ngspice", "-b", f.name], text=True, capture_output=True).stdout
    return float(re.search(r"-i\(vcell\) = ([-+0-9.e]+)", out).group(1))


CELLS = {"fresh": (3.0, 15), "tired": (2.8, 40)}
NEED = {"fresh": 3e-3, "tired": 1e-3}
ok = True
print(f"{'LEDs':6}{'gain':6}{'temp':>6} {'cell':7}{'dry finger':>12}{'firm touch':>12}")
for led, q, temp, cell in itertools.product(("spec", "3.3V"), ("typ", "weak"), (15, 25, 35), CELLS):
    vbat, rint = CELLS[cell]
    k = 0.4 if q == "weak" else 1.0
    i_dry, i_firm = (run(bfn=416.4 * k, bfp=180.7 * k, isd=IS_TYP if led == "spec" else IS_HIGH,
                         temp=temp, vbat=vbat, rint=rint, rskin=rs) for rs in ("10meg", "1meg"))
    flag = ""
    if led == "spec" and i_dry < NEED[cell]:
        flag, ok = "  FAIL", False
    print(f"{led:6}{q:6}{temp:>5}C {cell:7}{i_dry*1e3:>10.2f}mA{i_firm*1e3:>10.2f}mA{flag}")
print()
for temp, leak, limit in ((70, "1e13", 1e-9), (70, "100meg", 1e-6)):
    i = run(bfn=416.4, bfp=180.7, isd=IS_TYP, temp=temp, vbat=3.2, rint=15, rskin=leak)
    flag = "" if i < limit else "  FAIL"
    ok &= i < limit
    print(f"idle at {temp} C, {'clean board' if leak == '1e13' else '100 Mohm surface leakage'}: {i*1e9:.3f} nA{flag}")
print("\nPASS" if ok else "\nFAIL")
raise SystemExit(0 if ok else 1)
