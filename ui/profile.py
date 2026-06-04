import streamlit as st
import pandas as pd
import json
from datetime import date, datetime
from config import COLORS
from data.demo_data import generate_demo_data


def render_profile(data):
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.15rem;">
        <h1 style="font-size:1.5rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">Profile</h1>
        <span style="background:{COLORS['bg_card_alt']};color:{COLORS['text_muted']};font-size:0.7rem;font-weight:600;padding:0.15rem 0.5rem;border-radius:999px;">SETTINGS</span>
    </div>
    <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0 0 1.25rem 0;">Account & data management</p>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="card">
        <p style="color:{COLORS['text_muted']};font-size:0.75rem;text-transform:uppercase;letter-spacing:0.05em;margin:0 0 0.25rem;">Connected Account</p>
        <p style="color:{COLORS['text_dark']};font-size:1.2rem;font-weight:600;margin:0 0 0.25rem;">
            {st.session_state.get("garmin_email", "—")}</p>
        <p style="color:{COLORS['text_muted']};font-size:0.9rem;margin:0;">
            Data range: {st.session_state.get("garmin_days_back", 90)} days
            {' • Demo Mode' if st.session_state.get("demo_mode") else ''}</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f'<h3 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1.1rem;margin:1.5rem 0 1rem;">Data Overview</h3>', unsafe_allow_html=True)
    col1, col2, col3, col4, col5 = st.columns(5)
    labels = ["Heart Rate", "HRV", "Stress", "Sleep", "Daily Stats"]
    keys = ["heart_rate", "hrv", "stress", "sleep", "daily_stats"]
    for col, label, key in zip([col1, col2, col3, col4, col5], labels, keys):
        with col:
            df = data.get(key, None)
            count = len(df) if df is not None and not df.empty else 0
            st.markdown(f"""
            <div class="card" style="text-align:center; padding: 1.25rem 0.5rem;">
                <p style="color:{COLORS['text_muted']};font-size:0.7rem;text-transform:uppercase;letter-spacing:0.05em;margin:0 0 0.25rem;">{label}</p>
                <p style="color:{COLORS['text_dark']};font-size:1.3rem;font-weight:700;margin:0;">{count}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(f'<h3 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1.1rem;margin:1.5rem 0 1rem;">Export Data</h3>', unsafe_allow_html=True)
    ec1, ec2, ec3, ec4 = st.columns(4)
    export_sets = {
        "Heart Rate": "heart_rate",
        "HRV": "hrv",
        "Sleep": "sleep",
        "Daily Stats": "daily_stats",
    }
    for col, (label, key) in zip([ec1, ec2, ec3, ec4], export_sets.items()):
        with col:
            df = data.get(key, pd.DataFrame())
            empty = df.empty
            with st.expander(f"{'●' if not empty else '○'} {label}", expanded=False):
                st.caption(f"{len(df)} records" if not empty else "No data")
                if not empty:
                    def _serialize(val):
                        if isinstance(val, (date, datetime)):
                            return val.isoformat()
                        return val
                    csv = df.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        "CSV", data=csv,
                        file_name=f"{key}.csv", mime="text/csv",
                        key=f"export_csv_{key}", use_container_width=True,
                    )
                    json_str = json.dumps([{k: _serialize(v) for k, v in row.items()} for _, row in df.iterrows()], indent=2)
                    st.download_button(
                        "JSON", data=json_str,
                        file_name=f"{key}.json", mime="application/json",
                        key=f"export_json_{key}", use_container_width=True,
                    )

    st.markdown("<hr>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Refresh All Data", type="secondary", use_container_width=True):
            st.session_state["refresh_data"] = True
            st.rerun()

    with col2:
        if st.button("Disconnect & Log Out", type="secondary", use_container_width=True):
            for key in ["garmin_email", "authenticated", "user_id", "cached_data", "demo_mode", "garmin_days_back"]:
                st.session_state.pop(key, None)
            st.rerun()

    debug_log = st.session_state.get("debug_log", [])
    if debug_log:
        with st.expander("Sync Debug Log", expanded=False):
            st.markdown(f'<p style="color:{COLORS["text_muted"]};font-size:0.8rem;">This log shows what data the Garmin API returned for each day. Useful for diagnosing missing data.</p>', unsafe_allow_html=True)
            st.code("\n".join(debug_log), language="text", line_numbers=False)

    st.markdown(f"""
    <div style="padding: 2rem 0; text-align: center;">
        <p style="color: {COLORS['text_light']}; font-size: 0.8rem; margin: 0;">
            Health Dashboard v1.0 • Powered by Garmin Connect • Built with Streamlit
        </p>
    </div>
    """, unsafe_allow_html=True)
