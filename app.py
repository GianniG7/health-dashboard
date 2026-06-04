import streamlit as st
st.set_page_config(
    page_title="Vitalis — Health Dashboard",
    page_icon="V",
    layout="wide",
    initial_sidebar_state="expanded",
)

from config import COLORS, COLORS_LIGHT, COLORS_DARK, CHART_COLORS, CHART_COLORS_DARK
from auth.garmin import decrypt_password
from db.database import init_db
from db.models import User
from db.database import get_session
from data.fetcher import fetch_and_store_all
from data.demo_data import generate_demo_data

from ui.login import render_login
from ui.dashboard import render_dashboard
from ui.sleep import render_sleep
from ui.hrv_stress import render_hrv_stress
from ui.trends import render_trends
from ui.predictions import render_predictions
from ui.profile import render_profile

st.write("<!-- Vitalis Health Dashboard -->")
st.markdown("""<meta name="viewport" content="width=device-width, initial-scale=1.0">""", unsafe_allow_html=True)
st.markdown("""<meta name="description" content="Vitalis health dashboard — track your Garmin fitness metrics">""", unsafe_allow_html=True)
st.markdown("""<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='url(%23g)'/%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='32' y2='32'%3E%3Cstop offset='0' stop-color='%230891B2'/%3E%3Cstop offset='1' stop-color='%23059669'/%3E%3C/linearGradient%3E%3C/defs%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='Figtree,sans-serif' font-size='20' font-weight='700' fill='white'%3EV%3C/text%3E%3C/svg%3E">""", unsafe_allow_html=True)
st.markdown("""<link rel="apple-touch-icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='url(%23g)'/%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='32' y2='32'%3E%3Cstop offset='0' stop-color='%230891B2'/%3E%3Cstop offset='1' stop-color='%23059669'/%3E%3C/linearGradient%3E%3C/defs%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='Figtree,sans-serif' font-size='20' font-weight='700' fill='white'%3EV%3C/text%3E%3C/svg%3E">""", unsafe_allow_html=True)
st.markdown("""<meta name="apple-mobile-web-app-capable" content="yes">""", unsafe_allow_html=True)
st.markdown("""<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">""", unsafe_allow_html=True)


def _init_session_state():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if "page" not in st.session_state:
        st.session_state["page"] = "Dashboard"
    if "refresh_data" not in st.session_state:
        st.session_state["refresh_data"] = False
    if "demo_mode" not in st.session_state:
        st.session_state["demo_mode"] = False
    if "loading" not in st.session_state:
        st.session_state["loading"] = False
    if "onboarding_dismissed" not in st.session_state:
        st.session_state["onboarding_dismissed"] = False
    if "_silent_refresh" not in st.session_state:
        st.session_state["_silent_refresh"] = False
    if "data_source" not in st.session_state:
        st.session_state["data_source"] = "garmin"
    if "dark_mode" not in st.session_state:
        st.session_state["dark_mode"] = False


_CHART_LIGHT = dict(CHART_COLORS)

def _swap_palette(dark: bool):
    src = COLORS_DARK if dark else COLORS_LIGHT
    COLORS.clear()
    COLORS.update(src)
    cs = CHART_COLORS_DARK if dark else _CHART_LIGHT
    CHART_COLORS.clear()
    CHART_COLORS.update(cs)


def _inject_js():
    is_dark = st.session_state.get("dark_mode", False)
    st.markdown(f"""
<script>
(function() {{
    document.documentElement.lang = 'en';

    const key = 'vitalis_dark';
    const saved = localStorage.getItem(key);
    if (saved === null) {{
        localStorage.setItem(key, String({str(is_dark).lower()}));
    }}

    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function(e) {{
        localStorage.setItem(key, String(e.matches));
    }});
}})();
</script>
""", unsafe_allow_html=True)


