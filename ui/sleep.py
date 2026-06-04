import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from config import COLORS, CHART_COLORS
from utils.theme import apply_theme
from analytics.trends import week_over_week, month_over_month, day_comparison
from analytics.insights import trends_text, sleep_insight


def _is_dark():
    return st.session_state.get("dark_mode", False)


def render_sleep(data):
    dark = _is_dark()
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.15rem;">
        <h1 style="font-size:1.5rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">Sleep</h1>
        <span class="badge badge--teal">ANALYSIS</span>
    </div>
    <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0 0 1.25rem 0;">Duration, quality, and stage analysis</p>
    """, unsafe_allow_html=True)

    sleep_df = data.get("sleep", pd.DataFrame())
    stages_df = data.get("sleep_stages", pd.DataFrame())

    if sleep_df.empty:
        st.info("No sleep data available yet. Sync your Garmin device.")
        return

    latest = sleep_df.iloc[-1]
    dur_h = latest.get("duration_seconds", 0) / 3600
    score = latest.get("sleep_score")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="card" style="text-align:center;">
            <div class="metric-label">Duration</div>
            <div style="font-size:2rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">
                {dur_h:.1f}<span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']};">h</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        color = COLORS["green"] if score and score >= 70 else COLORS["orange"] if score and score >= 50 else COLORS["coral"]
        st.markdown(f"""
        <div class="card" style="text-align:center;">
            <div class="metric-label">Sleep Score</div>
            <div style="font-size:2rem;font-weight:700;color:{color};margin:0;">
                {score if score else '—'}
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        wow_pct, _ = week_over_week(sleep_df, "duration_seconds")
        mom_pct, _ = month_over_month(sleep_df, "duration_seconds")
        st.markdown(f"""
        <div class="card" style="text-align:center;">
            <div class="metric-label">Trend</div>
            <div style="font-size:0.85rem;color:{COLORS['text_primary']};margin:0;">
                {trends_text("Duration", wow_pct, mom_pct)}
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["Sleep Stages", "Weekly Pattern", "Insights"])

    with tab1:
        if not stages_df.empty:
            dates = pd.to_datetime(stages_df["date"])
            max_date = dates.max()
            min_date = max_date - pd.Timedelta(days=6)
            recent = stages_df[dates >= min_date]
            pivot = recent.groupby(["date", "stage_type"])["duration_seconds"].sum().unstack(fill_value=0) / 60
            stage_colors = {"light": CHART_COLORS["sleep_light"], "deep": CHART_COLORS["sleep_deep"], "rem": CHART_COLORS["sleep_rem"]}
            fig = go.Figure()
            for stage in ["light", "deep", "rem"]:
                if stage in pivot.columns:
                    fig.add_trace(go.Bar(
                        name=stage.capitalize(), x=pivot.index.astype(str), y=pivot[stage],
                        marker_color=stage_colors.get(stage, CHART_COLORS["primary"]),
                        hovertemplate="%{y:.0f} min<extra></extra>",
                    ))
            apply_theme(fig, dark)
            fig.update_layout(
                barmode="stack", height=400,
                yaxis_title="Minutes",
                margin={"l": 40, "r": 20, "t": 20, "b": 50},
                legend={"orientation": "h", "y": -0.3, "x": 0.5, "xanchor": "center"},
                hovermode="x unified",
            )
            st.plotly_chart(fig, use_container_width=True, key="sleep_stages_chart")

    with tab2:
        dow = day_comparison(sleep_df, "duration_seconds")
        if not dow.empty:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=dow.index, y=dow["mean"] / 3600,
                error_y=dict(type="data", array=dow["std"] / 3600, visible=True),
                marker_color=CHART_COLORS["sleep_light"],
                hovertemplate="%{y:.1f}h<extra></extra>",
            ))
            apply_theme(fig, dark)
            fig.update_layout(height=350, yaxis_title="Hours")
            st.plotly_chart(fig, use_container_width=True, key="sleep_day_comp_chart")

    with tab3:
        if not stages_df.empty and not sleep_df.empty:
            recent_sleep = sleep_df.tail(7)
            total_dur = recent_sleep["duration_seconds"].sum()
            deep_pct = 20
            rem_pct = 25
            if total_dur > 0 and not stages_df.empty:
                deep_pct = stages_df[stages_df["stage_type"] == "deep"]["duration_seconds"].sum() / total_dur * 100
                rem_pct = stages_df[stages_df["stage_type"] == "rem"]["duration_seconds"].sum() / total_dur * 100
            insight = sleep_insight(score, dur_h, deep_pct, rem_pct)
            st.markdown(f"""
            <div class="card">
                <h4 style="color:{COLORS['text_dark']};font-weight:600;margin:0 0 0.75rem;">Sleep Quality</h4>
                <p style="color:{COLORS['text_primary']};font-size:0.95rem;line-height:1.6;">{insight}</p>
            </div>
            """, unsafe_allow_html=True)
