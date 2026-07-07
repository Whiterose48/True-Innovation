"""Streamlit public-health dashboard — Python substitute for the Power BI layer
(pj.md section 1 Output / section 2). Reads the Gold layer from DuckDB.

    streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from app.pipeline import init_db, gold_summary  # noqa: E402
import duckdb  # noqa: E402

st.set_page_config(page_title="Oral Screening Dashboard", page_icon="🦷", layout="wide")
st.title("🦷 Oral Screening — Public Health Dashboard")
st.caption("OSCC/OPMD triage overview · Gold layer (DuckDB) · adjunctive screening tool")

init_db()
s = gold_summary()

if s["total"] == 0:
    st.warning("No records yet. Run `python run_demo.py` or POST images to `/predict` first.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total scans", s["total"])
c2.metric("🔴 Refer (red)", s["by_level"].get("red", 0))
c3.metric("🟡 Watch (yellow)", s["by_level"].get("yellow", 0))
c4.metric("🟢 Normal (green)", s["by_level"].get("green", 0))

left, right = st.columns(2)
with left:
    st.subheader("Triage level distribution")
    st.bar_chart(pd.Series(s["by_level"], name="count"))
with right:
    st.subheader("Predicted class distribution")
    st.bar_chart(pd.Series(s["by_class"], name="count"))

st.subheader("By station / location (risk heat)")
station_df = pd.DataFrame(s["by_station"], columns=["station", "scans", "red_flags"])
if not station_df.empty:
    station_df["red_rate_%"] = (station_df["red_flags"] / station_df["scans"] * 100).round(1)
    st.dataframe(station_df, use_container_width=True)

st.subheader("Recent records")
con = duckdb.connect(str(config.WAREHOUSE))
recent = con.execute(
    "SELECT captured_at, station, pred_label, ROUND(confidence,2) conf, "
    "triage_level, refer FROM gold ORDER BY captured_at DESC LIMIT 25"
).df()
con.close()
st.dataframe(recent, use_container_width=True)
