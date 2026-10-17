import numpy as np
import matplotlib
matplotlib.use("Agg")                      
import matplotlib.pyplot as plt
from hemotwin_core import conc_iv, friberg_odeint, THRESH

# The three numbers that make this patient unique (illustrative values):
CIRC0 = 5.0     # baseline ANC before chemo (10^9/L)
MTT   = 90   # mean transit time, hours: sets WHEN the nadir happens
SLOPE = 6    # drug sensitivity: sets HOW DEEP the nadir is
theta = (CIRC0, MTT, SLOPE)

hours = np.arange(0, 21 * 24 + 1, 1.0)     # one 21-day cycle, hourly
dose_mg = 0                            # one infusion at hour 0
conc = lambda t: float(conc_iv(np.array([t]), [0.0], dose_mg)[0])

anc = friberg_odeint(theta, conc, hours)
i = anc.argmin()
print(f"Nadir: day {hours[i] / 24:.1f}, ANC = {anc[i]:.2f} x10^9/L "
      f"({'BELOW' if anc[i] < THRESH else 'above'} the 0.5 grade-4 threshold)")

plt.figure(figsize=(7, 3.6))
plt.plot(hours / 24, anc, lw=2, label="forecast ANC")
plt.axhline(THRESH, color="red", ls=":", label="0.5 threshold")
plt.xlabel("day of cycle"); plt.ylabel("ANC (10^9/L)")
plt.title("My first HemoTwin curve (synthetic, illustrative)")
plt.legend(); plt.grid(alpha=.3); plt.tight_layout()
plt.savefig("first_curve.png", dpi=150)
print("Saved first_curve.png")
