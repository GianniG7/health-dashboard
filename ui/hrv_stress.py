import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from config import COLORS, CHART_COLORS
from utils.theme import apply_theme
from analytics.trends import week_over_week
from analytics.insights import hrv_insight


def _is_dark():
    return st.session_state.get("dark_mode", False)


def render_hrv_stress(data):
    dark = _is_dark()
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.15rem;">
        <h1 style="font-size:1.5rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">HRV & Stress</h1>
        <span class="badge badge--teal">RECOVERY</span>
    </div>
    <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0 0 1.25rem 0;">Autonomic nervous system balance</p>
    """, unsafe_allow_html=True)

    hrv_df = data.get("hrv", pd.DataFrame())
    stress_df = data.get("stress", pd.DataFrame())
    bb_df = data.get("body_battery", pd.DataFrame())

    tab1, tab2, tab3 = st.tabs(["HRV", "Stress", "Body Battery"])

    with tab1:
        if not hrv_df.empty:
            latest_hrv = hrv_df["value"].iloc[-1]
            trend_h_pct, _ = week_over_week(hrv_df, "value")
            insight = hrv_insight(latest_hrv, trend_h_pct)

            col1, col2 = st.columns([1, 2])
            with col1:
                st.markdown(f"""
                <div class="card" style="text-align:center;">
                    <div class="metric-label">Current HRV</div>
                    <div style="font-size:2.5rem;font-weight:700;color:{COLORS['primary']};margin:0.25rem 0;">
                        {latest_hrv:.0f}<span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']};"> ms</span>
                    </div>
                    <div style="font-size:0.85rem;color:{COLORS['text_muted']};margin-top:0.5rem;">{insight}</div>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=pd.to_datetime(hrv_df["date"]), y=hrv_df["value"],
                    mode="lines+markers",
                    line=dict(color=CHART_COLORS["lavender"], width=2, shape="spline"),
                    marker=dict(size=5, color=CHART_COLORS["lavender"]),
                    fill="tozeroy", fillcolor=CHART_COLORS["fill_lavender"],
                    name="HRV", hovertemplate="%{y:.0f} ms<extra></extra>",
                ))
                hrv_roll = hrv_df.assign(rolling=hrv_df["value"].rolling(7, min_periods=1).mean())
                fig.add_trace(go.Scatter(
                    x=pd.to_datetime(hrv_df["date"]), y=hrv_roll["rolling"],
                    mode="lines", line=dict(color=CHART_COLORS["primary"], width=2, dash="dot"),
                    name="7d avg", hovertemplate="%{y:.0f} ms<extra></extra>",
                ))
                apply_theme(fig, dark)
                fig.update_layout(height=350, yaxis_title="ms")
                st.plotly_chart(fig, use_container_width=True, key="hrv_chart")
        else:
            st.info("No HRV data yet.")

    with tab2:
        if not stress_df.empty:
            avg_stress = stress_df["value"].tail(7 * 24).mean()
            daily_stress = stress_df.set_index("timestamp").resample("1h")["value"].mean().reset_index()

            col1, col2 = st.columns([1, 2])
            with col1:
                color = COLORS["green"] if avg_stress < 35 else COLORS["orange"] if avg_stress < 60 else COLORS["coral"]
                st.markdown(f"""
                <div class="card" style="text-align:center;">
                    <div class="metric-label">Avg Stress (7d)</div>
                    <div style="font-size:2.5rem;font-weight:700;color:{color};margin:0.25rem 0;">
                        {avg_stress:.0f}<span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']};"> /100</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=daily_stress["timestamp"], y=daily_stress["value"],
                    mode="lines", line=dict(color=CHART_COLORS["coral"], width=1.5, shape="spline"),
                    fill="tozeroy", fillcolor=CHART_COLORS["fill_coral"],
                    name="Stress", hovertemplate="%{y:.0f}<extra></extra>",
                ))
                apply_theme(fig, dark)
                fig.update_layout(height=350, yaxis_title="Stress level")
                st.plotly_chart(fig, use_container_width=True, key="stress_chart")
        else:
            st.info("No stress data yet.")

    with tab3:
        if not bb_df.empty:
            today_bb = bb_df[bb_df["timestamp"] >= pd.Timestamp.today().normalize()]
            if today_bb.empty:
                today_bb = bb_df.tail(24)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=today_bb["timestamp"], y=today_bb["value"],
                mode="lines", line=dict(color=CHART_COLORS["teal"], width=2, shape="spline"),
                fill="tozeroy", fillcolor=CHART_COLORS["fill_teal"],
                name="Body Battery", hovertemplate="%{y:.0f}<extra></extra>",
            ))
            apply_theme(fig, dark)
            fig.update_layout(height=350, yaxis_title="Body Battery", yaxis=dict(range=[0, 100]))
            st.plotly_chart(fig, use_container_width=True, key="body_battery_chart")

            min_bb, max_bb = today_bb["value"].min(), today_bb["value"].max()
            col1, col2, col3 = st.columns(3)
            for col, label, val, color_key in [
                (col1, "Low", min_bb, "text_dark"),
                (col2, "High", max_bb, "text_dark"),
                (col3, "Recharge", max_bb - min_bb, "teal"),
            ]:
                with col:
                    val_color = COLORS[color_key]
                    st.markdown(f"""
                    <div class="card" style="text-align:center;">
                        <div class="metric-label">{label}</div>
                        <div style="font-size:1.5rem;font-weight:700;color:{val_color};margin:0.25rem 0 0;">
                            {val:.0f}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    if not hrv_df.empty and not stress_df.empty:
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="section-header">
            <h2>HRV & Stress Balance</h2>
            <span class="divider"></span>
        </div>
        """, unsafe_allow_html=True)

        daily_stress = stress_df.set_index("timestamp").resample("1D")["value"].mean().reset_index()
        daily_stress["date"] = pd.to_datetime(daily_stress["timestamp"]).dt.date
        hrv_plot = hrv_df[["date", "value"]].copy()
        hrv_plot["date"] = pd.to_datetime(hrv_plot["date"]).dt.date
        merged = pd.merge(hrv_plot, daily_stress[["date", "value"]], on="date", suffixes=("_hrv", "_stress"), how="inner")

        if not merged.empty:
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(
                go.Scatter(x=pd.to_datetime(merged["date"]), y=merged["value_hrv"],
                           mode="lines+markers", name="HRV",
                           line=dict(color=CHART_COLORS["lavender"], width=2), marker=dict(size=5)),
                secondary_y=False,
            )
            fig.add_trace(
                go.Scatter(x=pd.to_datetime(merged["date"]), y=merged["value_stress"],
                           mode="lines+markers", name="Stress",
                           line=dict(color=CHART_COLORS["coral"], width=2), marker=dict(size=5)),
                secondary_y=True,
            )
            apply_theme(fig, dark)
            fig.update_layout(
                height=350,
                margin={"l": 40, "r": 20, "t": 20, "b": 50},
                legend={"orientation": "h", "y": -0.25, "x": 0.5, "xanchor": "center"},
                hovermode="x unified",
            )
            fig.update_yaxes(title_text="HRV (ms)", secondary_y=False)
            fig.update_yaxes(title_text="Stress", secondary_y=True)
            st.plotly_chart(fig, use_container_width=True, key="hrv_stress_balance_chart")
