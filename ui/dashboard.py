import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from config import COLORS, CHART_COLORS
from utils.theme import apply_theme
from analytics.scores import compute_all_scores
from datetime import datetime, timedelta


def _is_dark():
    return st.session_state.get("dark_mode", False)


def _card_header(icon_svg, label):
    c = COLORS
    return f"""
    <div style="display:flex;align-items:center;gap:0.5rem;">
        {icon_svg}
        <span style="font-size:0.7rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:{c['text_muted']};">{label}</span>
    </div>"""


def _to_daily(series, val_col):
    if series.empty or val_col not in series.columns:
        return pd.DataFrame()
    if "timestamp" in series.columns:
        s = series.copy()
        s["date"] = pd.to_datetime(s["timestamp"]).dt.date
        return s.groupby("date")[val_col].mean().reset_index()
    if "date" in series.columns:
        s = series[["date", val_col]].dropna().copy()
        s["date"] = pd.to_datetime(s["date"]).dt.date
        return s.groupby("date")[val_col].mean().reset_index()
    return pd.DataFrame()


def _render_empty_card(title, message="No data available"):
    st.markdown(f"""
    <div class="empty-state">
        <div class="empty-state-title">{title}</div>
        <div class="empty-state-text">{message}</div>
    </div>
    """, unsafe_allow_html=True)


