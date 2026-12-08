"""Panel principal con indicadores, gráficas y últimos movimientos."""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import database as db
from utils import calculos, theme, ui
from utils.constants import PERIOD_PRESETS


def _trend(current: float, previous: float, invert: bool = False) -> dict | None:
    change = calculos.change_percent(current, previous)
    if change is None:
        return None
    positive = change >= 0 if not invert else change <= 0
    sign = "+" if change > 0 else ""
    return {"text": f"{sign}{change:.1f}% vs anterior", "positive": positive}


def _period_controls() -> tuple[str, date, date]:
    period = st.segmented_control(
        "Periodo del panel",
        PERIOD_PRESETS,
        default="Este mes",
        key="mf_dash_period",
        required=True,
    )
    if period is None:
        period = "Este mes"
    custom_start = custom_end = None
    if period == "Personalizado":
        col1, col2 = st.columns(2)
        custom_start = col1.date_input(
            "Desde",
            value=date.today().replace(day=1),
            key="mf_dash_custom_start",
        )
        custom_end = col2.date_input("Hasta", value=date.today(), key="mf_dash_custom_end")
    start, end = calculos.resolve_period(period, custom_start, custom_end)
    return period, start, end


def _monthly_figure(months: int, prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    keys = calculos.last_month_keys(months)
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
        name="Ingresos",
        x=frame["Mes"],
        y=frame["Ingresos"],
        marker_color=d["primary"],
        marker_line_width=0,
        hovertemplate="Ingresos · %{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.add_bar(
        name="Gastos",
        x=frame["Mes"],
        y=frame["Gastos"],
        marker_color=d["highlight"],
        marker_line_width=0,
        hovertemplate="Gastos · %{x}: $%{y:,.2f}<extra></extra>",
    )
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.12)
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    return fig


def _expense_donut(period_start: date, period_end: date, prefs: dict) -> go.Figure | None:
    rows = db.expense_by_category(period_start.isoformat(), period_end.isoformat())
    if not rows:
        return None
    d = theme.derive(prefs)
    top = rows[:5]
    rest = sum(float(row["total"]) for row in rows[5:])
    labels = [row["name"] for row in top]
    values = [float(row["total"]) for row in top]
    if rest > 0:
        labels.append("Otras")
        values.append(rest)
    total = sum(values)
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.62,
            marker=dict(
                colors=d["chart_colors"][: len(labels)],
                line=dict(color=d["card"], width=2),
            ),
            textinfo="none",
            hovertemplate="%{label}<br>$%{value:,.2f} · %{percent}<extra></extra>",
        )
    )
    fig.update_layout(
        showlegend=True,
        annotations=[
            dict(
                text=f"<b>{calculos.format_money(total)}</b><br><span style='font-size:11px'>gastado</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(color=d["text"], size=15),
            )
        ],
    )
    return fig


