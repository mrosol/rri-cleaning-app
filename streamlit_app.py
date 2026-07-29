"""RR-interval analysis app.

Upload a CSV with columns time[s], IP_amplitude_filtered, ECG_filtered[mV],
R_peaks (as exported by the Pneumonitor EDA dashboard's "Export" section).
Lets you manually correct R-peaks, compute RR-intervals, flag/unflag outliers,
and export the enriched result.

Run with:
    streamlit run streamlit_app.py
"""
import hashlib

import streamlit as st

from rri_processing import (
    AMP_COL,
    DEFAULT_OUTLIER_THRESHOLD,
    ECG_COL,
    OUTLIER_COL,
    OUTLIER_METHODS,
    RPEAKS_COL,
    RRI_COL,
    TIME_COL,
    compute_rri,
    export_dataframe,
    load_uploaded_csv,
    peak_indices,
)
from plots import build_poincare_figure, build_signals_figure

st.set_page_config(page_title="RR-interval analysis", layout="wide")
st.title("RR-interval analysis")


# ---------------------------------------------------------------------------
# Sidebar — file upload
# ---------------------------------------------------------------------------
st.sidebar.header("Data")
uploaded = st.sidebar.file_uploader(
    "Upload CSV",
    type=["csv"],
    help=f"Must contain columns: {TIME_COL}, {AMP_COL}, {ECG_COL}, {RPEAKS_COL}",
)
if uploaded is None:
    st.info("Upload a CSV file to get started.")
    st.stop()

file_hash = hashlib.sha1(uploaded.getvalue()).hexdigest()
if st.session_state.get("_file_hash") != file_hash:
    try:
        df = load_uploaded_csv(uploaded)
    except ValueError as e:
        st.sidebar.error(str(e))
        st.stop()
    df = compute_rri(df, OUTLIER_METHODS[0], DEFAULT_OUTLIER_THRESHOLD)
    st.session_state.df = df
    st.session_state._file_hash = file_hash

df = st.session_state.df


# ---------------------------------------------------------------------------
# Sidebar — x-axis choice
# ---------------------------------------------------------------------------
st.sidebar.header("Display")
x_mode = st.sidebar.radio("X-axis", ["Samples", "Time"], index=0)


# ---------------------------------------------------------------------------
# Sidebar — edit R-peaks
# ---------------------------------------------------------------------------
with st.sidebar.expander("Edit R-peaks", expanded=False):
    current_peaks = peak_indices(df).tolist()

    st.caption("Remove an incorrectly detected R-peak")
    if current_peaks:
        peak_to_remove = st.selectbox("Detected R-peak (sample)", current_peaks, key="peak_to_remove")
        if st.button("Delete selected R-peak"):
            st.session_state.df.loc[peak_to_remove, RPEAKS_COL] = 0
            st.rerun()
    else:
        st.write("No R-peaks detected yet.")

    st.caption("Add a missed R-peak")
    new_peak_sample = st.number_input(
        "Sample index", min_value=0, max_value=len(df) - 1, value=0, step=1, key="new_peak_sample"
    )
    if st.button("Add R-peak"):
        if df.loc[new_peak_sample, RPEAKS_COL] == 1:
            st.warning(f"Sample {new_peak_sample} is already an R-peak.")
        else:
            st.session_state.df.loc[new_peak_sample, RPEAKS_COL] = 1
            st.rerun()


# ---------------------------------------------------------------------------
# Sidebar — RR-interval processing (hidden/extended section)
# ---------------------------------------------------------------------------
with st.sidebar.expander("RR-interval processing", expanded=False):
    outlier_method = st.selectbox("Outlier detection method", OUTLIER_METHODS, index=0)
    threshold = DEFAULT_OUTLIER_THRESHOLD
    if outlier_method != "None":
        threshold = st.number_input(
            "Outlier threshold (k)", min_value=0.1, value=DEFAULT_OUTLIER_THRESHOLD, step=0.1,
            help="Sigma method: flags |RRi - mean| > k*std. MAD method: flags modified Z-score > k.",
        )

    if st.button("Calculate RR-intervals"):
        st.session_state.df = compute_rri(st.session_state.df, outlier_method, threshold)
        st.rerun()

    st.divider()
    st.caption("Un-flag an RR-interval wrongly marked as an outlier")
    outlier_rows = df.index[df[OUTLIER_COL] == 1].tolist()
    if outlier_rows:
        outlier_to_clear = st.selectbox("Outlier RR-interval (sample)", outlier_rows, key="outlier_to_clear")
        if st.button("Mark as not an outlier"):
            st.session_state.df.loc[outlier_to_clear, OUTLIER_COL] = 0
            st.rerun()
    else:
        st.write("No RR-intervals currently flagged as outliers.")

    st.caption("Flag an RR-interval as an outlier")
    rri_rows = df.index[df[RRI_COL].notna()].tolist()
    if rri_rows:
        new_outlier_sample = st.selectbox("RR-interval (sample)", rri_rows, key="new_outlier_sample")
        if st.button("Mark as outlier"):
            st.session_state.df.loc[new_outlier_sample, OUTLIER_COL] = 1
            st.rerun()
    else:
        st.write("No RR-intervals computed yet.")


# ---------------------------------------------------------------------------
# Main area — plots
# ---------------------------------------------------------------------------
st.header("Signals")
st.plotly_chart(build_signals_figure(df, x_mode), config={"width": "stretch"})

st.header("Poincare plot")
st.plotly_chart(build_poincare_figure(df), config={"width": "stretch"})


# ---------------------------------------------------------------------------
# Main area — export
# ---------------------------------------------------------------------------
st.header("Export")
default_file_name = (uploaded.name.rsplit(".", 1)[0] + "_rri") if uploaded.name else "rri_results"
file_name = st.text_input("File name", value=default_file_name)
st.download_button(
    "Download results (CSV)",
    data=export_dataframe(df).to_csv(index=False).encode("utf-8"),
    file_name=f"{file_name or default_file_name}.csv",
    mime="text/csv",
)
