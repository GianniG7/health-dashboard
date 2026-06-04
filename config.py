import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data_storage"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "health_app.db"
ENCRYPTION_KEY_FILE = DATA_DIR / ".encryption_key"

GARMIN_EMAIL = os.getenv("GARMIN_EMAIL", "")
GARMIN_PASSWORD = os.getenv("GARMIN_PASSWORD", "")

OURA_TOKEN = os.getenv("OURA_TOKEN", "")

WHOOP_EMAIL = os.getenv("WHOOP_EMAIL", "")
WHOOP_PASSWORD = os.getenv("WHOOP_PASSWORD", "")
WHOOP_CLIENT_ID = os.getenv("WHOOP_CLIENT_ID", "")
WHOOP_CLIENT_SECRET = os.getenv("WHOOP_CLIENT_SECRET", "")

FONT_FAMILY = "Figtree, -apple-system, BlinkMacSystemFont, sans-serif"

COLORS_LIGHT = {
    "primary": "#0891B2",
    "primary_light": "#CFFAFE",
    "primary_dark": "#066E8A",
    "secondary": "#22D3EE",
    "teal": "#0F766E",
    "teal_light": "#CCFBF1",
    "coral": "#F43F5E",
    "coral_light": "#FFE4E6",
    "lavender": "#8B5CF6",
    "lavender_light": "#EDE9FE",
    "green": "#059669",
    "green_light": "#D1FAE5",
    "orange": "#F59E0B",
    "orange_light": "#FEF3C7",
    "dark_blue": "#164E63",
    "sleep_light": "#67E8F9",
    "sleep_deep": "#0C4A6E",
    "sleep_rem": "#8B5CF6",
    "sleep_awake": "#F59E0B",
    "bg_page": "#ECFEFF",
    "bg_app": "#F0F9FF",
    "bg_card": "#FFFFFF",
    "bg_card_alt": "#F0FDFA",
    "text_dark": "#164E63",
    "text_primary": "#155E75",
    "text_muted": "#64748B",
    "text_light": "#94A3B8",
    "border": "#E2E8F0",
    "border_light": "#F1F5F9",
    "accent": "#F59E0B",
    "purple_gradient_start": "#0891B2",
    "purple_gradient_end": "#059669",
}

COLORS = dict(COLORS_LIGHT)

COLORS_DARK = {
    "primary": "#22D3EE",
    "primary_light": "#155E75",
    "primary_dark": "#67E8F9",
    "secondary": "#2DD4BF",
    "teal": "#2DD4BF",
    "teal_light": "#134E4A",
    "coral": "#FB7185",
    "coral_light": "#4C1D2A",
    "lavender": "#A78BFA",
    "lavender_light": "#2E1065",
    "green": "#34D399",
    "green_light": "#064E3B",
    "orange": "#FBBF24",
    "orange_light": "#451A03",
    "dark_blue": "#BAE6FD",
    "sleep_light": "#22D3EE",
    "sleep_deep": "#BAE6FD",
    "sleep_rem": "#A78BFA",
    "sleep_awake": "#FBBF24",
    "bg_page": "#0B1120",
    "bg_app": "#0F172A",
    "bg_card": "#1E293B",
    "bg_card_alt": "#1E293B",
    "text_dark": "#F1F5F9",
    "text_primary": "#CBD5E1",
    "text_muted": "#94A3B8",
    "text_light": "#64748B",
    "border": "#334155",
    "border_light": "#1E293B",
    "accent": "#FBBF24",
    "purple_gradient_start": "#0891B2",
    "purple_gradient_end": "#059669",
}

CHART_COLORS = {
    "primary": "#0891B2",
    "secondary": "#8B5CF6",
    "teal": "#14B8A6",
    "coral": "#F43F5E",
    "lavender": "#8B5CF6",
    "green": "#059669",
    "orange": "#F59E0B",
    "dark_blue": "#164E63",
    "yellow": "#FBBF24",
    "pink": "#F43F5E",
    "sleep_light": "#67E8F9",
    "sleep_deep": "#164E63",
    "sleep_rem": "#8B5CF6",
    "sleep_awake": "#F59E0B",
    "fill_primary": "rgba(8, 145, 178, 0.12)",
    "fill_teal": "rgba(20, 184, 166, 0.12)",
    "fill_coral": "rgba(244, 63, 94, 0.10)",
    "fill_lavender": "rgba(139, 92, 246, 0.10)",
    "fill_orange": "rgba(245, 158, 11, 0.10)",
}

CHART_COLORS_LIGHT = dict(CHART_COLORS)

CHART_COLORS_DARK = {
    "primary": "#22D3EE",
    "secondary": "#A78BFA",
    "teal": "#2DD4BF",
    "coral": "#FB7185",
    "lavender": "#A78BFA",
    "green": "#34D399",
    "orange": "#FBBF24",
    "dark_blue": "#BAE6FD",
    "yellow": "#FBBF24",
    "pink": "#FB7185",
    "sleep_light": "#22D3EE",
    "sleep_deep": "#BAE6FD",
    "sleep_rem": "#A78BFA",
    "sleep_awake": "#FBBF24",
    "fill_primary": "rgba(34, 211, 238, 0.15)",
    "fill_teal": "rgba(45, 212, 191, 0.15)",
    "fill_coral": "rgba(251, 113, 133, 0.12)",
    "fill_lavender": "rgba(167, 139, 250, 0.12)",
    "fill_orange": "rgba(251, 191, 36, 0.12)",
}

PLOTLY_TEMPLATE = {
    "layout": {
        "font": {"family": "Figtree, -apple-system, BlinkMacSystemFont, sans-serif", "size": 12, "color": "#155E75"},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "hovermode": "x unified",
        "hoverlabel": {
            "bgcolor": "#FFFFFF",
            "bordercolor": "#CBD5E1",
            "font": {"size": 12, "color": "#164E63", "family": "Figtree, sans-serif"},
        },
        "xaxis": {
            "showgrid": False,
            "showline": False,
            "zeroline": False,
            "tickfont": {"size": 10, "color": "#94A3B8"},
            "title": {"standoff": 10, "font": {"size": 11, "color": "#94A3B8"}},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": "#F1F5F9",
            "gridwidth": 1,
            "zeroline": False,
            "tickfont": {"size": 10, "color": "#94A3B8"},
            "title": {"standoff": 10, "font": {"size": 11, "color": "#94A3B8"}},
        },
        "legend": {
            "orientation": "h",
            "y": -0.3,
            "x": 0.5,
            "xanchor": "center",
            "font": {"size": 11, "color": "#64748B"},
        },
        "dragmode": False,
        "margin": {"l": 40, "r": 20, "t": 20, "b": 50},
    }
}