def _css():
    dark = st.session_state.get("dark_mode", False)
    c = COLORS_DARK if dark else COLORS_LIGHT
    td = c["text_dark"]
    tp = c["text_primary"]
    tm = c["text_muted"]
    tl = c["text_light"]
    bd = c["border"]
    bl = c["border_light"]
    pr = c["primary"]
    gr = c["green"]
    te = c["teal"]

    card_bg = "rgba(30,41,59,0.85)" if dark else "rgba(255,255,255,0.85)"
    card_border = "rgba(255,255,255,0.08)" if dark else "rgba(255,255,255,0.5)"
    card_border_style = "1px solid rgba(255,255,255,0.6)" if not dark else "1px solid rgba(255,255,255,0.08)"
    card_shadow = (
        "-8px -8px 25px rgba(255,255,255,0.7), 8px 8px 25px rgba(6,145,178,0.08)"
        if not dark else
        "0 4px 24px rgba(0,0,0,0.12), 0 1px 3px rgba(0,0,0,0.08)"
    )
    card_shadow_hover = (
        "-10px -10px 30px rgba(255,255,255,0.8), 10px 10px 30px rgba(6,145,178,0.12)"
        if not dark else
        "0 8px 32px rgba(0,0,0,0.18), 0 2px 6px rgba(0,0,0,0.1)"
    )
    nav_bg = "#0F172A" if dark else "rgba(255,255,255,0.75)"
    nav_text = tm
    nav_text_active = "#FFFFFF"

    return f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600;700&display=swap');

    * {{ font-family: 'Figtree', -apple-system, BlinkMacSystemFont, sans-serif !important; }}

    .stApp {{
        background: {c["bg_page"]};
    }}

    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(12px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}

    @keyframes fadeOut {{
        from {{ opacity: 1; }}
        to {{ opacity: 0; pointer-events: none; }}
    }}

    @keyframes shimmer {{
        0% {{ background-position: -200% 0; }}
        100% {{ background-position: 200% 0; }}
    }}

    @keyframes countIn {{
        from {{ opacity: 0; transform: translateY(4px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}

    @keyframes slideIn {{
        from {{ opacity: 0; transform: translateX(-6px); }}
        to {{ opacity: 1; transform: translateX(0); }}
    }}

    @keyframes pulseGlow {{
        0%, 100% {{ box-shadow: 0 4px 16px rgba(8,145,178,0.3); }}
        50% {{ box-shadow: 0 4px 24px rgba(8,145,178,0.5); }}
    }}

    @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }}
    }}

    /* ===== MAIN CONTAINER ===== */
    .block-container {{
        padding: 1.25rem 2rem !important;
        max-width: 1400px;
    }}

    /* ===== SIDEBAR ===== */
    section[data-testid="stSidebar"] > div:first-child {{
        background: {nav_bg};
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-right: 1px solid {card_border};
        padding: 1.25rem 0.75rem;
    }}

    /* Sidebar Logo */
    .sidebar-logo {{
        text-align: center; padding: 0.5rem 0 1rem;
        animation: fadeInUp 0.5s ease-out;
    }}
    .sidebar-logo-icon {{
        width: 44px; height: 44px; border-radius: 14px;
        background: linear-gradient(135deg, {pr}, {gr});
        display: flex; align-items: center; justify-content: center;
        margin: 0 auto 0.5rem;
        box-shadow: 0 4px 16px rgba(8,145,178,0.3);
        animation: pulseGlow 3s ease-in-out infinite;
    }}
    .sidebar-logo-icon span {{ color: white; font-size: 1.2rem; font-weight: 700; }}
    .sidebar-logo-title {{
        font-size: 0.9rem; font-weight: 700;
        background: linear-gradient(135deg, {c['text_dark']}, {c['text_primary']});
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
    }}
    .sidebar-logo-sub {{
        font-size: 0.7rem; color: {tm};
        margin-top: 0.15rem;
    }}

    .sidebar-divider {{
        margin: 0.5rem 0 0.75rem;
        border: none; height: 1px;
        background: linear-gradient(to right, transparent, {bd}, transparent);
    }}

    /* Sidebar Nav Items — stagger via container nth-child */
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(3) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.05s;
    }}
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(4) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.1s;
    }}
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(5) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.15s;
    }}
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(6) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.2s;
    }}
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(7) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.25s;
    }}
    section[data-testid="stSidebar"] > div:first-child > div:nth-child(8) {{
        animation: slideIn 0.4s ease-out both; animation-delay: 0.3s;
    }}

    section[data-testid="stSidebar"] .stButton button {{
        text-align: left !important;
        padding: 0.65rem 0.75rem !important;
        border-radius: 12px !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        border: 1px solid transparent !important;
        margin-bottom: 0.2rem !important;
        transition: all 0.2s cubic-bezier(0.22,1,0.36,1);
        position: relative;
    }}
    section[data-testid="stSidebar"] .stButton button:not([kind="primary"]) {{
        background: transparent !important;
        color: {nav_text} !important;
    }}
    section[data-testid="stSidebar"] .stButton button:not([kind="primary"]):hover {{
        background: rgba(255,255,255,0.06) !important;
        border-color: rgba(255,255,255,0.08) !important;
        color: {pr} !important;
        transform: translateX(3px);
    }}
    section[data-testid="stSidebar"] .stButton button[kind="primary"] {{
        background: linear-gradient(135deg, {pr}, {c["primary_dark"]}) !important;
        color: {nav_text_active} !important;
        border-color: transparent !important;
        box-shadow: 0 4px 16px rgba(8,145,178,0.25) !important;
    }}
    section[data-testid="stSidebar"] .stButton button[kind="primary"]:hover {{
        box-shadow: 0 6px 20px rgba(8,145,178,0.35) !important;
        transform: translateX(3px);
    }}

    .st-emotion-cache-1wmy9hl {{ display: none !important; }}

    :focus-visible {{
        outline: 2px solid {pr} !important;
        outline-offset: 2px !important;
        border-radius: 4px;
    }}

    /* ===== SIDEBAR FOOTER ===== */
    .sidebar-footer {{
        margin-top: auto; padding-top: 0.75rem;
        animation: fadeInUp 0.4s ease-out 0.4s both;
    }}

    /* Dark Mode Toggle - iOS Style */
    .toggle-switch {{
        display: flex; align-items: center; justify-content: space-between;
        padding: 0.5rem 0.65rem; margin-top: 0.25rem; border-radius: 12px;
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.06);
        cursor: pointer; transition: all 0.2s ease;
        user-select: none;
    }}
    .toggle-switch:hover {{
        background: rgba(255,255,255,0.08);
        border-color: rgba(255,255,255,0.1);
    }}
    .toggle-switch-label {{
        display: flex; align-items: center; gap: 0.5rem;
        font-size: 0.8rem; color: {tm}; font-weight: 500;
    }}
    .toggle-switch-track {{
        width: 40px; height: 22px; border-radius: 99px;
        background: rgba(255,255,255,0.15);
        position: relative; transition: all 0.3s cubic-bezier(0.22,1,0.36,1);
        flex-shrink: 0;
    }}
    .toggle-switch-track.active {{
        background: {pr};
        box-shadow: 0 0 12px rgba(8,145,178,0.4);
    }}
    .toggle-switch-knob {{
        width: 18px; height: 18px; border-radius: 50%;
        background: white; position: absolute; top: 2px; left: 2px;
        transition: all 0.3s cubic-bezier(0.22,1,0.36,1);
        box-shadow: 0 1px 4px rgba(0,0,0,0.2);
    }}
    .toggle-switch-track.active .toggle-switch-knob {{
        left: 20px;
    }}

    .sidebar-data-status {{
        font-size: 0.7rem; color: {tl};
        text-align: center; padding: 0.5rem; margin-top: 0.25rem;
    }}

    /* Hidden dark toggle button (click target for switch) */
    button[key="dark_toggle"] {{
        position: absolute !important; width: 1px !important; height: 1px !important;
        padding: 0 !important; margin: -1px !important; overflow: hidden !important;
        clip: rect(0,0,0,0) !important; border: 0 !important;
    }}

    /* ===== BUTTONS ===== */
    .stButton > button {{
        border-radius: 10px !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        padding: 0.4rem 1rem !important;
        transition: all 0.2s ease;
        border: 1px solid {bd} !important;
        cursor: pointer !important;
        background: {card_bg} !important;
        color: {tp} !important;
    }}
    .stButton > button[kind="primary"] {{
        background: {gr} !important;
        color: white !important;
        border: none !important;
        box-shadow: 0 4px 16px rgba(5,150,105,0.25) !important;
    }}
    .stButton > button[kind="primary"]:hover {{
        background: #047857 !important;
        transform: translateY(-1px);
        box-shadow: 0 6px 20px rgba(5,150,105,0.35) !important;
    }}

    /* ===== INPUTS ===== */
    .stTextInput input, .stSelectbox div, .stSlider div {{
        border-radius: 10px !important;
        border-color: {bd} !important;
        font-size: 0.85rem !important;
        transition: all 0.2s ease;
        background: {card_bg} !important;
        color: {td} !important;
    }}
    .stTextInput input:focus {{
        border-color: {pr} !important;
        box-shadow: 0 0 0 3px rgba(8,145,178,0.15) !important;
    }}

    /* ===== CARDS ===== */
    .card, .card-flat {{
        background: {card_bg};
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-radius: 24px;
        padding: 1.25rem;
        border: {card_border_style};
        box-shadow: {card_shadow};
        margin-bottom: 1rem;
        animation: fadeInUp 0.35s ease-out;
        transition: transform 0.2s cubic-bezier(0.22,1,0.36,1),
                    box-shadow 0.2s cubic-bezier(0.22,1,0.36,1);
    }}
    .card:hover, .card-flat:hover {{
        transform: translateY(-2px);
        box-shadow: {card_shadow_hover};
    }}

    /* ===== COMPONENT LIBRARY ===== */

    /* Badges */
    .badge {{
        display: inline-flex; align-items: center;
        font-size: 0.65rem; font-weight: 600; text-transform: uppercase;
        letter-spacing: 0.04em; padding: 0.15rem 0.5rem;
        border-radius: 999px; white-space: nowrap;
    }}
    .badge--primary {{ background: {c["primary_light"]}; color: {c["primary_dark"]}; }}
    .badge--teal {{ background: {c["teal_light"]}; color: {te}; }}
    .badge--coral {{ background: {c["coral_light"]}; color: {c["coral"]}; }}
    .badge--orange {{ background: {c["orange_light"]}; color: {c["orange"]}; }}
    .badge--green {{ background: {c["green_light"]}; color: {c["green"]}; }}
    .badge--lavender {{ background: {c["lavender_light"]}; color: {c["lavender"]}; }}

    /* Metric Tile */
    .metric-tile {{ text-align: center; padding: 1rem; }}
    .metric-label {{
        font-size: 0.65rem; font-weight: 600; text-transform: uppercase;
        letter-spacing: 0.06em; color: {tm}; margin-bottom: 0.2rem;
    }}
    .metric-value {{
        font-size: 1.5rem; font-weight: 700; color: {td};
        line-height: 1.2; animation: countIn 0.4s ease-out;
    }}
    .metric-unit {{ font-size: 0.7rem; color: {tl}; }}
    .metric-trend {{ font-size: 0.7rem; font-weight: 600; display: inline-flex; align-items: center; gap: 0.15rem; }}

    /* Progress Bar */
    .progress-track {{
        height: 6px; background: {bl}; border-radius: 99px; overflow: hidden;
    }}
    .progress-fill {{
        height: 100%; border-radius: 99px;
        background: linear-gradient(90deg, {pr}, {te});
        transition: width 0.6s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    /* Section Header */
    .section-header {{
        display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.75rem;
    }}
    .section-header h2 {{
        font-size: 1rem; font-weight: 600; color: {td}; margin: 0; white-space: nowrap;
    }}
    .section-header .divider {{
        flex: 1; height: 1px;
        background: linear-gradient(to right, {bd}, transparent);
    }}

    /* Donut Wrapper */
    .donut-wrapper {{ display: flex; align-items: center; gap: 1.25rem; }}
    .donut-chart {{ flex: 0 0 auto; width: 140px; }}
    .donut-legend {{ flex: 1; }}
    .donut-legend-item {{
        display: flex; align-items: center; justify-content: space-between;
        padding: 0.2rem 0;
    }}
    .donut-legend-dot {{ width: 8px; height: 8px; border-radius: 3px; margin-right: 0.35rem; display: inline-block; }}
    .donut-legend-label {{ font-size: 0.75rem; color: {tm}; }}
    .donut-legend-value {{ font-size: 0.75rem; font-weight: 600; color: {td}; }}

    /* Period Selector */
    .period-group {{
        display: inline-flex; gap: 2px;
        background: {c["bg_card_alt"]}; border-radius: 10px; padding: 3px;
    }}
    .period-btn {{
        padding: 0.3rem 0.75rem; border-radius: 7px;
        font-size: 0.8rem; font-weight: 500; color: {tm};
        background: transparent; border: none; cursor: pointer;
        transition: all 0.2s;
    }}
    .period-btn.active {{
        background: {pr}; color: white;
        box-shadow: 0 2px 8px rgba(8,145,178,0.2);
    }}

    /* Skeleton Loading */
    .skeleton {{
        background: linear-gradient(90deg,
            {bl} 25%,
            {bd} 50%,
            {bl} 75%
        );
        background-size: 200% 100%;
        animation: shimmer 1.5s ease-in-out infinite;
        border-radius: 8px;
    }}
    .skeleton-chart {{ height: 200px; width: 100%; }}
    .skeleton-metric {{ height: 36px; width: 60%; margin: 0 auto; }}
    .skeleton-label {{ height: 12px; width: 40%; margin: 0 auto 8px; }}
    .skeleton-bars {{ height: 6px; width: 100%; margin-bottom: 6px; }}
    .skeleton-card {{
        background: {card_bg}; border-radius: 16px; padding: 1.25rem;
        border: 1px solid {card_border}; margin-bottom: 1rem;
    }}

    /* Empty States */
    .empty-state {{ text-align: center; padding: 2rem 1rem; }}
    .empty-state-icon {{ font-size: 2.5rem; opacity: 0.3; margin-bottom: 0.75rem; }}
    .empty-state-title {{ font-size: 1rem; font-weight: 600; color: {tm}; }}
    .empty-state-text {{ font-size: 0.85rem; color: {tl}; margin-top: 0.25rem; }}

    /* Loading Screen */
    .loading-overlay {{
        position: fixed; inset: 0; z-index: 9999;
        background: {c["bg_page"]};
        display: flex; flex-direction: column;
        align-items: center; justify-content: center;
    }}
    .loading-overlay.hide {{ animation: fadeOut 0.3s 0.5s both; }}
    .loading-logo {{
        width: 56px; height: 56px; border-radius: 14px;
        background: linear-gradient(135deg, {pr}, {gr});
        display: flex; align-items: center; justify-content: center;
        animation: fadeInUp 0.5s ease-out;
        box-shadow: 0 4px 20px rgba(8,145,178,0.3);
    }}
    .loading-logo span {{ color: white; font-size: 1.5rem; font-weight: 700; }}
    .loading-text {{ margin-top: 1rem; font-size: 0.85rem; color: {tm}; animation: fadeInUp 0.5s ease-out 0.2s both; }}
    .loading-dots::after {{
        content: ''; animation: dots 1.5s steps(4, end) infinite;
    }}
    @keyframes dots {{
        0% {{ content: ''; }}
        25% {{ content: '.'; }}
        50% {{ content: '..'; }}
        75% {{ content: '...'; }}
        100% {{ content: ''; }}
    }}

    /* Onboarding Tooltip */
    .onboarding-tip {{
        position: relative;
        background: linear-gradient(135deg, {pr}, {c["primary_dark"]});
        color: white; padding: 0.6rem 1rem;
        border-radius: 12px; font-size: 0.8rem;
        margin-bottom: 1rem;
        display: flex; align-items: center; gap: 0.5rem;
        animation: fadeInUp 0.3s ease-out;
        box-shadow: 0 4px 16px rgba(8,145,178,0.2);
    }}
    .onboarding-tip button {{
        margin-left: auto; background: rgba(255,255,255,0.2);
        border: none; color: white; font-size: 0.9rem; font-weight: 600;
        width: 22px; height: 22px; border-radius: 50%;
        cursor: pointer; display: flex; align-items: center; justify-content: center;
        padding: 0; line-height: 1; transition: background 0.2s;
    }}
    .onboarding-tip button:hover {{ background: rgba(255,255,255,0.35); }}

    /* ===== PERIOD BUTTONS ===== */
    .stButton button[key^="period_"] {{
        background: transparent !important;
        border: none !important;
        color: {tm} !important;
        font-weight: 400 !important;
        font-size: 0.85rem !important;
        padding: 0.25rem 0.5rem !important;
        box-shadow: none !important;
        border-radius: 8px !important;
    }}
    .stButton button[key^="period_"]:hover {{
        color: {pr} !important;
        background: rgba(8,145,178,0.08) !important;
        border: none !important;
    }}
    .stButton button[key^="period_"][kind="primary"] {{
        color: white !important;
        background: {pr} !important;
        font-weight: 600 !important;
    }}
    .stButton button[key^="period_"][kind="primary"]:hover {{
        color: white !important;
        background: {c["primary_dark"]} !important;
    }}

    /* ===== TABS ===== */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0;
        background: {card_bg};
        backdrop-filter: blur(12px);
        border-radius: 12px;
        padding: 4px;
        margin-bottom: 1.5rem;
        border: 1px solid {card_border};
        box-shadow: 0 2px 12px rgba(0,0,0,{0.04 if not dark else 0.08});
        width: fit-content;
    }}
    .stTabs [data-baseweb="tab"] {{
        font-size: 0.85rem;
        font-weight: 500;
        padding: 0.4rem 1rem;
        color: {tm};
        border-radius: 8px;
        cursor: pointer !important;
    }}
    .stTabs [aria-selected="true"] {{
        color: white !important;
        background: {pr} !important;
        border-bottom: none !important;
    }}

    .stAlert {{ border-radius: 12px; font-size: 0.85rem; }}

    hr {{ margin: 1rem 0 !important; border-color: {bd} !important; opacity: 0.4; }}

    .stDataFrame {{ border-radius: 12px; overflow: hidden; border: 1px solid {bd}; }}

    [data-testid="stVerticalBlock"] > [style*="flex"] > [data-testid="column"] {{ gap: 1rem; }}



    /* ===== BOTTOM NAV ===== */
    .bottom-nav-wrapper {{ display: none; }}

    @media (max-width: 600px) {{
        .block-container {{ padding: 0.75rem 0.75rem 5rem !important; }}
        [data-testid="stAppViewContainer"] > .main {{ margin: 0.25rem !important; border-radius: 12px !important; }}
        section[data-testid="stSidebar"] {{ width: 100% !important; }}
        section[data-testid="stSidebar"] > div:first-child {{ padding-bottom: 5rem !important; }}
        .card, .card-flat {{ padding: 0.85rem !important; }}
        h1 {{ font-size: 1.2rem !important; }}
        h2 {{ font-size: 1rem !important; }}
        [data-testid="column"] {{ flex: 1 1 100% !important; min-width: 100% !important; }}
        .stTabs [data-baseweb="tab-list"] {{ width: 100% !important; }}
        .stTabs [data-baseweb="tab"] {{ font-size: 0.75rem !important; padding: 0.3rem 0.6rem !important; }}

        .bottom-nav-wrapper {{
            display: block; position: fixed; bottom: 0; left: 0; right: 0;
            z-index: 999; background: {nav_bg};
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-top: 1px solid {card_border};
            padding: 0.35rem 0 env(safe-area-inset-bottom, 0.35rem) 0;
        }}
        .bottom-nav-inner {{ display: flex; justify-content: space-around; align-items: flex-end; }}
        .bottom-nav-item {{
            display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.1rem;
            padding: 0.5rem 0.35rem; min-height: 48px; border: none; background: transparent;
            cursor: pointer; color: {nav_text}; font-size: 0.55rem; font-weight: 500;
            transition: all 0.15s ease; min-width: 0; flex: 1; text-align: center; border-radius: 8px;
            -webkit-tap-highlight-color: transparent;
        }}
        .bottom-nav-item.active {{ color: {pr}; }}
        .bottom-nav-item svg {{ width: 20px; height: 20px; }}
    }}

    @media (min-width: 481px) and (max-width: 768px) {{
        .block-container {{ padding: 1rem !important; }}
        [data-testid="stAppViewContainer"] > .main {{ margin: 0.5rem !important; }}
        .card, .card-flat {{ padding: 1rem !important; }}
        [data-testid="column"] {{ flex: 1 1 50% !important; }}
        h1 {{ font-size: 1.35rem !important; }}
    }}
    @media (min-width: 769px) and (max-width: 1024px) {{
        [data-testid="column"] {{ flex: 1 1 50% !important; }}
    }}
