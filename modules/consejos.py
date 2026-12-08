"""Mi bienestar financiero: diagnóstico y recomendaciones basadas en reglas."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from database import database as db
from utils import calculos, theme, ui
from utils.constants import (
    ESSENTIAL_CATEGORIES,
    NON_ESSENTIAL_CATEGORIES,
)

SEVERITY_ORDER = {"danger": 0, "warning": 1, "info": 2, "success": 3}

MONTH_OPTIONS = calculos.month_options(past=11, future=0)
MONTH_LABELS = dict(MONTH_OPTIONS)
MONTH_KEYS = [key for key, _ in MONTH_OPTIONS]


# ------------------------------------------------------------------ reglas
def financial_health(
    income: float,
    expenses: float,
    budgets: list[dict],
    debts: list[dict],
    goals: list[dict],
) -> tuple[int, str]:
    """Puntaje de salud financiera (0–100) calculado con reglas simples."""
    if income <= 0 and expenses <= 0:
        return 0, "Sin datos"

    score = 0.0
    rate = calculos.savings_rate(income, expenses)
    if income > 0:
        score += max(0.0, min(40.0, rate / 25 * 40))

    if budgets:
        within = sum(1 for budget in budgets if budget.get("percent", 0) <= 100)
        score += 25 * within / len(budgets)
    else:
        score += 10.0

    total_debt = sum(float(debt.get("remaining_amount") or 0) for debt in debts)
    if total_debt <= 0:
        score += 20.0
    else:
        annual_income = max(income, 1.0) * 12
        burden = min(1.0, total_debt / annual_income)
        score += 20.0 * (1 - burden)

    target = sum(float(goal.get("target_amount") or 0) for goal in goals)
    saved = sum(float(goal.get("saved_amount") or 0) for goal in goals)
    if target > 0:
        score += 15.0 * min(1.0, saved / target)
    else:
        score += 5.0

    score = int(round(calculos.clamp(score, 0, 100)))
    if score >= 80:
        label = "Excelente"
    elif score >= 60:
        label = "Buena"
    elif score >= 40:
        label = "En camino"
    else:
        label = "Necesita atención"
    return score, label


def generate_insights(
    income: float,
    expenses: float,
    previous_income: float,
    previous_expenses: float,
    category_rows: list[dict],
    budgets: list[dict],
    debts: list[dict],
    goals: list[dict],
) -> list[dict]:
    """Genera consejos accionables a partir de los datos del usuario."""
    insights: list[dict] = []
    rate = calculos.savings_rate(income, expenses)
    top = category_rows[0] if category_rows else None

    def add(
        icon: str,
        title: str,
        message: str,
        severity: str,
        amount: float | None = None,
    ) -> None:
        insights.append(
            {
                "icon": icon,
                "title": title,
                "message": message,
                "severity": severity,
                "amount": round(amount, 2) if amount and amount > 0 else None,
            }
        )

    if income <= 0 and expenses > 0:
        add(
            "🚨",
            "Hay gastos, pero no ingresos registrados",
            "Registra tus ingresos para que el diagnóstico sea preciso. Mientras tanto, "
            "tus gastos no tienen un contrapeso claro este mes.",
            "danger",
        )
    elif expenses > income:
        add(
            "🚨",
            "Gastas más de lo que ingresas",
            f"Tus gastos superan tus ingresos por {calculos.format_money(expenses - income)} "
            "en el mes. Revisa la categoría más alta y define un límite realista.",
            "danger",
        )

    if income > 0 and rate < 20:
        gap = max(0.0, income * 0.20 - max(0.0, income - expenses))
        message = (
            f"Tu tasa de ahorro es {rate:.1f}%. Una meta saludable es guardar al menos "
            f"el 20% de tus ingresos. Te faltarían {calculos.format_money(gap)} este mes "
            "para alcanzar ese ritmo."
        )
        add("🐷", "Sube tu tasa de ahorro", message, "warning")
    elif income > 0 and rate >= 20:
        add(
            "🌟",
            "¡Buen ritmo de ahorro!",
            f"Estás ahorrando {rate:.1f}% de tus ingresos este mes. Mantén el hábito y "
            "considera automatizar una transferencia a tu cuenta de ahorro.",
            "success",
        )

    if top and expenses > 0:
        share = float(top["total"]) / expenses * 100
        severity = "warning" if share >= 35 else "info"
        potential = float(top["total"]) * 0.10
        hint = (
            "Es una categoría esencial, así que busca eficiencias sin eliminar el gasto."
            if top["name"] in ESSENTIAL_CATEGORIES
            else "Prueba reducirla un 10% este mes con un límite más estricto."
        )
        add(
            top.get("icon") or "📊",
            f"«{top['name']}» concentra {share:.0f}% de tus gastos",
            f"Es tu mayor categoría de gasto ({calculos.format_money(float(top['total']))}). "
            f"{hint}",
            severity,
            potential,
        )

    nonessential_rows = [
        row for row in category_rows if row["name"] in NON_ESSENTIAL_CATEGORIES
    ]
    nonessential_total = sum(float(row["total"]) for row in nonessential_rows)
    if expenses > 0 and nonessential_total / expenses >= 0.30:
        share = nonessential_total / expenses * 100
        add(
            "🛍️",
            "Tus gastos flexibles son altos",
            f"Entretenimiento, ropa, suscripciones y compras personales suman "
            f"{calculos.format_money(nonessential_total)} ({share:.0f}% de tus gastos). "
            "Reducirlos un 20% liberaría dinero sin tocar lo esencial.",
            "warning",
            nonessential_total * 0.20,
        )

    subscriptions = next(
        (row for row in category_rows if row["name"] == "Suscripciones"), None
    )
    if subscriptions and float(subscriptions["total"]) > 0:
        monthly = float(subscriptions["total"])
        add(
            "📱",
            "Revisa tus suscripciones",
            f"Pagas {calculos.format_money(monthly)} al mes en suscripciones "
            f"({calculos.format_money(monthly * 12)} al año). Cancela las que no uses; "
            "recortar 20% te devolvería dinero cada mes.",
            "info",
            monthly * 0.20,
        )

    exceeded = [budget for budget in budgets if budget.get("percent", 0) > 100]
    if exceeded:
        over = sum(abs(float(budget["remaining"])) for budget in exceeded)
        names = ", ".join(budget["name"] for budget in exceeded)
        add(
            "🚨",
            "Presupuestos excedidos",
            f"Superaste el límite en: {names}. En total vas {calculos.format_money(over)} "
            "por encima de lo planeado. Ajusta el límite o reduce el gasto en esas categorías.",
            "danger",
            over,
        )
    near = [budget for budget in budgets if 80 <= budget.get("percent", 0) <= 100]
    if near:
        names = ", ".join(budget["name"] for budget in near)
        add(
            "🔔",
            "Estás cerca de tus límites",
            f"Estos presupuestos están al 80% o más: {names}. Frena los gastos no esenciales "
            "en esas categorías para cerrar el mes sin excederte.",
            "warning",
        )
    if not budgets:
        add(
            "🧮",
            "Aún no tienes presupuestos",
            "Define límites por categoría. Tener un presupuesto te permite saber cuánto "
            "puedes gastar sin culpa y detectar excesos a tiempo.",
            "info",
        )

    active_debts = [
        debt for debt in debts if float(debt.get("remaining_amount") or 0) > 0
    ]
    if active_debts:
        total_debt = sum(float(debt["remaining_amount"]) for debt in active_debts)
        overdue = [
            debt
            for debt in active_debts
            if calculos.days_until(debt.get("due_date")) is not None
            and (calculos.days_until(debt.get("due_date")) or 0) < 0
        ]
        soon = [
            debt
            for debt in active_debts
            if calculos.days_until(debt.get("due_date")) is not None
            and 0 <= (calculos.days_until(debt.get("due_date")) or 0) <= 7
        ]
        minimum_total = sum(
            float(debt.get("minimum_payment") or 0) for debt in active_debts
        )
        if overdue:
            names = ", ".join(debt["name"] for debt in overdue)
            add(
                "⏰",
                "Tienes deudas vencidas",
                f"{names} ya pasaron su fecha de pago. Regulariza cuanto antes para evitar "
                f"recargos. Deuda total pendiente: {calculos.format_money(total_debt)}.",
                "danger",
            )
        elif soon and income > 0 and minimum_total > income * 0.25:
            add(
                "🧾",
                "Tus deudas pesan en tu mes",
                f"Tienes vencimientos esta semana y tus pagos mínimos suman "
                f"{calculos.format_money(minimum_total)}, más del 25% de tus ingresos. "
                "Prioriza los pagos con mayor interés.",
                "warning",
            )
        else:
            add(
                "🧾",
                "Deuda pendiente bajo control",
                f"Tienes {calculos.format_money(total_debt)} de deuda pendiente en "
                f"{len(active_debts)} cuenta(s). Registrar cada abono te ayuda a visualizar "
                "tu avance.",
                "info",
            )

    if expenses > 0:
        emergency_goals = [
            goal for goal in goals if "emergencia" in (goal.get("name") or "").lower()
        ]
        if not emergency_goals:
            target = expenses * 3
            add(
                "🛟",
                "Crea un fondo de emergencia",
                f"Un colchón de 3 meses de gastos equivale a {calculos.format_money(target)}. "
                "Te protege de imprevistos sin recurrir a deudas.",
                "info",
            )

    if previous_expenses > 0 and expenses > previous_expenses * 1.15:
        change = (expenses - previous_expenses) / previous_expenses * 100
        add(
            "📈",
            "Tus gastos subieron respecto al mes anterior",
            f"Has gastado {change:.0f}% más que el mes pasado. Compara las categorías y "
            "detecta si el aumento fue puntual o se está volviendo un hábito.",
            "warning",
        )
    elif previous_income > 0 and income > previous_income * 1.10:
        change = (income - previous_income) / previous_income * 100
        add(
            "🎉",
            "Tus ingresos crecieron",
            f"Este mes ingresaste {change:.0f}% más que el anterior. Considera dirigir parte "
            "de ese extra a tus metas de ahorro.",
            "success",
        )

    if not insights:
        add(
            "🌿",
            "Todo se ve tranquilo",
            "Sigue registrando tus movimientos para recibir recomendaciones cada vez más útiles.",
            "success",
        )

    insights.sort(key=lambda item: SEVERITY_ORDER.get(item["severity"], 9))
    return insights[:8]


# -------------------------------------------------------------------- vista
def _score_donut(score: int, prefs: dict) -> go.Figure:
    d = theme.derive(prefs)
    fig = go.Figure(
        go.Pie(
            values=[max(score, 0), max(100 - score, 0)],
            labels=["Salud financiera", "Por mejorar"],
            hole=0.72,
            sort=False,
            direction="clockwise",
            marker=dict(
                colors=[d["primary"], d["secondary_soft"]],
                line=dict(color=d["card"], width=2),
            ),
            textinfo="none",
            hovertemplate="%{label}: %{value}<extra></extra>",
        )
    )
    fig.update_layout(
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=270,
        margin=dict(l=10, r=10, t=8, b=8),
        annotations=[
            dict(
                text=f"<b>{score}</b><br><span style='font-size:12px'>de 100</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(color=d["text"], size=31, family="Outfit, Inter, sans-serif"),
            )
        ],
        font=dict(family="Inter, sans-serif", color=d["text"]),
    )
    return fig


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Mi bienestar financiero",
        "Un diagnóstico honesto y recomendaciones accionables basadas en tus datos.",
        "🌿",
    )

    current_month = calculos.month_key()
    default_index = MONTH_KEYS.index(current_month) if current_month in MONTH_KEYS else 0
    month = st.selectbox(
        "Mes para analizar",
        MONTH_KEYS,
        index=default_index,
        format_func=lambda key: MONTH_LABELS.get(key, key),
        key="mf_wellbeing_month",
    )
    start, end = calculos.month_bounds(month)
    totals = db.totals(start.isoformat(), end.isoformat())
    month_text = calculos.month_label(month, capitalize=True)

    if totals["income"] == 0 and totals["expenses"] == 0:
        ui.empty_state(
            "🌱",
            f"Sin datos en {month_text.lower()}",
            "Registra ingresos y gastos para recibir un diagnóstico y consejos útiles. "
            "No inventamos cifras: todo se calcula con tus movimientos reales.",
            "Registrar movimiento",
            "/movimientos",
        )
        return

    prefs = ui.current_prefs()
    previous_month = calculos.shift_month(month, -1)
    prev_start, prev_end = calculos.month_bounds(previous_month)
    previous = db.totals(prev_start.isoformat(), prev_end.isoformat())
    categories = db.expense_by_category(start.isoformat(), end.isoformat())
    budgets = db.list_budgets(month)
    debts = db.list_debts()
    goals = db.list_goals()
    rate = calculos.savings_rate(totals["income"], totals["expenses"])
    score, label = financial_health(
        totals["income"], totals["expenses"], budgets, debts, goals
    )
    top = categories[0] if categories else None

    gauge_col, summary_col = st.columns([1, 1.8], gap="large")
    with gauge_col:
        ui.section("Salud financiera", "0 a 100")
        st.plotly_chart(
            _score_donut(score, prefs),
            width="stretch",
            theme=None,
            config={"displayModeBar": False},
        )
        tone = "success" if score >= 60 else ("warning" if score >= 40 else "danger")
        st.html(
            f'<div style="text-align:center;margin-top:-8px;">'
            f'{ui.status_badge(label, tone)}</div>'
        )
    with summary_col:
        ui.section("Tu diagnóstico del mes", month_text)
        top_text = (
            f"Tu categoría más alta es <b>{ui.esc(top['name'])}</b> con "
            f"{ui.esc(calculos.format_money(float(top['total'])))}."
            if top
            else "Aún no tienes gastos en este mes."
        )
        budget_text = (
            f"{len(budgets)} presupuesto(s) activo(s)." if budgets else "Sin presupuestos definidos."
        )
        st.html(
            '<div class="mf-note" style="font-size:.9rem;line-height:1.75;">'
            f"<b>Ingresos:</b> {ui.esc(calculos.format_money(totals['income']))} &nbsp;·&nbsp; "
            f"<b>Gastos:</b> {ui.esc(calculos.format_money(totals['expenses']))} &nbsp;·&nbsp; "
            f"<b>Balance:</b> {ui.esc(calculos.format_money(totals['balance']))} &nbsp;·&nbsp; "
            f"<b>Tasa de ahorro:</b> {rate:.1f}%"
            "<br>"
            f"{top_text}<br>{ui.esc(budget_text)}"
            "</div>"
        )
        st.caption(
            "El puntaje combina tu tasa de ahorro, el cumplimiento de presupuestos, "
            "tu deuda pendiente y el avance de tus metas."
        )

    insights = generate_insights(
        totals["income"],
        totals["expenses"],
        previous["income"],
        previous["expenses"],
        categories,
        budgets,
        debts,
        goals,
    )

    ui.section(
        "Recomendaciones para ti",
        "Ordenadas por prioridad según tus datos de este mes.",
    )
    columns = st.columns(2, gap="medium")
    for index, insight in enumerate(insights):
        with columns[index % 2]:
            st.html(ui.insight_card(insight))

    st.html(
        '<div class="mf-note" style="margin-top:14px;">💡 Estos consejos se generan con '
        "reglas programadas en Python a partir de tus registros. No son inteligencia "
        "artificial ni una asesoría financiera profesional: son señales para tomar mejores "
        "decisiones con tu dinero.</div>"
    )
