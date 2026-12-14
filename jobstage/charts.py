"""Plotly chart builders with a consistent dark/teal theme."""

import plotly.express as px

from .config import PALETTE


def _style(fig, height=340):
    fig.update_layout(
        height=height,
        margin=dict(t=14, b=6, l=6, r=6),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c7d2e3", family="Inter"),
        xaxis=dict(gridcolor="#1a2740", zeroline=False),
        yaxis=dict(gridcolor="#1a2740", zeroline=False),
        colorway=PALETTE,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def bar(df, x, y, color=None, horizontal=False, height=340, text=None):
    if horizontal:
        fig = px.bar(df, x=y, y=x, orientation="h", color=color, text=text,
                     color_discrete_sequence=PALETTE)
    else:
        fig = px.bar(df, x=x, y=y, color=color, text=text,
                     color_discrete_sequence=PALETTE)
    fig.update_traces(textposition="outside", cliponaxis=False)
    return _style(fig, height)


def donut(df, names, values, height=340):
    fig = px.pie(df, names=names, values=values, hole=0.55,
                 color_discrete_sequence=PALETTE)
    fig.update_traces(textinfo="percent", textfont_size=12)
    return _style(fig, height)


def line(df, x, y, height=340):
    fig = px.line(df, x=x, y=y, markers=True, color_discrete_sequence=[PALETTE[0]])
    fig.update_traces(line=dict(width=3))
    fig.update_xaxes(type="category")
    return _style(fig, height)
