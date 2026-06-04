import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from config import COLORS, CHART_COLORS
from utils.theme import apply_theme
from analytics.predictions import forecast_hrv, forecast_sleep, forecast_readiness, compute_sickness_risk, forecast_sickness_risk


def _render_forecast_chart(dates, vals, lower, upper, chart_color, fill_color, ytitle, unit, chart_key, actual_df=None, actual_y=None, actual_color=None, fmt=".0f", dark=False):
    fig = go.Figure()
    if actual_df is not None and actual_y is not None:
        x_actual = actual_df.index if isinstance(actual_df.index, pd.DatetimeIndex) else (pd.to_datetime(actual_df["date"]).tail(30) if "date" in actual_df.columns else actual_df.index)
        fig.add_trace(go.Scatter(
            x=x_actual,
            y=actual_y,
            mode="lines", line=dict(color=actual_color or chart_color, width=2),
            name="Actual", hovertemplate=f"%{{y:{fmt}}}<extra></extra>",
        ))
    fig.add_trace(go.Scatter(
        x=dates, y=vals,
        mode="lines+markers", line=dict(color=chart_color, width=2, dash="dash"),
        marker=dict(size=6, color=chart_color),
        name="Forecast", hovertemplate=f"%{{y:{fmt}}}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=pd.concat([pd.Series(dates), pd.Series(dates)[::-1]]),
        y=pd.concat([pd.Series(upper), pd.Series(lower)[::-1]]),
        fill="toself", fillcolor=fill_color,
        line=dict(width=0), showlegend=False,
        hoverinfo="skip",
    ))
    apply_theme(fig, dark)
    fig.update_layout(height=350, yaxis_title=ytitle, showlegend=actual_df is not None)
    st.plotly_chart(fig, use_container_width=True, key=chart_key)


def _is_dark():
    return st.session_state.get("dark_mode", False)