</style>
"""


def render_sidebar(email, demo_mode):
    dark = st.session_state.get("dark_mode", False)
    c = COLORS_DARK if dark else COLORS_LIGHT
    is_dark = st.session_state.get("dark_mode", False)
    source = st.session_state.get("data_source", "garmin")
    source_labels = {"garmin": "Garmin Connect", "oura": "Oura Ring", "whoop": "Whoop Band"}

    pages = ["Dashboard", "Sleep", "HRV & Stress", "Trends", "Predictions", "Profile"]
    nav_icons_svg = [
        f"<svg role='img' aria-label='Dashboard' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='3' width='7' height='7'/><rect x='14' y='3' width='7' height='7'/><rect x='3' y='14' width='7' height='7'/><rect x='14' y='14' width='7' height='7'/></svg>",
        f"<svg role='img' aria-label='Sleep' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/><path d='M23 21v-2a4 4 0 0 0-3-3.87'/><path d='M16 3.13a4 4 0 0 1 0 7.75'/></svg>",
        f"<svg role='img' aria-label='HRV' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z'/></svg>",
        f"<svg role='img' aria-label='Trends' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='22 12 18 12 15 21 9 3 6 12 2 12'/></svg>",
        f"<svg role='img' aria-label='Predictions' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M12 20h9'/><path d='M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z'/></svg>",
        f"<svg role='img' aria-label='Profile' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='3'/><path d='M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z'/></svg>",
    ]

    st.markdown(f"""
    <div class="sidebar-logo">
        <div class="sidebar-logo-icon"><span>V</span></div>
        <div class="sidebar-logo-title">Vitalis</div>
        <div class="sidebar-logo-sub">
            {email.split('@')[0] if email else 'User'}
            {' • Demo' if demo_mode else ''}
        </div>
    </div>
    <hr class="sidebar-divider">
    """, unsafe_allow_html=True)

    for page, icon_svg in zip(pages, nav_icons_svg):
        selected = st.session_state["page"] == page
        kind = "primary" if selected else "secondary"
        if st.button(page, key=f"nav_{page}", use_container_width=True, type=kind):
            st.session_state["page"] = page
            st.rerun()

    st.markdown(f"""
    <div class="sidebar-footer">
        <div class="toggle-switch" onclick="
            window.parent.document.querySelector('[data-testid=\\'stSidebar\\'] button:last-child').click()
        " role="button" tabindex="0" aria-label="Toggle {'dark' if not is_dark else 'light'} mode">
            <span class="toggle-switch-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    {('<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>') if not is_dark else ('<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>')}
                </svg>
                {'Dark Mode' if not is_dark else 'Light Mode'}
            </span>
            <div class="toggle-switch-track{' active' if is_dark else ''}">
                <div class="toggle-switch-knob"></div>
            </div>
        </div>
        <div class="sidebar-data-status">Data from {source_labels.get(source, "Garmin Connect")}</div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Toggle Dark Mode", key="dark_toggle", help=None):
        st.session_state["dark_mode"] = not is_dark
        st.rerun()


