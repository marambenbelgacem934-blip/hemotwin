# hemotwin
# HemoTwin

**A patient-specific digital twin that forecasts when a chemotherapy patient is most vulnerable to infection, and updates that forecast every time a new blood count arrives.**

> **Research prototype. Synthetic data only. Not a medical device.** HemoTwin is a concept for clinical decision support (for clinician review). It has not been validated on real patients.

Built for the CodeTheCure hackathon, category: **Patient Experience & Support**.

![HemoTwin forecast: population vs personalized](docs/forecast.png)

*Left: population forecast with no blood counts. Right: personalized forecast after two blood counts (red dots). Synthetic patient, illustrative parameters.*

---

## The problem

Chemotherapy damages the bone marrow cells that make neutrophils, the white blood cells that fight bacterial infection. About 7 to 14 days after an infusion, the neutrophil count reaches a lowest point (the **nadir**). When the absolute neutrophil count (ANC) falls below **0.5 × 10⁹/L** (grade 4 neutropenia), a fever can turn into sepsis within hours.

Blood counts are checked only every few days, and patients are usually told, in general terms, to call if they have a fever. Nobody tells them *when* the danger is highest for *them*.

## What HemoTwin does

1. **Forecasts** the patient's ANC curve for the cycle with the Friberg semi-mechanistic myelosuppression model, including the likely nadir day and depth, **with uncertainty bands** (not a single made-up number).
2. **Personalizes** the forecast by Bayesian updating: 5,000 candidate "versions" of the patient are re-weighted whenever a new blood count arrives, so the forecast shifts and narrows for that patient.
3. **(In progress)** Uses a simulated wearable skin-temperature node so that the *same* temperature rise is low priority early in the cycle but urgent inside the predicted nadir window.
4. **(In progress)** Shows a plain-language view for the patient and a detailed view for the care team.

## Current status

| Component | Status |
|---|---|
| Friberg model + simple drug-exposure model | Done (`hemotwin_core.py`) |
| Ensemble personalization (reweighting on blood counts) | Done |
| Forecast bands, nadir day, 48-hour breach probability | Done |
| Interactive forecast chart | Done (`forecast_plot.py`) |
| Python version of the sensing-node logic (baseline, fever flag) | Done, not yet connected to the twin (`node.py`) |
| Context-aware alert engine | In progress |
| Wokwi (simulated ESP32) firmware | In progress |
| Patient and clinician dashboards | In progress |
| Cohort validation (coverage, calibration) | Planned |

## First result (one synthetic patient)

Running `personalize_demo.py`:

| Blood counts available | Nadir day (5th / median / 95th percentile) | Width of 90% range | P(ANC < 0.5 within 48 h, at day 4) |
|---|---|---|---|
| None (population forecast) | 7.1 / 9.5 / 12.9 | 5.8 days | 0.08 |
| Day 0 and day 4 | 6.8 / 7.9 / 9.5 | 2.7 days | 0.50 |

This is a **single example**, not a statistic. A multi-patient validation is planned.

## How to run it

Requires Python 3.10 or newer.

```bash
# 1. Create and activate a virtual environment (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
# (Mac/Linux: source .venv/bin/activate)

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Run the examples
python first_curve.py          # one patient, one cycle -> first_curve.png
python personalize_demo.py     # forecast before/after blood counts (prints results)
python forecast_plot.py        # interactive chart -> forecast.html
```

## How it works (short version)

- The model is a five-compartment "assembly line": proliferating cells, three transit compartments, and circulating neutrophils (the ANC). The chemotherapy exposure slows the first compartment, and a feedback term speeds production up when the count is low.
- Each patient is described by three numbers: baseline ANC (`Circ0`), mean transit time (`MTT`, which sets *when* the nadir occurs) and drug sensitivity (`slope`, which sets *how deep* it is).
- The twin simulates 5,000 candidate patients drawn from a population prior, then weights each one by how well it matches the observed blood counts (importance sampling). Weighted percentiles give the forecast bands. The effective sample size (ESS) is reported so a falsely confident forecast is not shown.
- Parameters are **illustrative and not calibrated** to published values yet. The drug-exposure model is a simplified surrogate.

## Files

| File | Purpose |
|---|---|
| `hemotwin_core.py` | Drug exposure, Friberg model (single-patient and fast ensemble solvers), reweighting, forecast summaries |
| `first_curve.py` | Simplest example: one patient's ANC curve |
| `personalize_demo.py` | Shows the forecast changing after blood counts |
| `forecast_plot.py` | Interactive Plotly chart (population vs personalized) |
| `node.py` | Python version of the planned sensing-node logic (filtering, time-of-day baseline, fever flag) |

The empty folders (`alerts/`, `api/`, `dashboard/`, `db/`, `docs/`, `firmware/`, `model/`, `simulation/`, `validation/`) are reserved for the next stages.

## Limitations (please read)

- **Synthetic data only.** No real patient data was used and nothing here has been tested clinically.
- **Not calibrated.** Model parameters are illustrative; they must be calibrated to published values and real data before any claim about accuracy.
- **Single drug, single scenario.** The demo uses one docetaxel-style regimen. Multi-drug regimens would need regimen-specific exposure models.
- **A wearable cannot measure ANC.** Only a blood test can. The planned sensor detects fever-like temperature changes; the twin supplies the context for when that matters.
- **Skin temperature is not core temperature.** The planned design uses deviation from the patient's own baseline, and its thresholds are placeholders.
- **Simulated hardware.** The sensing node is prototyped in simulation; physical validation is a future step.
- **Decision support, not decisions.** Any suggestion is for clinician review. HemoTwin does not diagnose or prescribe.

## References

- Friberg LE, Henningsson A, Maas H, Nguyen L, Karlsson MO. *Model of chemotherapy-induced myelosuppression with parameter consistency across drugs.* J Clin Oncol 2002;20:4713-4721.
- NCI Common Terminology Criteria for Adverse Events (CTCAE): neutropenia grading.

## Author

[maram ben belgacem]

## License

