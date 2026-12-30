"""交互式图表只在用户打开对应页面时构建。"""

from html import escape

import plotly.graph_objects as go
import streamlit as st

from core.models import RULES

SEVERITY = {"高风险": "#D04B48", "警告": "#D78B22", "提示": "#138778"}
PALETTE = [
    "#087D72",
    "#4886C5",
    "#DD993B",
    "#8069BE",
    "#68A7A4",
    "#DE7168",
    "#385B7D",
    "#A2B565",
]
FONT = "Segoe UI, Microsoft YaHei, sans-serif"


def plot(fig, label, *, height=238, margin=None):
    fig.update_layout(
        height=height,
        font={"family": FONT, "size": 13, "color": "#3e586b"},
        margin=margin or {"t": 10, "b": 36, "l": 44, "r": 18},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel={"font_family": FONT},
        showlegend=False,
    )
    fig.update_xaxes(gridcolor="#e9eff3", zeroline=False, fixedrange=True)
    fig.update_yaxes(gridcolor="#e9eff3", zeroline=False, fixedrange=True)
    st.plotly_chart(
        fig, width="stretch", theme=None, config={"displayModeBar": False}, alt=label
    )


def severity_donut(counts):
    total = sum(counts.values())
    levels = list(SEVERITY)
    fig = go.Figure(
        go.Pie(
            labels=levels,
            values=[counts[k] for k in levels],
            hole=0.78,
            domain={"x": [0, 0.52], "y": [0.09, 0.91]},
            sort=False,
            direction="clockwise",
            textinfo="none",
            marker={
                "colors": list(SEVERITY.values()),
                "line": {"color": "white", "width": 2},
            },
            hovertemplate="%{label} · %{value} 条（%{percent}）<extra></extra>",
        )
    )

    def note(x, y, label, size, color, anchor="center"):
        fig.add_annotation(
            x=x,
            y=y,
            text=label,
            xref="paper",
            yref="paper",
            xanchor=anchor,
            yanchor="middle",
            showarrow=False,
            font={"size": size, "color": color},
        )

    note(0.26, 0.555, f"<b>{total}</b>", 29, "#132f44")
    note(0.26, 0.405, "问题总数", 12, "#587183")
    for n, level in enumerate(levels):
        y = 0.74 - n * 0.24
        note(0.56, y, "●", 13, SEVERITY[level])
        note(0.59, y, level, 13, "#365264", "left")
        note(0.835, y, f"<b>{counts[level]}</b>", 14, "#16394c", "right")
        pct = f"{100 * counts[level] / total:.1f}".removesuffix(".0")
        note(1, y, f"{pct}%", 12, "#587183", "right")
    plot(
        fig,
        "按问题级别统计提示、警告和高风险数量",
        margin={"l": 0, "r": 4, "b": 0, "t": 0},
    )


def rankings(items, *, files=False):
    ranked = list(reversed(items))
    labels = [k for k, _ in ranked]
    values = [v for _, v in ranked]
    names = [escape(k if len(k) < 30 else "…" + k[-28:]) for k in labels]
    colors = ["#278e82" if files else PALETTE[list(RULES).index(k)] for k in labels]
    if not files:
        names = [RULES[k][0] for k in labels]
    fig = go.Figure(
        go.Bar(
            x=values,
            y=list(range(len(ranked))),
            orientation="h",
            width=min(0.56, 0.09 * len(ranked)),
            marker={"color": colors, "cornerradius": 4},
            text=values,
            textposition="outside",
            cliponaxis=False,
            textfont={"size": 13, "color": "#15374b"},
            customdata=[escape(k) for k in labels],
            hovertemplate="%{customdata} · %{x} 条<extra></extra>",
        )
    )
    fig.update_yaxes(
        tickmode="array",
        tickvals=list(range(len(names))),
        ticktext=names,
        range=[-0.5, len(names) - 0.5],
        showgrid=False,
        automargin=True,
        ticklabelstandoff=6,
    )
    fig.update_xaxes(visible=False, range=[0, max(values) * 1.18])
    plot(
        fig,
        "按文件排名" if files else "各条规则的问题数",
        height=max(100, len(items) * 31) if files else 238,
        margin={"t": 1, "b": 1, "l": 0, "r": 10},
    )


def function_plots(func, threshold):
    frequency = func.complexity.value_counts().sort_index()
    a, b = st.columns(2)
    with a, st.container(border=True, key="panel-cc"):
        st.html('<div class="panel-title">圈复杂度分布</div>')
        fig = go.Figure(
            go.Bar(
                x=frequency.index.tolist(),
                y=frequency.values.tolist(),
                marker={
                    "color": [
                        "#D78B22" if x > threshold else "#168779"
                        for x in frequency.index
                    ]
                },
                hovertemplate="复杂度 %{x} · %{y} 个函数<extra></extra>",
            )
        )
        fig.update_xaxes(title="圈复杂度", showgrid=False, type="category")
        fig.update_yaxes(
            title="函数数",
            rangemode="tozero",
            tickformat="d",
            dtick=1 if frequency.max() < 5 else None,
        )
        plot(
            fig,
            "各复杂度函数数量，橙色表示超限",
            height=260,
            margin={"l": 54, "r": 12, "b": 50, "t": 10},
        )
    with b, st.container(border=True, key="panel-scatter"):
        st.html('<div class="panel-title">函数长度与复杂度</div>')
        fig = go.Figure(
            go.Scatter(
                x=func.length.tolist(),
                y=func.complexity.tolist(),
                mode="markers",
                customdata=[
                    escape(f"{n} · {f}:{line}")
                    for n, f, line in zip(func.name, func.file, func.line)
                ],
                marker={
                    "size": 8,
                    "opacity": 0.75,
                    "color": [
                        "#D78B22" if x > threshold else "#387eae"
                        for x in func.complexity
                    ],
                },
                hovertemplate="%{customdata}<br>%{x} 行 · 复杂度 %{y}<extra></extra>",
            )
        )
        fig.update_xaxes(title="函数长度（行）", rangemode="tozero")
        fig.update_yaxes(
            title="圈复杂度",
            rangemode="tozero",
            tickformat="d",
            dtick=1 if func.complexity.max() < 5 else None,
        )
        plot(
            fig,
            "各函数的长度和圈复杂度，橙色表示超限",
            height=260,
            margin={"l": 54, "r": 12, "b": 50, "t": 10},
        )
