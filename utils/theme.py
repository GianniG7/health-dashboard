import plotly.graph_objects as go
from config import PLOTLY_TEMPLATE, COLORS_DARK


def apply_theme(fig: go.Figure, dark: bool = False) -> go.Figure:
    fig.update_layout(**PLOTLY_TEMPLATE["layout"])
    if dark:
        tc = COLORS_DARK
        fig.update_layout(
            font=dict(color=tc["text_primary"]),
            xaxis=dict(
                gridcolor=tc["border"],
                tickfont=dict(color=tc["text_muted"]),
                title=dict(font=dict(color=tc["text_muted"])),
            ),
            yaxis=dict(
                gridcolor=tc["border"],
                tickfont=dict(color=tc["text_muted"]),
                title=dict(font=dict(color=tc["text_muted"])),
            ),
            hoverlabel=dict(
                bgcolor=tc["bg_card"],
                bordercolor=tc["border"],
                font=dict(color=tc["text_dark"]),
            ),
            legend=dict(font=dict(color=tc["text_muted"])),
        )
    return fig