def _render_bottom_nav():
    dark = st.session_state.get("dark_mode", False)
    c = COLORS_DARK if dark else COLORS_LIGHT
    pages = ["Dashboard", "Sleep", "HRV & Stress", "Trends", "Predictions", "Profile"]
    icons_svg = [
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='3' width='7' height='7'/><rect x='14' y='3' width='7' height='7'/><rect x='3' y='14' width='7' height='7'/><rect x='14' y='14' width='7' height='7'/></svg>",
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/><path d='M23 21v-2a4 4 0 0 0-3-3.87'/><path d='M16 3.13a4 4 0 0 1 0 7.75'/></svg>",
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z'/></svg>",
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='22 12 18 12 15 21 9 3 6 12 2 12'/></svg>",
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M12 20h9'/><path d='M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z'/></svg>",
        "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='3'/><path d='M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z'/></svg>",
    ]

    current = st.session_state.get("page", "Dashboard")
    items_html = ""
    for i, (pg, ico) in enumerate(zip(pages, icons_svg)):
        active = pg == current
        items_html += f"""
        <button class="bottom-nav-item{' active' if active else ''}" onclick="
            var btns = window.parent.document.querySelectorAll('[data-testid=\\'stSidebar\\'] button');
            btns[{i}].click();
        " aria-label="{pg}" role="tab" aria-selected="{'true' if active else 'false'}">
            {ico}
            <span>{pg}</span>
        </button>"""

    st.markdown(f"""
    <div class="bottom-nav-wrapper">
        <nav class="bottom-nav-inner" role="tablist" aria-label="Navigation">
            {items_html}
        </nav>
    </div>
    """, unsafe_allow_html=True)


