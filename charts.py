"""Gráficos Plotly da apresentação. Eixo e série dizem o que o número é."""

from __future__ import annotations

import plotly.graph_objects as go

NAVY = "#0B2E6B"
RED = "#E10600"
INK = "#1C2430"
MUTED = "#5C6B7A"
GRID = "#E6EAF1"
POSITIVE = "#0E7A45"
NEGATIVE = "#B42318"

LAYOUT = dict(
    font=dict(family="Arial, sans-serif", color=INK, size=13),
    paper_bgcolor="white",
    plot_bgcolor="white",
    margin=dict(l=12, r=16, t=40, b=16),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.0,
        x=0,
        xanchor="left",
        font=dict(size=12),
    ),
    separators=",.",
    hoverlabel=dict(font=dict(family="Arial, sans-serif")),
)


def _base(title: str, height: int = 460) -> dict:
    layout = dict(LAYOUT)
    layout["title"] = dict(
        text=title,
        x=0,
        y=1,
        xanchor="left",
        yanchor="bottom",
        pad=dict(b=46),
        font=dict(size=16, color=NAVY),
    )
    layout["height"] = height
    return layout


def _pct_axis(title: str) -> dict:
    return dict(
        title=title,
        tickformat=".0%",
        gridcolor=GRID,
        zerolinecolor=GRID,
        showline=False,
    )


def participacao_e_crescimento(labels, part25, part26, cresc, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_bar(
        name="Participação 2025",
        x=list(labels),
        y=list(part25),
        marker_color=NAVY,
        hovertemplate="%{x}<br>Participação 2025: %{y:.1%}<extra></extra>",
    )
    fig.add_bar(
        name="Participação 2026",
        x=list(labels),
        y=list(part26),
        marker_color=RED,
        hovertemplate="%{x}<br>Participação 2026: %{y:.1%}<extra></extra>",
    )
    fig.add_scatter(
        name="Crescimento 2026 vs 2025",
        x=list(labels),
        y=list(cresc),
        mode="lines+markers",
        marker=dict(size=9, color=INK),
        line=dict(color=INK, width=2),
        yaxis="y2",
        hovertemplate="%{x}<br>Crescimento 2026 vs 2025: %{y:.1%}<extra></extra>",
    )
    fig.update_layout(
        **_base(title),
        barmode="group",
        yaxis=_pct_axis("Participação do faturamento"),
        yaxis2=dict(
            title="Crescimento 2026 vs 2025",
            tickformat="+.0%",
            overlaying="y",
            side="right",
            showgrid=False,
            zeroline=False,
        ),
        bargap=0.28,
    )
    return fig


def faturamento_mensal(monthly, title: str, coluna: str) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(
        name="2025",
        x=monthly["mes"],
        y=monthly[f"{coluna}2025"] / 1e6,
        mode="lines+markers",
        line=dict(color=NAVY, width=2.5),
        hovertemplate="%{x} 2025: R$ %{y:.1f} mi<extra></extra>",
    )
    fig.add_scatter(
        name="2026",
        x=monthly["mes"],
        y=monthly[f"{coluna}2026"] / 1e6,
        mode="lines+markers",
        line=dict(color=RED, width=2.5),
        hovertemplate="%{x} 2026: R$ %{y:.1f} mi<extra></extra>",
    )
    fig.update_layout(
        **_base(title),
        yaxis=dict(title="Faturamento (R$ milhões)", gridcolor=GRID, showline=False),
        xaxis=dict(showline=False),
    )
    return fig


def crescimento_comparado(
    labels,
    serie_a,
    serie_b,
    nome_a: str,
    nome_b: str,
    title: str,
    eixo: str = "Crescimento do faturamento, 2026 vs 2025",
) -> go.Figure:
    fig = go.Figure()
    fig.add_bar(
        name=nome_a,
        x=list(labels),
        y=list(serie_a),
        marker_color=RED,
        hovertemplate="%{x}<br>" + nome_a + ": %{y:.1%}<extra></extra>",
    )
    fig.add_bar(
        name=nome_b,
        x=list(labels),
        y=list(serie_b),
        marker_color=NAVY,
        hovertemplate="%{x}<br>" + nome_b + ": %{y:.1%}<extra></extra>",
    )
    fig.update_layout(
        **_base(title),
        barmode="group",
        yaxis=_pct_axis(eixo),
    )
    return fig


def barras_horizontais(labels, values, title: str, eixo: str, hover: str, color: str = NAVY) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=list(values),
            y=list(labels),
            orientation="h",
            marker_color=color,
            hovertemplate=hover,
        )
    )
    fig.update_layout(
        **_base(title, height=460),
        yaxis=dict(autorange="reversed", showline=False),
        xaxis=dict(title=eixo, gridcolor=GRID, showline=False),
        showlegend=False,
    )
    return fig


def share_mensal(monthly) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(
        name="Share DC 2025",
        x=monthly["mes"],
        y=monthly["share2025"],
        mode="lines+markers",
        line=dict(color=NAVY, width=2.5),
        hovertemplate="%{x} 2025: %{y:.2%}<extra></extra>",
    )
    fig.add_scatter(
        name="Share DC 2026",
        x=monthly["mes"],
        y=monthly["share2026"],
        mode="lines+markers",
        line=dict(color=RED, width=2.5),
        hovertemplate="%{x} 2026: %{y:.2%}<extra></extra>",
    )
    fig.update_layout(
        **_base("Share de faturamento da Droga Clara no mercado"),
        yaxis=dict(title="Faturamento DC / faturamento do mercado", tickformat=".1%", gridcolor=GRID),
        xaxis=dict(showline=False),
    )
    return fig


def crescimento_mensal(monthly) -> go.Figure:
    colors_dc = [
        POSITIVE if v is not None and v == v and v >= 0 else NEGATIVE
        for v in monthly["cresc_dc"]
    ]
    fig = go.Figure()
    fig.add_bar(
        name="Droga Clara",
        x=monthly["mes"],
        y=monthly["cresc_dc"],
        marker_color=colors_dc,
        hovertemplate="%{x}<br>Droga Clara: %{y:.1%}<extra></extra>",
    )
    fig.add_scatter(
        name="Concorrentes",
        x=monthly["mes"],
        y=monthly["cresc_conc"],
        mode="lines+markers",
        line=dict(color=NAVY, width=2.5),
        hovertemplate="%{x}<br>Concorrentes: %{y:.1%}<extra></extra>",
    )
    fig.update_layout(
        **_base("Crescimento do mês contra o mesmo mês de 2025"),
        yaxis=dict(title="Crescimento 2026 vs 2025", tickformat="+.0%", gridcolor=GRID, zeroline=True),
        xaxis=dict(showline=False),
    )
    return fig
