import numpy as np
from hemotwin_core import conc_iv, friberg_bank, sample_prior, reweight, summarize

MED = np.array([5.0, 90.0, 6.0])        # population medians: Circ0, MTT, slope
SD  = np.array([0.25, 0.25, 0.40])      # how much patients differ (log scale)

hours_half = np.arange(0, 42 * 24 + 0.5, 0.5)         # two cycles, half-hour grid
conc_half = conc_iv(hours_half, [0.0, 504.0], 135.0)  # doses at hour 0 and hour 504

rng = np.random.default_rng(7)
bank = friberg_bank(sample_prior(5000, rng, MED, SD), conc_half)   # 5000 candidate patients

def show(label, w):
    s = summarize(bank, w, now_idx=96, cycle=slice(0, 504))
    lo, mid, hi = s["nadir_t"] / 24
    print(f"{label:28s} nadir day {lo:.1f} / {mid:.1f} / {hi:.1f}   "
          f"P(ANC<0.5 in next 48h) = {s['p48']:.2f}")

show("No blood counts yet", np.full(5000, 1 / 5000))

# CBCs: (hour index, ANC). Day 0 = hour 0, day 4 = hour 96.
w, ess = reweight(bank, [0, 96], np.array([3.2, 1.3]), sigma=0.2)
show("After day 0 + day 4 CBCs", w)
print("effective sample size:", round(ess))

w, ess = reweight(bank, [0, 96], np.array([3.2, 2.5]), sigma=0.2)
show("If day-4 ANC were 2.5 instead", w)
