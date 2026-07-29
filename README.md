# RR-interval analysis app

A Streamlit app for cleaning and analyzing RR-interval (heartbeat) data exported
from the Pneumonitor EDA dashboard. Upload a CSV, manually correct detected
R-peaks, recompute RR-intervals, flag/unflag outliers, inspect the signals and
Poincare plot, and export the enriched result.

## Input data format

The uploaded CSV must contain the following columns:

| Column                  | Description                                                  |
| ----------------------- | -------------------------------------------------------------|
| `time[s]`                | Time in seconds                                              |
| `IP_amplitude_filtered`  | Filtered impedance pneumography amplitude                    |
| `ECG_filtered[mV]`       | Filtered ECG signal (mV)                                     |
| `R_peaks`                | 0/1, 1 at a detected R-peak sample                            |

This matches what the Pneumonitor EDA dashboard's "Export" section produces.

## Features

- **Signal & Poincare plots** — visualize the ECG/amplitude signals alongside
  R-peaks, and view the Poincare plot of RR-intervals.
- **Edit R-peaks** — remove incorrectly detected R-peaks or add missed ones by
  sample index.
- **RR-interval processing** — recompute RR-intervals from the current R-peaks,
  with configurable outlier detection (3-sigma or modified Z-score/MAD-based)
  and threshold.
- **Manual outlier correction** — flag an RR-interval as an outlier or clear an
  existing outlier flag.
- **Export** — download the enriched CSV, including RR-intervals and outlier
  flags, under a custom file name.

## How to run it on your own machine

Prerequisite: install `uv` if you don't already have it.

```
$ curl -LsSf https://astral.sh/uv/install.sh | sh
```

1. Sync the dependencies

   ```
   $ uv sync
   ```

2. Run the app

   ```
   $ uv run streamlit run streamlit_app.py
   ```