def _balance_figure(period_start: date, period_end: date, prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    series = db.balance_series(period_start.isoformat(), period_end.isoformat())
    fig = go.Figure(
        go.Scatter(
            x=[item["date"] for item in series],
            y=[item["balance"] for item in series],
            mode="lines",
            line=dict(color=d["primary"], width=3, shape="spline"),
            fill="tozeroy",
            fillcolor=theme.rgba(d["primary"], 0.10),
            hovertemplate="%{x|%d %b %Y} · $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$", tickformat="~s")
    fig.update_xaxes(type="date", tickformat="%d %b")
    return fig


def _savings_figure(goals: list[dict], prefs: dict) -> go.Figure | None:
    total_target = sum(float(goal["target_amount"]) for goal in goals)
    total_saved = sum(float(goal["saved_amount"]) for goal in goals)
    if total_target <= 0:
        return None
    d = theme.derive(prefs)
    percent = min(100.0, total_saved / total_target * 100)
    saved_part = min(total_saved, total_target)
    remaining = max(0.0, total_target - saved_part)
    fig = go.Figure(
        go.Pie(
            labels=["Ahorrado", "Por ahorrar"],
            values=[saved_part, remaining],
            hole=0.72,
            marker=dict(
                colors=[d["primary"], d["secondary_soft"]],
                line=dict(color=d["card"], width=2),
            ),
            textinfo="none",
            hovertemplate="%{label}: $%{value:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        showlegend=False,
        annotations=[
            dict(
                text=f"<b>{percent:.0f}%</b><br><span style='font-size:11px'>de {calculos.format_money(total_target)}</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(color=d["text"], size=17),
            )
        ],
    )
    return fig


def _mini_empty(message: str) -> None:
    st.html(f'<div class="mf-mini-empty">{ui.esc(message)}</div>')


def _onboarding(user_name: str, accounts: list[dict]) -> None:
    ui.section("Tus primeros pasos", "Con tres acciones ya tendrás tu panel funcionando.")
    steps = [
        (
            "01",
            "🏦",
            "Crea una cuenta",
            "Puede ser efectivo, tu cuenta del banco o una tarjeta. El saldo inicial es opcional.",
            "Ir a cuentas",
            "/cuentas",
        ),
        (
            "02",
            "💸",
            "Registra tu primer movimiento",
            "Anota un ingreso o un gasto real. Verás cómo se actualizan tus indicadores al instante.",
            "Registrar movimiento",
            "/movimientos",
        ),
        (
            "03",
            "🎯",
            "Define una meta o presupuesto",
            "Dale un propósito a tu dinero y recibe avisos cuando te acerques a tus límites.",
            "Crear una meta",
            "/metas",
        ),
    ]
    columns = st.columns(3, gap="medium")
    for column, (number, icon, title, text, label, url) in zip(columns, steps):
        with column:
            st.html(
                '<div class="mf-step-card">'
                f'<div class="mf-step-num">{number}</div>'
                f'<div class="mf-step-icon">{icon}</div>'
                f"<h3>{ui.esc(title)}</h3>"
                f"<p>{ui.esc(text)}</p>"
                f'<a class="mf-step-link" href="{url}" target="_self">{ui.esc(label)} →</a>'
                "</div>"
            )
    if not accounts:
        st.caption("Empieza por «Cuentas»: necesitas al menos una para registrar movimientos.")
    else:
        st.caption("Ya tienes cuenta(s). El siguiente paso es registrar tu primer movimiento.")


def render() -> None:
    ui.show_flash()
    prefs = ui.current_prefs()
    user = db.get_user()
    user_name = (user.get("name") or "Mi espacio").strip()
    accounts = db.list_accounts()
    transaction_count = db.count_transactions()
    total_balance = sum(float(account["balance"]) for account in accounts)
    debts = db.list_debts()
    total_debts = sum(float(debt["remaining_amount"]) for debt in debts)
    all_totals = db.totals()
    accumulated_savings = all_totals["balance"]
    period, period_start, period_end = _period_controls()
    period_totals = db.totals(period_start.isoformat(), period_end.isoformat())
    previous_start, previous_end = calculos.previous_period(period_start, period_end)
    previous_totals = db.totals(previous_start.isoformat(), previous_end.isoformat())
    period_text = calculos.period_label(period, period_start, period_end)
    greeting = (
        f"Hola, {user_name} 👋"
        if user_name.lower() not in {"mi espacio", "usuario", "invitado", ""}
        else "Hola 👋"
    )

    if transaction_count == 0:
        first_cta = (
            ("Crear mi primera cuenta", "/cuentas", "light", "🏦")
            if not accounts
            else ("Registrar mi primer movimiento", "/movimientos", "light", "＋")
        )
        ui.hero(
            "BIENVENIDO A MYFINANCE",
            greeting,
            "Tu dinero, bajo control. Empieza registrando una cuenta y tu primer movimiento: "
            "el panel se construirá con tus datos reales, sin cifras inventadas.",
            ctas=[first_cta, ("Crear una meta", "/metas", "ghost", "🎯")],
            art="🌱",
        )
    else:
        ui.hero(
            "TU PANEL FINANCIERO",
            greeting,
            f"Tienes {calculos.format_money(total_balance)} disponibles en tus cuentas. "
            f"En {period_text.lower()}, tus ingresos suman {calculos.format_money(period_totals['income'])} "
            f"y tus gastos {calculos.format_money(period_totals['expenses'])}.",
            ctas=[
                ("Registrar movimiento", "/movimientos", "light", "＋"),
                ("Ver estadísticas", "/estadisticas", "ghost", "📊"),
            ],
            art="💸",
        )

    ui.render_kpis(
        [
            {
                "label": "Saldo disponible",
                "value": calculos.format_money(total_balance),
                "icon": "💳",
                "sub": f"{len(accounts)} cuenta(s) registrada(s)",
                "accent": True,
            },
            {
                "label": "Ingresos",
                "value": calculos.format_money(period_totals["income"]),
                "icon": "📈",
                "sub": period_text,
                "trend": _trend(period_totals["income"], previous_totals["income"]),
            },
            {
                "label": "Gastos",
                "value": calculos.format_money(period_totals["expenses"]),
                "icon": "🛍️",
                "sub": period_text,
                "trend": _trend(
                    period_totals["expenses"], previous_totals["expenses"], invert=True
                ),
            },
            {
                "label": "Ahorro acumulado",
                "value": calculos.format_money(accumulated_savings),
                "icon": "🐷",
                "sub": "Histórico: ingresos − gastos",
                "trend": None,
            },
            {
                "label": "Deudas",
                "value": calculos.format_money(total_debts),
                "icon": "🧾",
                "sub": "Saldo pendiente total",
                "tone": "danger" if total_debts > 0 else "",
            },
        ],
        columns=5,
    )

    if transaction_count == 0:
        _onboarding(user_name, accounts)
        return

    budgets = db.list_budgets(calculos.month_key())
    alerts = [budget for budget in budgets if budget["percent"] >= 90]
    if alerts:
        names = ", ".join(budget["name"] for budget in alerts[:4])
        st.warning(
            f"🔔 Presupuestos al límite: {names}. Revísalos en la sección Presupuestos."
        )

    ui.section(
        "Tu panorama",
        "Indicadores calculados con los movimientos reales que has registrado.",
    )

    chart_col1, chart_col2 = st.columns([1.35, 1], gap="large")
    with chart_col1:
        ui.section("Ingresos vs. gastos", "Últimos 6 meses")
        ui.chart(_monthly_figure(6, prefs), prefs, height=330, showlegend=True)
    with chart_col2:
        ui.section("Gastos por categoría", period_text)
        donut = _expense_donut(period_start, period_end, prefs)
        if donut:
            ui.chart(donut, prefs, height=330, showlegend=True)
        else:
            _mini_empty("Sin gastos registrados en este periodo.")

    chart_col3, chart_col4 = st.columns([1.35, 1], gap="large")
    with chart_col3:
        ui.section("Evolución del saldo", period_text)
        ui.chart(_balance_figure(period_start, period_end, prefs), prefs, height=310)
    with chart_col4:
        ui.section("Progreso de ahorro", "Todas tus metas")
        goals = db.list_goals()
        savings = _savings_figure(goals, prefs)
        if savings:
            ui.chart(savings, prefs, height=310)
            total_saved = sum(float(goal["saved_amount"]) for goal in goals)
            total_target = sum(float(goal["target_amount"]) for goal in goals)
            st.caption(
                f"Ahorrado {calculos.format_money(total_saved)} de "
                f"{calculos.format_money(total_target)}."
            )
        else:
            _mini_empty("Crea tu primera meta de ahorro para ver tu progreso.")
            st.html(
                '<div style="margin-top:8px;"><a class="mf-btn mf-btn-soft" '
                'href="/metas" target="_self">Crear una meta →</a></div>'
            )

    ui.section("Últimos movimientos", "Lo más reciente de tu historial")
    recent = db.list_transactions(limit=6)
    ui.render_transaction_list(recent, "Aún no hay movimientos registrados.")
    st.html(
        '<div style="margin-top:10px;text-align:right;">'
        '<a class="mf-btn mf-btn-soft" href="/movimientos" target="_self">Ver todos los movimientos →</a>'
        "</div>"
    )
