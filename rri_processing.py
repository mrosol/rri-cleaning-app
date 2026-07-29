"""Pure data functions for RR-interval calculation, outlier detection and CSV I/O.

Column conventions used throughout the app:
  TIME_COL   "time[s]"              - seconds
  AMP_COL    "IP_amplitude_filtered"
  ECG_COL    "ECG_filtered[mV]"
  RPEAKS_COL "R_peaks"              - 0/1, 1 at a detected R-peak sample
  RRI_COL    "RR_interval[s]"       - NaN except at the midpoint sample between
                                       two consecutive R-peaks, where it holds
                                       time[later peak] - time[earlier peak]
  OUTLIER_COL "RR_outlier"          - 0/1, 1 at a RR_interval sample flagged
                                       as an outlier (0 elsewhere, including
                                       samples with no RR-interval at all)
"""
import numpy as np
import pandas as pd

TIME_COL = "time[s]"
AMP_COL = "IP_amplitude_filtered"
ECG_COL = "ECG_filtered[mV]"
RPEAKS_COL = "R_peaks"
RRI_COL = "RR_interval[s]"
OUTLIER_COL = "RR_outlier"

REQUIRED_UPLOAD_COLUMNS = [TIME_COL, AMP_COL, ECG_COL, RPEAKS_COL]

OUTLIER_METHODS = [
    "3-Sigma (mean ± std)",
    "Modified Z-score (MAD-based)",
    "None",
]
DEFAULT_OUTLIER_THRESHOLD = 3.0


def load_uploaded_csv(file_bytes) -> pd.DataFrame:
    """Parse an uploaded CSV, validate required columns, and add the
    RRi/outlier columns (empty) ready for compute_rri() to fill in.
    """
    df = pd.read_csv(file_bytes)
    missing = [c for c in REQUIRED_UPLOAD_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")
    df = df.reset_index(drop=True)
    df[RPEAKS_COL] = df[RPEAKS_COL].fillna(0).astype(int)
    df[RRI_COL] = np.nan
    df[OUTLIER_COL] = 0
    return df


def peak_indices(df: pd.DataFrame) -> np.ndarray:
    """Sorted row-positions where R_peaks == 1."""
    return np.sort(df.index[df[RPEAKS_COL] == 1].to_numpy())


def detect_outliers_sigma(rri_values: np.ndarray, k: float) -> np.ndarray:
    """Flag values more than k standard deviations from the mean."""
    if len(rri_values) == 0:
        return np.zeros(0, dtype=bool)
    mean = np.mean(rri_values)
    std = np.std(rri_values)
    if std == 0:
        return np.zeros(len(rri_values), dtype=bool)
    return np.abs(rri_values - mean) > k * std


def detect_outliers_mad(rri_values: np.ndarray, k: float) -> np.ndarray:
    """Modified Z-score (Iglewicz & Hoaglin): robust to the outliers themselves,
    unlike the plain mean/std sigma method above.
    """
    if len(rri_values) == 0:
        return np.zeros(0, dtype=bool)
    median = np.median(rri_values)
    mad = np.median(np.abs(rri_values - median))
    if mad == 0:
        return np.zeros(len(rri_values), dtype=bool)
    modified_z = 0.6745 * (rri_values - median) / mad
    return np.abs(modified_z) > k


def detect_outliers(method: str, rri_values: np.ndarray, k: float) -> np.ndarray:
    if method == OUTLIER_METHODS[0]:
        return detect_outliers_sigma(rri_values, k)
    if method == OUTLIER_METHODS[1]:
        return detect_outliers_mad(rri_values, k)
    return np.zeros(len(rri_values), dtype=bool)


def compute_rri(df: pd.DataFrame, method: str, k: float = DEFAULT_OUTLIER_THRESHOLD) -> pd.DataFrame:
    """Recompute RRI_COL/OUTLIER_COL from scratch based on the current R_peaks
    column. Placement: the RRi between peaks at rows p1 < p2 is stored at row
    (p1 + p2) // 2, with value time[p2] - time[p1]. Any previous manual
    outlier overrides are discarded (this is a full recalculation).
    """
    df = df.copy()
    df[RRI_COL] = np.nan
    df[OUTLIER_COL] = 0

    peaks = peak_indices(df)
    if len(peaks) < 2:
        return df

    mid = (peaks[:-1] + peaks[1:]) // 2
    times = df[TIME_COL].to_numpy()
    rri_values = times[peaks[1:]] - times[peaks[:-1]]

    df.loc[mid, RRI_COL] = rri_values
    outlier_mask = detect_outliers(method, rri_values, k)
    if outlier_mask.any():
        df.loc[mid[outlier_mask], OUTLIER_COL] = 1
    return df


def rri_series(df: pd.DataFrame):
    """Rows where an RR-interval is present, in temporal order.
    Returns (row_index, rri_value, is_outlier) arrays.
    """
    mask = df[RRI_COL].notna()
    sub = df.loc[mask]
    return sub.index.to_numpy(), sub[RRI_COL].to_numpy(), sub[OUTLIER_COL].to_numpy().astype(bool)


def export_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Column subset/order for the downloadable CSV."""
    return df[[TIME_COL, AMP_COL, ECG_COL, RPEAKS_COL, RRI_COL, OUTLIER_COL]]
