"""HemoTwin reference core: PK + Friberg PD + ensemble personalization.
Units: time in hours, ANC in 10^9/L (0.5 = 500 cells/uL, CTCAE grade 4).
Parameters below are ILLUSTRATIVE, not calibrated to published values."""
import numpy as np
from scipy.integrate import odeint

THRESH = 0.5      # grade 4 neutropenia threshold, 10^9/L
GAMMA = 0.16      # fixed feedback exponent (illustrative)

# ---------- PK: 1-compartment IV, zero-order infusion ----------
def conc_iv(t, dose_times_h, dose_mg, t_inf=1.0, ke=0.03, vol=150.0):
    t = np.asarray(t, float)
    c = np.zeros_like(t)
    r = dose_mg / t_inf / (ke * vol)          # R0 / (ke*V)
    for t0 in dose_times_h:
        dt = t - t0
        during = (dt >= 0) & (dt < t_inf)
        after = dt >= t_inf
        c[during] += r * (1 - np.exp(-ke * dt[during]))
        c[after] += r * (1 - np.exp(-ke * t_inf)) * np.exp(-ke * (dt[after] - t_inf))
    return c

# ---------- Drug effect: saturating (Emax-type), always in [0,1) ----------
def effect(x):
    return x / (1.0 + x)          # x = slope * concentration

# ---------- PD: reference solver (one patient, scipy odeint) ----------
def friberg_odeint(theta, conc_fn, t_grid):
    circ0, mtt, slope = theta
    ktr = 4.0 / mtt
    def rhs(y, t):
        prol, t1, t2, t3, circ = y
        circ = max(circ, 1e-6)
        e = effect(slope * conc_fn(t))
        return [ktr * prol * (1 - e) * (circ0 / circ) ** GAMMA - ktr * prol,
                ktr * (prol - t1), ktr * (t1 - t2),
                ktr * (t2 - t3), ktr * (t3 - circ)]
    return odeint(rhs, [circ0] * 5, t_grid, hmax=0.5)[:, 4]

# ---------- PD: vectorised RK4 over the whole ensemble ----------
def friberg_bank(theta, conc_half, dt=1.0):
    """theta (N,3)=[circ0, mtt, slope]; conc_half sampled every dt/2 (len 2T-1)."""
    circ0, mtt, slope = theta.T
    ktr = 4.0 / mtt
    n, steps = len(circ0), (len(conc_half) + 1) // 2
    y = np.tile(circ0, (5, 1))
    out = np.empty((n, steps)); out[:, 0] = y[4]
    def f(y, c):
        e = effect(slope * c)
        circ = np.maximum(y[4], 1e-6)
        d = np.empty_like(y)
        d[0] = ktr * y[0] * (1 - e) * (circ0 / circ) ** GAMMA - ktr * y[0]
        d[1:] = ktr * (y[:-1] - y[1:])
        return d
    for i in range(steps - 1):
        c0, ch, c1 = conc_half[2 * i: 2 * i + 3]
        k1 = f(y, c0); k2 = f(y + .5 * dt * k1, ch)
        k3 = f(y + .5 * dt * k2, ch); k4 = f(y + dt * k3, c1)
        y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[:, i + 1] = y[4]
    return out

def sample_prior(n, rng, med, sd):
    return np.exp(np.log(med) + rng.standard_normal((n, 3)) * sd)

# ---------- Personalisation: importance reweighting ----------
def reweight(bank, t_idx, y_obs, sigma=0.2):
    pred = np.maximum(bank[:, t_idx], 1e-6)
    ll = -0.5 * (((np.log(y_obs) - np.log(pred)) / sigma) ** 2).sum(axis=1)
    w = np.exp(ll - ll.max()); w /= w.sum()
    return w, 1.0 / np.sum(w ** 2)             # weights, effective sample size

def wquantile(x, w, qs):
    """Weighted quantiles along axis 0. x (N,T), w (N,), qs list -> (len(qs),T)."""
    idx = np.argsort(x, axis=0)
    xs = np.take_along_axis(x, idx, 0)
    cw = np.cumsum(w[idx], axis=0)
    cols = np.arange(x.shape[1])
    return np.array([xs[np.minimum((cw < q).sum(0), len(w) - 1), cols] for q in qs])

def summarize(bank, w, now_idx, cycle):
    """cycle = slice of grid indices for the current cycle."""
    seg = bank[:, cycle]
    nadir_t = seg.argmin(1) + cycle.start
    nadir_v = seg.min(1)
    p48 = float((w * (bank[:, now_idx:now_idx + 49].min(1) < THRESH)).sum())
    q = lambda v: wquantile(v[:, None].astype(float), w, [.05, .5, .95])[:, 0]
    return dict(p48=p48, p_breach=float((w * (nadir_v < THRESH)).sum()),
                nadir_t=q(nadir_t), nadir_v=q(nadir_v))
