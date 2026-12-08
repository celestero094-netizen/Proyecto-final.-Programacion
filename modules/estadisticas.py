"""Análisis financiero con gráficas interactivas y Pandas."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import database as db
from utils import calculos, theme, ui

MONTH_OPTIONS = calculos.month_options(past=23, future=0)
MONTH_LABELS = dict(MONTH_OPTIONS)
MONTH_KEYS = [key for key, _ in MONTH_OPTIONS]


def _monthly_bars(prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    keys = calculos.last_month_keys(12)
    raw = {row["month"]: row for row in db.monthly_totals()}
    frame = pd.DataFrame(
        {
            "Mes": [calculos.month_label(key, short=True).capitalize() for key in keys],
            "Ingresos": [float(raw.get(key, {}).get("income") or 0) for key in keys],
            "Gastos": [float(raw.get(key, {}).get("expenses") or 0) for key in keys],
        }
    )
    fig = go.Figure()
    fig.add_bar(
        x=frame["Mes"],
        y=frame["Ingresos"],
        name="Ingresos",
        marker_color=d["primary"],
        marker_line_width=0,
        hovertemplate="Ingresos · %{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.add_bar(
        x=frame["Mes"],
        y=frame["Gastos"],
        name="Gastos",
        marker_color=d["highlight"],
        marker_line_width=0,
        hovertemplate="Gastos · %{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.12)
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    return fig


def _category_bars(categories: list[dict], prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    frame = pd.DataFrame(categories)
    frame = frame.sort_values("total", ascending=True)
    colors = [d["chart_colors"][i % len(d["chart_colors"])] for i in range(len(frame))]
    fig = go.Figure(
        go.Bar(
            x=frame["total"],
            y=frame["name"],
            orientation="h",
            marker_color=colors,
            marker_line_width=0,
            text=[calculos.format_money(value) for value in frame["total"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: $%{x:,.2f}<extra></extra>",
        )
    )
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    fig.update_layout(margin=dict(l=10, r=30, t=10, b=10))
    return fig


def _savings_evolution(prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    keys = calculos.last_month_keys(12)
    raw = {row["month"]: row for row in db.monthly_totals()}
    cumulative = 0.0
    values = []
    for key in keys:
        row = raw.get(key, {})
        cumulative += float(row.get("income") or 0) - float(row.get("expenses") or 0)
        values.append(round(cumulative, 2))
    frame = pd.DataFrame(
        {
            "Mes": [calculos.month_label(key, short=True).capitalize() for key in keys],
            "Ahorro": values,
        }
    )
    fig = go.Figure(
        go.Scatter(
            x=frame["Mes"],
            y=frame["Ahorro"],
            mode="lines+markers",
            line=dict(color=d["primary"], width=3, shape="spline"),
            marker=dict(size=7, color=d["primary"], line=dict(color=d["card"], width=2)),
            fill="tozeroy",
            fillcolor=theme.rgba(d["primary"], 0.10),
            hovertemplate="%{x} · $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    fig.update_layout(showlegend=False)
    return fig


def _weekly_bars(month: str, prefs: dict) -> go.Figure | None:
    start, end = calculos.month_bounds(month)
    transactions = db.list_transactions(
        start=start.isoformat(), end=end.isoformat(), type_filter=["gasto"]
    )
    if not transactions:
        return None
    d = theme.derive(prefs)
    buckets = calculos.week_buckets(month)
    frame = pd.DataFrame(
        [
            {
                "date": calculos.parse_date(tx["date"]),
                "amount": float(tx["amount"]),
            }
            for tx in transactions
        ]
    )

    def week_number(value):
        for number, bucket_start, bucket_end in buckets:
            if bucket_start <= value <= bucket_end:
                return number
        return 0

    frame["semana"] = frame["date"].apply(week_number)
    grouped = frame.groupby("semana")["amount"].sum()
    labels = [f"Sem {number}" for number, _, _ in buckets]
    values = [float(grouped.get(number, 0)) for number, _, _ in buckets]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=d["highlight"],
            marker_line_width=0,
            text=[calculos.compact_money(value) if value else "" for value in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    fig.update_layout(showlegend=False)
    return fig


def _balance_line(month: str, prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    start, end = calculos.month_bounds(month)
    series = db.balance_series(start.isoformat(), end.isoformat())
    fig = go.Figure(
        go.Scatter(
            x=[item["date"] for item in series],
            y=[item["balance"] for item in series],
            mode="lines",
            line=dict(color=d["primary"], width=3, shape="spline"),
            fill="tozeroy",
            fillcolor=theme.rgba(d["primary"], 0.10),
            hovertemplate="%{x|%d %b} · $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    fig.update_xaxes(type="date", tickformat="%d %b")
    return fig


def _comparison_bars(
    month: str, totals: dict, previous: dict, prefs: dict
) -> go.Figure:
    d = theme.derive(prefs)
    previous_month = calculos.shift_month(month, -1)
    labels = ["Ingresos", "Gastos", "Balance"]
    current_values = [
        totals["income"],
        totals["expenses"],
        totals["balance"],
    ]
    previous_values = [
        previous["income"],
        previous["expenses"],
        previous["balance"],
    ]
    fig = go.Figure()
    fig.add_bar(
        name=calculos.month_label(month, short=True).capitalize(),
        x=labels,
        y=current_values,
        marker_color=d["primary"],
        marker_line_width=0,
        hovertemplate="%{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.add_bar(
        name=calculos.month_label(previous_month, short=True).capitalize(),
        x=labels,
        y=previous_values,
        marker_color=d["secondary"],
        marker_line_width=0,
        hovertemplate="%{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    return fig


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Estadísticas",
        "Convierte tus movimientos en decisiones: patrones, comparaciones y evolución.",
        "📊",
    )

    if db.count_transactions() == 0:
        ui.empty_state(
            "📊",
            "Aún no hay datos para analizar",
            "Registra tus primeros ingresos y gastos para descubrir tus patrones de consumo.",
            "Registrar movimiento",
            "/movimientos",
        )
        return

    prefs = ui.current_prefs()
    current_month = calculos.month_key()
    default_index = MONTH_KEYS.index(current_month) if current_month in MONTH_KEYS else 0
    month = st.selectbox(
        "Mes de análisis",
        MONTH_KEYS,
        index=default_index,
        format_func=lambda key: MONTH_LABELS.get(key, key),
        key="mf_stats_month",
    )
    month_start, month_end = calculos.month_bounds(month)
    totals = db.totals(month_start.isoformat(), month_end.isoformat())
    previous_month = calculos.shift_month(month, -1)
    prev_start, prev_end = calculos.month_bounds(previous_month)
    previous_totals = db.totals(prev_start.isoformat(), prev_end.isoformat())
    categories = db.expense_by_category(
        month_start.isoformat(), month_end.isoformat()
    )
    rate = calculos.savings_rate(totals["income"], totals["expenses"])
    month_text = calculos.month_label(month, capitalize=True)

    def trend(current, previous, invert=False):
        change = calculos.change_percent(current, previous)
        if change is None:
            return None
        return {
            "text": f"{'+' if change > 0 else ''}{change:.1f}% vs anterior",
            "positive": change >= 0 if not invert else change <= 0,
        }

    ui.render_kpis(
        [
            {
                "label": "Ingresos",
                "value": calculos.format_money(totals["income"]),
                "icon": "📈",
                "sub": month_text,
                "trend": trend(totals["income"], previous_totals["income"]),
            },
            {
                "label": "Gastos",
                "value": calculos.format_money(totals["expenses"]),
                "icon": "🛍️",
                "sub": month_text,
                "trend": trend(totals["expenses"], previous_totals["expenses"], invert=True),
            },
            {
                "label": "Balance mensual",
                "value": calculos.format_money(totals["balance"]),
                "icon": "⚖️",
                "sub": "Ingresos − gastos",
                "trend": trend(totals["balance"], previous_totals["balance"]),
            },
            {
                "label": "Tasa de ahorro",
                "value": f"{rate:.1f}%" if totals["income"] > 0 else "—",
                "icon": "🐷",
                "sub": "Ahorro / ingresos",
            },
        ],
        columns=4,
    )

    if totals["income"] == 0 and totals["expenses"] == 0:
        st.info(f"No hay movimientos registrados en {month_text.lower()}.")

    ui.section("Patrones del año", "Últimos 12 meses y comparación con el mes anterior.")
    col1, col2 = st.columns([1.3, 1], gap="large")
    with col1:
        ui.section("Ingresos y gastos mensuales", "")
        ui.chart(_monthly_bars(prefs), prefs, height=320, showlegend=True)
    with col2:
        ui.section("Comparación mensual", f"{month_text} vs. mes anterior")
        ui.chart(
            _comparison_bars(month, totals, previous_totals, prefs),
            prefs,
            height=320,
            showlegend=True,
        )

    col3, col4 = st.columns([1.3, 1], gap="large")
    with col3:
        ui.section("Evolución del ahorro", "Ahorro acumulado en 12 meses")
        ui.chart(_savings_evolution(prefs), prefs, height=310)
    with col4:
        ui.section("Gastos por categoría", month_text)
        if categories:
            ui.chart(_category_bars(categories, prefs), prefs, height=320)
        else:
            st.html(
                '<div class="mf-mini-empty">Sin gastos registrados en este mes.</div>'
            )

    col5, col6 = st.columns([1.3, 1], gap="large")
    with col5:
        ui.section("Evolución del saldo", month_text)
        ui.chart(_balance_line(month, prefs), prefs, height=310)
    with col6:
        ui.section("Gastos semanales", month_text)
        weekly = _weekly_bars(month, prefs)
        if weekly:
            ui.chart(weekly, prefs, height=310)
        else:
            st.html(
                '<div class="mf-mini-empty">Sin gastos registrados en este mes.</div>'
            )

    st.caption(
        "Tasa de ahorro = (Ingresos − Gastos) ÷ Ingresos × 100 · "
        "Balance mensual = Ingresos − Gastos. "
        "Las transferencias entre tus cuentas no se incluyen en estos cálculos."
    )