def render_dashboard(data):
    name = st.session_state.get("garmin_email", "Athlete").split("@")[0].replace(".", " ").title()
    demo = st.session_state.get("demo_mode", False)
    dark = _is_dark()

    sleep_df = data.get("sleep", pd.DataFrame())
    hrv_df = data.get("hrv", pd.DataFrame())
    stress_df = data.get("stress", pd.DataFrame())
    bb_df = data.get("body_battery", pd.DataFrame())
    daily_df = data.get("daily_stats", pd.DataFrame())

    stages_df = data.get("sleep_stages", pd.DataFrame())
    scores = compute_all_scores(sleep_df, hrv_df, stress_df, bb_df, daily_df, sleep_stages_df=stages_df) if data else {}

    avg_hrv = hrv_df["value"].tail(7).mean() if not hrv_df.empty and "value" in hrv_df.columns else None
    avg_stress = stress_df["value"].tail(7 * 24).mean() if not stress_df.empty and "value" in stress_df.columns else None
    sleep_score = sleep_df["sleep_score"].iloc[-1] if not sleep_df.empty and "sleep_score" in sleep_df.columns else None
    steps = daily_df["steps"].tail(7).mean() if not daily_df.empty and "steps" in daily_df.columns else None
    vo2_col = daily_df["vo2_max"].dropna() if not daily_df.empty and "vo2_max" in daily_df.columns else pd.Series(dtype=float)
    vo2 = vo2_col.iloc[-1] if not vo2_col.empty else None
    resting_hr = daily_df["resting_hr"].dropna().iloc[-1] if not daily_df.empty and "resting_hr" in daily_df.columns else None
    calories = daily_df["calories"].tail(7).mean() if not daily_df.empty and "calories" in daily_df.columns else None

    recovery = scores.get("recovery", 50) if scores else 50
    readiness = scores.get("readiness", 50) if scores else 50

    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"

    st.markdown(f"""
    <div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;margin-bottom:1.25rem;">
        <div>
            <h1 style="font-size:1.6rem;font-weight:700;color:{COLORS['text_dark']};margin:0;line-height:1.2;">
                {greeting}, {name}
            </h1>
            <p style="color:{COLORS['text_muted']};font-size:0.85rem;margin:0.15rem 0 0;">
                Your fitness snapshot
                <span style="display:inline-block;width:6px;height:6px;border-radius:50%;background:{COLORS['green']};margin-left:0.5rem;vertical-align:middle;"></span>
                <span class="badge badge--{'green' if not demo else 'orange'}">{'Live' if not demo else 'Demo'}</span>
            </p>
        </div>
        <div style="display:flex;align-items:center;gap:0.5rem;padding:0.25rem 0;">
            <span style="font-size:0.75rem;color:{COLORS['text_muted']};">{datetime.now().strftime('%A, %b %d')}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_ring, col_readiness = st.columns([1, 1.2])
    with col_ring:
        _render_activity_ring(steps, calories, resting_hr, daily_df, dark)
    with col_readiness:
        _render_training_readiness(readiness, recovery, sleep_score, avg_hrv, avg_stress, dark)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="section-header">
        <h2>Key Metrics</h2>
        <span class="divider"></span>
    </div>
    """, unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    metrics = [
        ("VO\u2082 Max", f"{vo2:.1f}" if vo2 is not None else "—", "mL/kg/min"),
        ("Resting HR", f"{resting_hr:.0f}" if resting_hr is not None else "—", "bpm"),
        ("Calories", f"{calories:,.0f}" if calories is not None else "—", "avg / day"),
        ("Sleep", f"{sleep_score:.0f}" if sleep_score is not None else "—", "/100"),
    ]
    for col, (label, val, unit) in zip([m1, m2, m3, m4], metrics):
        with col:
            st.markdown(f"""
            <div class="metric-tile">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{val}</div>
                <div class="metric-unit">{unit}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1.3, 1.7])
    with c1:
        _render_hrv_hero(hrv_df, avg_hrv, dark)
    with c2:
        _render_weekly_steps_chart(daily_df, dark)

    c3, c4 = st.columns(2)
    with c3:
        _render_sleep_donut(data, dark)
    with c4:
        _render_body_battery_chart(bb_df, dark)


def _render_activity_ring(steps, calories, resting_hr, daily_df, dark=False):
    steps_goal = 10000
    steps_pct = min(100, (steps / steps_goal) * 100) if steps else 0
    recent_steps = []
    if not daily_df.empty and "steps" in daily_df.columns:
        recent_steps = daily_df["steps"].dropna().tail(7).tolist()

    fig = go.Figure()
    fig.add_trace(go.Indicator(
        mode="gauge",
        value=steps_pct,
        gauge={
            "axis": {"range": [0, 100], "visible": False},
            "bar": {"color": COLORS["primary"], "thickness": 0.25},
            "bgcolor": COLORS["border_light"],
            "borderwidth": 0,
            "shape": "angular",
            "steps": [
                {"range": [0, steps_pct], "color": COLORS["primary"]},
            ],
            "threshold": {
                "line": {"color": COLORS["green"], "width": 3},
                "thickness": 0.8,
                "value": 100,
            },
        },
        number={"font": {"size": 28, "color": COLORS["text_dark"], "family": "Figtree"}, "suffix": "%"},
        title={"text": "Steps Goal", "font": {"size": 11, "color": COLORS["text_muted"], "family": "Figtree"}},
        domain={"x": [0, 1], "y": [0.15, 1]},
    ))

    apply_theme(fig, dark)
    fig.update_layout(height=240, margin=dict(l=30, r=30, t=20, b=5))

    if len(recent_steps) >= 2:
        fig.add_annotation(
            x=0.5, y=-0.05, xref="paper", yref="paper", showarrow=False,
            text=f"<span style='font-size:10px;color:{COLORS['text_muted']};'>Steps: <b>{(steps or 0):,.0f}</b> / day</span>",
            font=dict(size=10, color=COLORS["text_muted"], family="Figtree"),
        )

    activity_icon = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='22 12 18 12 15 21 9 3 6 12 2 12'/></svg>"
    activity_icon = activity_icon.replace('stroke="currentColor"', f'stroke="{COLORS["primary"]}"')
    st.markdown(f"""
    <div class="card-flat" style="padding:1rem;">
        {_card_header(activity_icon, "Activity")}
    """, unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, key="activity_ring", config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)


def _render_training_readiness(readiness, recovery, sleep_score, avg_hrv, avg_stress, dark=False):
    r_color = COLORS["green"] if readiness >= 70 else COLORS["orange"] if readiness >= 50 else COLORS["coral"]
    r_label = "Ready" if readiness >= 70 else "Moderate" if readiness >= 50 else "Rest"
    rec_label = "Recovered" if recovery >= 70 else "Moderate" if recovery >= 50 else "Fatigued"
    r_aria = f"Readiness: {readiness:.0f} out of 100, {r_label}"

    bar_items = [
        ("Recovery", min(recovery, 100), COLORS["green"] if recovery >= 70 else COLORS["orange"] if recovery >= 50 else COLORS["coral"], rec_label),
        ("Sleep", min(sleep_score if sleep_score else 0, 100), COLORS["green"] if sleep_score and sleep_score >= 70 else COLORS["orange"] if sleep_score and sleep_score >= 50 else COLORS["coral"], "good" if sleep_score and sleep_score >= 70 else "moderate" if sleep_score and sleep_score >= 50 else "low"),
        ("HRV", min((avg_hrv / 80) * 100 if avg_hrv else 0, 100), COLORS["green"] if avg_hrv and avg_hrv >= 60 else COLORS["orange"] if avg_hrv and avg_hrv >= 35 else COLORS["coral"], "good" if avg_hrv and avg_hrv >= 60 else "moderate" if avg_hrv and avg_hrv >= 35 else "low"),
        ("Stress", max(0, 100 - (avg_stress if avg_stress else 0)), COLORS["green"] if avg_stress and avg_stress < 35 else COLORS["orange"] if avg_stress and avg_stress < 60 else COLORS["coral"], "low" if avg_stress and avg_stress < 35 else "moderate" if avg_stress and avg_stress < 60 else "high"),
    ]

    bars_html = ""
    for label, val, color, tlabel in bar_items:
        bars_html += (
            '<div role="group" aria-label="' + label + ': ' + f'{val:.0f}' + '%, ' + tlabel + '" '
            'style="margin-bottom:0.5rem;">'
            '<div style="display:flex;justify-content:space-between;font-size:0.75rem;margin-bottom:0.15rem;">'
            '<span style="color:' + COLORS["text_muted"] + ';">' + label + '</span>'
            '<span style="color:' + COLORS["text_dark"] + ';font-weight:600;" aria-hidden="true">' + f'{val:.0f}' + '%</span>'
            '</div>'
            '<div class="progress-track">'
            '<div class="progress-fill" style="width:' + f'{val:.0f}' + '%;background:' + color + ';" role="progressbar" '
            'aria-valuenow="' + f'{val:.0f}' + '" aria-valuemin="0" aria-valuemax="100" '
            'aria-label="' + label + ' ' + f'{val:.0f}' + '%"></div>'
            '</div>'
            '</div>'
        )

    _readiness_svg = ('<svg role="img" aria-label="Training Readiness" width="16" height="16" '
                      'viewBox="0 0 24 24" fill="none" stroke="' + COLORS["primary"] + '" '
                      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                      '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>')
    st.markdown(
        '<div class="card-flat" style="padding:1.25rem;" role="region" aria-label="' + r_aria + '">'
        '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.75rem;">'
        + _card_header(_readiness_svg, "Training Readiness")
        + '<span style="font-size:1.25rem;font-weight:700;color:' + r_color + ';" aria-hidden="true">'
        + f'{readiness:.0f}' + '</span></div>'
        '<div style="text-align:center;padding:0.25rem 0 0.75rem;border-bottom:1px solid '
        + COLORS["border"] + ';margin-bottom:0.75rem;">'
        '<span style="font-size:0.85rem;color:' + r_color + ';font-weight:600;">' + r_label + '</span>'
        '<span style="font-size:0.75rem;color:' + COLORS["text_muted"] + ';margin-left:0.75rem;">Recovery: '
        + rec_label + '</span></div>'
        + bars_html
        + '</div>',
        unsafe_allow_html=True
    )


def _render_hrv_hero(hrv_df, avg_hrv, dark=False):
    hrv_daily = _to_daily(hrv_df, "value")

    if hrv_daily.empty or avg_hrv is None:
        _render_empty_card("Heart Rate Variability", "No HRV data available")
        return

    hrv_color = COLORS["green"] if avg_hrv >= 60 else COLORS["orange"] if avg_hrv >= 35 else COLORS["coral"]
    hrv_label = "Excellent" if avg_hrv >= 60 else "Moderate" if avg_hrv >= 35 else "Low"

    last_7 = hrv_daily.tail(7)
    hrv_fig = go.Figure()
    hrv_fig.add_trace(go.Scatter(
        x=last_7["date"], y=last_7["value"],
        mode="lines+markers",
        line=dict(color=hrv_color, width=2.5, shape="spline"),
        marker=dict(size=6, color="white", line=dict(color=hrv_color, width=2)),
        fill="tozeroy",
        fillcolor=CHART_COLORS["fill_primary"],
        showlegend=False,
        hovertemplate="%{y:.0f} ms<extra></extra>",
    ))
    apply_theme(hrv_fig, dark)
    hrv_fig.update_layout(
        height=100,
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
    )

    _hrv_svg = f"<svg role='img' aria-label='HRV' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='{COLORS['coral']}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z'/></svg>"
    st.markdown(f"""
    <div class="card-flat" style="padding:1.25rem;">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
            {_card_header(_hrv_svg, "HRV Recovery")}
            <span style="font-size:0.75rem;color:{hrv_color};font-weight:600;">{hrv_label}</span>
        </div>
        <div style="font-size:2.5rem;font-weight:700;color:{COLORS['text_dark']};line-height:1.1;">{avg_hrv:.0f}<span style="font-size:1rem;font-weight:400;color:{COLORS['text_muted']};"> ms</span></div>
        <div style="font-size:0.7rem;color:{COLORS['text_muted']};margin-bottom:0.75rem;">7-day average</div>
    """, unsafe_allow_html=True)
    st.plotly_chart(hrv_fig, use_container_width=True, key="hrv_sparkline", config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)


def _render_weekly_steps_chart(daily_df, dark=False):
    if daily_df.empty or "steps" not in daily_df.columns:
        _render_empty_card("Weekly Activity", "No step data available")
        return

    sdf = daily_df[["date", "steps"]].dropna().copy()
    sdf["date"] = pd.to_datetime(sdf["date"])
    sdf = sdf.tail(7)

    if sdf.empty:
        return

    avg = sdf["steps"].mean()
    goal = 10000

    fig = go.Figure()
    bar_colors = [COLORS["primary"] if s >= goal else COLORS["text_light"] for s in sdf["steps"]]
    fig.add_trace(go.Bar(
        x=sdf["date"].dt.strftime("%a"),
        y=sdf["steps"],
        marker=dict(color=bar_colors, line=dict(width=0)),
        hovertemplate="%{y:,.0f} steps<extra></extra>",
        showlegend=False,
    ))
    fig.add_hline(y=goal, line_dash="dash", line_color=COLORS["green"], line_width=1.5,
                  annotation_text=f"Goal: {goal:,.0f}", annotation_font=dict(size=9, color=COLORS["green"], family="Figtree"))

    apply_theme(fig, dark)
    fig.update_layout(
        height=200, margin=dict(l=10, r=20, t=10, b=25),
        xaxis=dict(showgrid=False, tickfont=dict(size=10, color=COLORS["text_muted"])),
        yaxis=dict(showgrid=True, gridcolor=COLORS["border"], zeroline=False, showticklabels=False),
        bargap=0.4,
    )

    steps_icon = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='22 12 18 12 15 21 9 3 6 12 2 12'/></svg>"
    steps_icon = steps_icon.replace('stroke="currentColor"', f'stroke="{COLORS["primary"]}"')
    st.markdown(f"""
    <div class="card-flat" style="padding:1.25rem;">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
            {_card_header(steps_icon, "Weekly Steps")}
            <span style="font-size:0.85rem;font-weight:600;color:{COLORS['text_dark']};">{avg:,.0f}</span>
        </div>
    """, unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, key="weekly_steps", config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)


def _render_sleep_donut(data, dark=False):
    stages_df = data.get("sleep_stages", pd.DataFrame())
    sleep_df = data.get("sleep", pd.DataFrame())

    if stages_df.empty or "stage_type" not in stages_df.columns:
        _render_empty_card("Sleep Recovery", "No sleep data available")
        return

    avg_stages = stages_df.groupby("stage_type")["duration_seconds"].mean()
    total = avg_stages.sum()
    if total == 0:
        return

    dur_h = total / 3600
    sleep_score = sleep_df["sleep_score"].iloc[-1] if not sleep_df.empty and "sleep_score" in sleep_df.columns else None

    label_map = {"light": "Light", "deep": "Deep", "rem": "REM", "awake": "Awake"}
    color_map = {"light": CHART_COLORS["sleep_light"], "deep": CHART_COLORS["sleep_deep"],
                 "rem": CHART_COLORS["sleep_rem"], "awake": CHART_COLORS["sleep_awake"]}
    labels = [label_map.get(s, s) for s in avg_stages.index]
    values = avg_stages.values.tolist()
    colors = [color_map.get(s, COLORS["primary"]) for s in avg_stages.index]

    fig = go.Figure()
    fig.add_trace(go.Pie(
        labels=labels, values=values, hole=0.65,
        marker=dict(colors=colors, line=dict(color=COLORS["bg_card"], width=3)),
        textinfo="none", hoverinfo="label+percent",
        sort=False, direction="clockwise", rotation=0,
    ))
    apply_theme(fig, dark)
    fig.update_layout(height=180, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)

    score_color = COLORS["green"] if sleep_score and sleep_score >= 70 else COLORS["orange"] if sleep_score and sleep_score >= 50 else COLORS["coral"]

    sleep_icon = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/></svg>"
    sleep_icon = sleep_icon.replace('stroke="currentColor"', f'stroke="{COLORS["teal"]}"')
    st.markdown(f"""
    <div class="card-flat" style="padding:1.25rem;">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.25rem;">
            {_card_header(sleep_icon, "Sleep Recovery")}
            <span style="font-size:0.85rem;font-weight:600;color:{score_color};">{sleep_score if sleep_score else '—'}</span>
        </div>
    """, unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, key="fitness_sleep_donut", config={"displayModeBar": False})

    hrs = [v / 3600 for v in values]
    legend_html = ""
    for label, hr, color in zip(labels, hrs, colors):
        legend_html += (
            '<div style="display:flex;align-items:center;justify-content:space-between;padding:0.2rem 0;border-bottom:1px solid '
            + COLORS["border"] + ';">'
            '<div style="display:flex;align-items:center;gap:0.35rem;">'
            '<span style="display:inline-block;width:7px;height:7px;border-radius:2px;background:' + color + ';"></span>'
            '<span style="font-size:0.75rem;color:' + COLORS["text_muted"] + ';">' + label + '</span>'
            '</div>'
            '<span style="font-size:0.75rem;font-weight:600;color:' + COLORS["text_dark"] + ';">' + f'{hr:.1f}' + 'h</span>'
            '</div>'
        )

    st.markdown(
        '<div style="margin-top:0.25rem;">'
        '<div style="display:flex;justify-content:space-between;font-size:0.75rem;padding:0.35rem 0;border-bottom:1px solid '
        + COLORS["border"] + ';">'
        '<span style="color:' + COLORS["text_muted"] + ';">Total sleep</span>'
        '<span style="font-weight:600;color:' + COLORS["text_dark"] + ';">' + f'{dur_h:.1f}' + 'h</span>'
        '</div>'
        + legend_html
        + '</div>'
        '</div>',
        unsafe_allow_html=True
    )


def _render_body_battery_chart(bb_df, dark=False):
    if bb_df.empty:
        _render_empty_card("Energy Levels", "No body battery data available")
        return

    fig = go.Figure()
    today = datetime.now().date()
    bb_plot = bb_df.copy()
    if "timestamp" in bb_plot.columns:
        bb_plot["dt"] = pd.to_datetime(bb_plot["timestamp"]).dt.date
        today_bb = bb_plot[bb_plot["dt"] == today]
        if today_bb.empty:
            today_bb = bb_plot.tail(24)
        today_bb = today_bb.sort_values("timestamp")

        fig.add_trace(go.Scatter(
            x=today_bb["timestamp"], y=today_bb["value"],
            mode="lines",
            line=dict(color=CHART_COLORS["teal"], width=2.5, shape="spline"),
            fill="tozeroy",
            fillcolor=CHART_COLORS["fill_teal"],
            hovertemplate="%{y:.0f}<extra></extra>",
            showlegend=False,
        ))
        apply_theme(fig, dark)
        fig.update_layout(
            height=180, margin=dict(l=10, r=20, t=5, b=25),
            xaxis=dict(showgrid=False, tickfont=dict(size=9, color=COLORS["text_muted"]), tickformat="%I %p"),
            yaxis=dict(range=[0, 100], showgrid=True, gridcolor=COLORS["border"], zeroline=False, showticklabels=False),
        )

        min_bb, max_bb = today_bb["value"].min(), today_bb["value"].max()
        recharge = max_bb - min_bb
        energy_color = COLORS["green"] if max_bb >= 70 else COLORS["orange"] if max_bb >= 50 else COLORS["coral"]
    else:
        min_bb, max_bb, recharge, energy_color = 0, 0, 0, COLORS["text_muted"]

    energy_icon = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M13 2L3 14h9l-1 8 10-12h-9l1-8z'/></svg>"
    energy_icon = energy_icon.replace('stroke="currentColor"', f'stroke="{COLORS["teal"]}"')
    st.markdown(f"""
    <div class="card-flat" style="padding:1.25rem;">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
            {_card_header(energy_icon, "Energy Today")}
        </div>
    """, unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, key="body_battery_today", config={"displayModeBar": False})
    st.markdown(f"""
        <div style="display:flex;justify-content:space-between;margin-top:0.25rem;">
            <div style="text-align:center;flex:1;">
                <div style="font-size:0.65rem;color:{COLORS['text_muted']};">Peak</div>
                <div style="font-size:1.1rem;font-weight:700;color:{energy_color};">{max_bb:.0f}</div>
            </div>
            <div style="text-align:center;flex:1;">
                <div style="font-size:0.65rem;color:{COLORS['text_muted']};">Low</div>
                <div style="font-size:1.1rem;font-weight:700;color:{COLORS['text_dark']};">{min_bb:.0f}</div>
            </div>
            <div style="text-align:center;flex:1;">
                <div style="font-size:0.65rem;color:{COLORS['text_muted']};">Recharge</div>
                <div style="font-size:1.1rem;font-weight:700;color:{COLORS['teal']};">+{recharge:.0f}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
