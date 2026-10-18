"""Replay a Wokwi serial log through the twin + alert engine.
Usage:  python replay_wokwi.py wokwi_session.txt
        python replay_wokwi.py wokwi_session.txt --day 8.0
"""
import argparse, json, re
import numpy as np
from hemotwin_core import conc_iv, friberg_odeint, friberg_bank, sample_prior, reweight, summarize
from alerts import AlertState, evaluate

PERIOD_H = 5 / 60                      # one Wokwi cycle (3 s) represents 5 minutes of real time
TRUE_THETA = (3.2, 70.0, 6.0)          # reference patient: used to generate synthetic CBCs
CBC_HOURS = [0, 96, 199]               # day 0, day 4, day 8.3

def load_packets(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    packets = []
    for m in re.finditer(r"\{[^{}]*\}", text, flags=re.S):
        try:
            p = json.loads(re.sub(r"\s+", "", m.group(0)))
        except json.JSONDecodeError:
            continue
        if {"skin_temp_c", "fever_flag", "signal_quality"} <= p.keys():
            packets.append(p)
    return packets

def build_twin():
    hours = np.arange(0, 21 * 24 + 1, 1.0)
    conc = lambda t: float(conc_iv(np.array([t]), [0.0], 135.0)[0])
    truth = friberg_odeint(TRUE_THETA, conc, hours)
    cbc_vals = [round(float(truth[h]), 1) for h in CBC_HOURS]
    MED = np.array([5.0, 90.0, 6.0]); SD = np.array([0.25, 0.25, 0.40])
    half = np.arange(0, 42 * 24 + 0.5, 0.5)
    bank = friberg_bank(sample_prior(5000, np.random.default_rng(7), MED, SD), conc_iv(half, [0.0, 504.0], 135.0))
    return bank, cbc_vals

def replay(packets, day, bank, cbc_vals, verbose=True, return_rows=False):
    start_h = day * 24
    known = [(h, v) for h, v in zip(CBC_HOURS, cbc_vals) if h <= start_h]
    if known:
        w, ess = reweight(bank, [k[0] for k in known], np.array([k[1] for k in known]), sigma=0.2)
    else:
        w, ess = np.full(len(bank), 1 / len(bank)), float(len(bank))
    s = summarize(bank, w, int(start_h), slice(0, 504))
    lo, hi = s["nadir_t"][0] - 12, s["nadir_t"][2] + 12
    state, last, counts, rows = AlertState(since_h=start_h), None, {}, []
    if verbose:
        print(f"\n=== Session placed at day {day:.1f} | known CBCs: {len(known)} | 48h breach risk p48={s['p48']:.2f} | "
              f"predicted nadir window: day {lo / 24:.1f} to {hi / 24:.1f} ===")
    for i, p in enumerate(packets):
        t_h = start_h + i * PERIOD_H
        in_window = lo <= t_h <= hi
        state, info = evaluate(state, t_h, s["p48"], in_window, bool(p["fever_flag"]), p["signal_quality"], ess,
                               marker=bool(p.get("marker", False)))
        counts[info["state"]] = counts.get(info["state"], 0) + 1
        rows.append(dict(i=i + 1, t_h=t_h, state=info["state"], temp=p["skin_temp_c"], delta=p.get("delta_c"),
                         fever=bool(p["fever_flag"]), marker=bool(p.get("marker", False)), text=info["patient_text"], reason=info["reason"]))
        if info["state"] != last and verbose:
            btn = " [BUTTON PRESSED]" if p.get("marker") else ""
            print(f"  packet {i + 1:3d} (temp {p['skin_temp_c']:.2f}, delta {p.get('delta_c', float('nan')):+.2f}){btn}: {info['state']:6s} {info['patient_text']}")
            last = info["state"]
    if return_rows:
        return counts, rows, dict(p48=s["p48"], ess=ess, n_cbc=len(known), window=(lo / 24, hi / 24))
    return counts

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("log"); ap.add_argument("--day", type=float, default=None)
    a = ap.parse_args()
    pk = load_packets(a.log)
    print(f"Loaded {len(pk)} packets from {a.log}")
    if not pk: raise SystemExit("No valid packets found. Paste the JSON lines from the Wokwi serial monitor into the file.")
    bank, cbc_vals = build_twin()
    for d in ([a.day] if a.day is not None else [2.0, 8.0]):
        replay(pk, d, bank, cbc_vals)