import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from hemotwin_core import conc_iv, friberg_bank, sample_prior, reweight, wquantile, THRESH

MED = np.array([5.0, 90.0, 6.0]); SD = np.array([0.25, 0.25, 0.40])
half = np.arange(0, 42 * 24 + 0.5, 0.5)
bank = friberg_bank(sample_prior(5000, np.random.default_rng(7), MED, SD),
                    conc_iv(half, [0.0, 504.0], 135.0))
cycle = slice(0, 504)                       # first 21-day cycle, hourly
days = np.arange(0, 504) / 24

cbc_hours = [0, 96]                         # day 0 and day 4
cbc_values = np.array([3.2, 1.3])

w_pop = np.full(len(bank), 1 / len(bank))
w_me, ess = reweight(bank, cbc_hours, cbc_values, sigma=0.2)

def bands(w):
    return wquantile(bank[:, cycle], w, [0.05, 0.25, 0.5, 0.75, 0.95])

def add_fan(fig, q, color, name, col):
    r, g, b = color
    for lo, hi, alpha, label in [(0, 4, 0.18, "90% range"), (1, 3, 0.35, "50% range")]:
        fig.add_trace(go.Scatter(x=days, y=q[lo], mode="lines", line=dict(width=0),
                                 showlegend=False, hoverinfo="skip"), 1, col)
        fig.add_trace(go.Scatter(x=days, y=q[hi], mode="lines", line=dict(width=0),
                                 fill="tonexty", fillcolor=f"rgba({r},{g},{b},{alpha})",
                                 name=f"{name}: {label}", showlegend=True), 1, col)
    fig.add_trace(go.Scatter(x=days, y=q[2], mode="lines", name=f"{name}: median",
                             line=dict(color=f"rgb({r},{g},{b})", width=3),
                             showlegend=True), 1, col)

fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                    subplot_titles=("Population forecast (no blood counts)",
                                    f"Personalized (after day 0 + day 4 counts, ESS {ess:.0f})"))
add_fan(fig, bands(w_pop), (120, 120, 120), "Population", 1)
add_fan(fig, bands(w_me), (31, 95, 168), "Personalized", 2)

fig.add_trace(go.Scatter(x=[h / 24 for h in cbc_hours], y=cbc_values, mode="markers",
                         marker=dict(size=11, color="#d62728"), name="Blood counts"), 1, 2)
fig.add_hline(y=THRESH, line=dict(color="#d62728", dash="dot"), row=1, col=1,
              annotation_text="0.5 = grade 4 threshold", annotation_position="top left")
fig.add_hline(y=THRESH, line=dict(color="#d62728", dash="dot"), row=1, col=2)
fig.update_xaxes(title_text="day of cycle")
fig.update_yaxes(title_text="ANC (10^9/L)", col=1)
fig.update_layout(title="HemoTwin forecast (synthetic patient, illustrative parameters)",
                  template="plotly_white", height=520, legend=dict(orientation="h", y=-0.2))
fig.write_html("forecast.html", auto_open=True)
print("Saved forecast.html")