def _render_loading_screen():
    c = COLORS_DARK if st.session_state.get("dark_mode") else COLORS_LIGHT
    hide = "" if st.session_state.get("loading") else " hide"
    if not st.session_state.get("loading"):
        return
    st.markdown(f"""
    <div class="loading-overlay{hide}">
        <div class="loading-logo"><span>V</span></div>
        <div class="loading-text">Setting up your dashboard<span class="loading-dots"></span></div>
    </div>
    """, unsafe_allow_html=True)


def _render_onboarding_tip():
    if st.session_state.get("onboarding_dismissed"):
        return
    st.markdown(f"""
    <div class="onboarding-tip" role="alert">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
        Your metrics update when you sync your Garmin device
    </div>
    """, unsafe_allow_html=True)
    if st.button("Dismiss", key="dismiss_onboarding"):
        st.session_state["onboarding_dismissed"] = True
        st.rerun()


def main():
    print("DEBUG main() called", flush=True)
    _init_session_state()
    init_db()

    _swap_palette(st.session_state.get("dark_mode", False))
    _inject_js()

    st.markdown(_css(), unsafe_allow_html=True)

    if not st.session_state["authenticated"]:
        render_login()
        return

    user_id = st.session_state.get("user_id")
    email = st.session_state.get("garmin_email")
    demo_mode = st.session_state.get("demo_mode", False)

    if st.session_state.get("refresh_data"):
        silent = st.session_state.pop("_silent_refresh", False)
        if demo_mode:
            st.session_state["cached_data"] = generate_demo_data(60)
            if not silent:
                st.success("Demo data refreshed!")
        else:
            source = st.session_state.get("data_source", "garmin")
            source_label = {"garmin": "Garmin", "oura": "Oura", "whoop": "Whoop"}.get(source, "Garmin")
            with st.spinner(f"Fetching data from {source_label}..."):
                try:
                    session = get_session()
                    user = session.query(User).filter(User.id == user_id).first()
                    session.close()
                    if user:
                        if source == "oura":
                            credential = user.oura_token
                        elif source == "whoop":
                            credential = decrypt_password(user.whoop_password_encrypted)
                        else:
                            credential = decrypt_password(user.garmin_password_encrypted)
                        result = fetch_and_store_all(user, credential,
                                                      st.session_state.get("garmin_days_back", 14))
                        st.session_state["debug_log"] = result.pop("debug_log", [])
                        st.session_state["cached_data"] = result
                        if not silent:
                            st.success("Data refreshed successfully!")
                except Exception as e:
                    st.error(f"Failed to fetch data: {e}")
        st.session_state["refresh_data"] = False

    data = st.session_state.get("cached_data", {})

    with st.sidebar:
        render_sidebar(email, demo_mode)

    _render_bottom_nav()
    _render_onboarding_tip()

    page = st.session_state["page"]
    if page == "Dashboard":
        render_dashboard(data)
    elif page == "Sleep":
        render_sleep(data)
    elif page == "HRV & Stress":
        render_hrv_stress(data)
    elif page == "Trends":
        render_trends(data)
    elif page == "Predictions":
        render_predictions(data)
    elif page == "Profile":
        render_profile(data)


if __name__ == "__main__":
    main()