def render_predictions(data):
    dark = _is_dark()
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.15rem;">
        <h1 style="font-size:1.5rem;font-weight:700;color:{COLORS['text_dark']};margin:0;">Predictions</h1>
        <span style="background:{COLORS['orange_light']};color:{COLORS['orange']};font-size:0.7rem;font-weight:600;padding:0.15rem 0.5rem;border-radius:999px;">FORECAST</span>
    </div>
    <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0 0 1.25rem 0;">7-day forecasts for key metrics</p>
    """, unsafe_allow_html=True)

    hrv_df = data.get("hrv", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())

    tab1, tab2, tab3, tab4 = st.tabs(["HRV Forecast", "Sleep Forecast", "Readiness Forecast", "Sickness Risk"])

    with tab1:
        st.markdown(f'<h4 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1rem;margin:0 0 1rem;">Heart Rate Variability — Next 7 Days</h4>', unsafe_allow_html=True)
        hrv_forecast = forecast_hrv(hrv_df) if not hrv_df.empty else None
        if hrv_forecast:
            dates, vals, lower, upper = hrv_forecast
            actual_df = hrv_df.tail(30)
            _render_forecast_chart(
                dates, vals, lower, upper,
                chart_color=CHART_COLORS["primary"],
                fill_color=CHART_COLORS["fill_primary"],
                ytitle="HRV (ms)",
                unit="ms", chart_key="hrv_forecast_chart",
                actual_df=actual_df,
                actual_y=actual_df["value"] if not actual_df.empty else None,
                actual_color=CHART_COLORS["lavender"],
                dark=dark,
            )
            st.markdown(f"""
            <div class="card" style="text-align:center; padding: 1rem;">
                <p style="color:{COLORS['text_muted']};font-size:0.8rem;margin:0;">Predicted HRV in 7 days</p>
                <p style="color:{COLORS['lavender']};font-size:2rem;font-weight:700;margin:0.25rem 0 0;">{vals[-1]:.0f} <span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']};">ms</span></p>
                <p style="color:{COLORS['text_muted']};font-size:0.7rem;margin:0.25rem 0 0;">95% CI: {lower[-1]:.0f} – {upper[-1]:.0f} ms</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("Need at least 7 days of HRV data to forecast. Keep tracking!")

    with tab2:
        st.markdown(f'<h4 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1rem;margin:0 0 1rem;">Sleep Duration — Next 7 Days</h4>', unsafe_allow_html=True)
        sleep_forecast = forecast_sleep(sleep_df) if not sleep_df.empty else None
        if sleep_forecast:
            dates, vals, lower, upper = sleep_forecast
            actual_df = sleep_df.tail(30)
            _render_forecast_chart(
                dates, vals, lower, upper,
                chart_color=CHART_COLORS["primary"],
                fill_color=CHART_COLORS["fill_primary"],
                ytitle="Hours",
                unit="h", chart_key="sleep_forecast_chart",
                actual_df=actual_df,
                actual_y=actual_df["duration_seconds"] / 3600 if not actual_df.empty else None,
                actual_color=CHART_COLORS["sleep_light"],
                fmt=".1f",
                dark=dark,
            )
            st.markdown(f"""
            <div class="card" style="text-align:center; padding: 1rem;">
                <p style="color:{COLORS['text_muted']};font-size:0.8rem;margin:0;">Predicted sleep in 7 days</p>
                <p style="color:{COLORS['sleep_deep']};font-size:2rem;font-weight:700;margin:0.25rem 0 0;">{vals[-1]:.1f} <span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']}">h</span></p>
                <p style="color:{COLORS['text_muted']};font-size:0.7rem;margin:0.25rem 0 0;">95% CI: {lower[-1]:.1f} – {upper[-1]:.1f} h</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("Need at least 7 days of sleep data to forecast.")

    with tab3:
        st.markdown(f'<h4 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1rem;margin:0 0 1rem;">Readiness Score — Next 7 Days</h4>', unsafe_allow_html=True)
        sleep_scores = sleep_df["sleep_score"].dropna() if not sleep_df.empty and "sleep_score" in sleep_df.columns else pd.Series(dtype=float)
        recovery_scores = pd.Series(dtype=float)
        hrv_scores = pd.Series(dtype=float)
        if not hrv_df.empty and "value" in hrv_df.columns:
            hrv_max = hrv_df["value"].tail(30).max()
            if hrv_max and hrv_max > 0 and len(hrv_df) >= 2:
                hrv_scores = hrv_df["value"].tail(30) / hrv_max * 100
                recovery_scores = hrv_scores

        readiness_forecast = forecast_readiness(sleep_scores, recovery_scores, hrv_scores) if len(sleep_scores) >= 7 else None
        if readiness_forecast:
            dates, vals, lower, upper = readiness_forecast
            _render_forecast_chart(
                dates, vals, lower, upper,
                chart_color=CHART_COLORS["teal"],
                fill_color=CHART_COLORS["fill_teal"],
                ytitle="Readiness Score",
                unit="", chart_key="readiness_forecast_chart",
                fmt=".0f",
                dark=dark,
            )
        else:
            st.info("Need more sleep and HRV data to forecast readiness. Keep tracking!")

    with tab4:
        st.markdown(f'<h4 style="color:{COLORS["text_dark"]};font-weight:600;font-size:1rem;margin:0 0 0.25rem;">Sickness Risk — Biomarker Analysis</h4>', unsafe_allow_html=True)
        st.markdown(f'<p style="color:{COLORS["text_muted"]};font-size:0.8rem;margin:0 0 1rem;">Early warning based on HRV, resting HR, sleep, stress, and body battery trends</p>', unsafe_allow_html=True)

        risk = compute_sickness_risk(data)
        illness_forecast = forecast_sickness_risk(data)

        col_a, col_b = st.columns([1, 1])

        with col_a:
            level_colors = {"low": COLORS["green"], "moderate": COLORS["orange"],
                           "elevated": COLORS["coral"], "high": "#BE123C", "unknown": COLORS["text_muted"]}
            lc = level_colors.get(risk["risk_level"], COLORS["text_muted"])
            st.markdown(f"""
            <div class="card" style="text-align:center;padding:1.5rem 1rem;">
                <div style="width:90px;height:90px;border-radius:50%;margin:0 auto 0.75rem;
                    background:conic-gradient({lc} {risk['risk_score']}%, {COLORS['border_light']} 0);
                    display:flex;align-items:center;justify-content:center;">
                    <div style="width:72px;height:72px;border-radius:50%;background:{COLORS['bg_card']};
                        display:flex;align-items:center;justify-content:center;">
                        <span style="font-size:1.75rem;font-weight:700;color:{lc};">{risk['risk_score']}</span>
                    </div>
                </div>
                <p style="font-size:0.85rem;font-weight:600;color:{lc};text-transform:uppercase;margin:0 0 0.15rem;letter-spacing:0.03em;">{risk['risk_level']}</p>
                <p style="font-size:0.7rem;color:{COLORS['text_muted']};margin:0;">Sickness Risk Score</p>
            </div>
            """, unsafe_allow_html=True)

        with col_b:
            if risk["factors"]:
                st.markdown(f'<p style="font-size:0.8rem;font-weight:600;color:{COLORS["text_dark"]};margin:0 0 0.5rem;">Contributing Factors</p>', unsafe_allow_html=True)
                for f in risk["factors"]:
                    bar_color = COLORS["green"] if f["score"] < 25 else (COLORS["orange"] if f["score"] < 50 else COLORS["coral"])
                    st.markdown(f"""
                    <div style="margin-bottom:0.5rem;">
                        <div style="display:flex;justify-content:space-between;font-size:0.7rem;">
                            <span style="color:{COLORS['text_dark']};">{f['name']}</span>
                            <span style="color:{COLORS['text_muted']};">{f['score']}</span>
                        </div>
                        <div class="progress-track"><div class="progress-fill" style="width:{f['score']}%;background:{bar_color};"></div></div>
                        <div style="font-size:0.6rem;color:{COLORS['text_light']};margin-top:0.1rem;">{f['detail']}</div>
                    </div>
                    """, unsafe_allow_html=True)

        if illness_forecast:
            pred_dates, vals, lower, upper, past = illness_forecast
            st.markdown(f'<p style="font-size:0.8rem;font-weight:600;color:{COLORS["text_dark"]};margin:1rem 0 0.5rem;">Risk Forecast — Next 7 Days</p>', unsafe_allow_html=True)
            _render_forecast_chart(
                pred_dates, vals, lower, upper,
                chart_color=CHART_COLORS["coral"],
                fill_color=CHART_COLORS["fill_coral"],
                ytitle="Risk Score", unit="", chart_key="sickness_forecast_chart",
                actual_df=past, actual_y=past.values,
                actual_color=COLORS["text_muted"], fmt=".0f", dark=dark,
            )
        else:
            st.markdown(f'<p style="color:{COLORS["text_muted"]};font-size:0.8rem;margin:1rem 0 0;">Need more data to forecast sickness risk trend.</p>', unsafe_allow_html=True)

        if risk["recommendations"]:
            st.markdown(f"""
            <div class="card" style="padding:1rem;margin-top:0.5rem;">
                <p style="font-size:0.75rem;font-weight:600;color:{COLORS['text_dark']};margin:0 0 0.4rem;">Recommendations</p>
                <ul style="margin:0;padding-left:1rem;">
                {''.join(f'<li style="font-size:0.75rem;color:{COLORS["text_muted"]};margin-bottom:0.25rem;">{r}</li>' for r in risk['recommendations'])}
                </ul>
            </div>
            """, unsafe_allow_html=True)
