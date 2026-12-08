"""Exportación de movimientos, presupuestos, metas y reportes PDF."""

import streamlit as st

from database import database as db
from utils import calculos, exportaciones, ui

MONTH_OPTIONS = calculos.month_options(past=23, future=0)
MONTH_LABELS = dict(MONTH_OPTIONS)
MONTH_KEYS = [key for key, _ in MONTH_OPTIONS]


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Exportar información",
        "Descarga tus datos en CSV o genera un reporte mensual listo para compartir.",
        "📤",
    )

    prefs = ui.current_prefs()
    user = db.get_user()
    all_transactions = db.list_transactions()
    monthly_rows = db.monthly_totals()
    goals = db.list_goals()
    debts = db.list_debts()

    current_month = calculos.month_key()
    default_index = MONTH_KEYS.index(current_month) if current_month in MONTH_KEYS else 0

    ui.section(
        "Reporte mensual",
        "Resumen, gráfico de gastos por categoría, movimientos y avance de metas en PDF.",
    )
    month = st.selectbox(
        "Mes del reporte",
        MONTH_KEYS,
        index=default_index,
        format_func=lambda key: MONTH_LABELS.get(key, key),
        key="mf_export_month",
    )
    start, end = calculos.month_bounds(month)
    start_s, end_s = start.isoformat(), end.isoformat()
    totals = db.totals(start_s, end_s)
    category_rows = db.expense_by_category(start_s, end_s)
    month_transactions = db.list_transactions(start=start_s, end=end_s)
    month_text = calculos.month_label(month, capitalize=True)
    savings_rate = calculos.savings_rate(totals["income"], totals["expenses"])

    ui.render_kpis(
        [
            {
                "label": "Ingresos",
                "value": calculos.format_money(totals["income"]),
                "icon": "📈",
                "sub": month_text,
            },
            {
                "label": "Gastos",
                "value": calculos.format_money(totals["expenses"]),
                "icon": "🛍️",
                "sub": month_text,
            },
            {
                "label": "Balance",
                "value": calculos.format_money(totals["balance"]),
                "icon": "⚖️",
                "sub": "Ingresos menos gastos",
            },
            {
                "label": "Tasa de ahorro",
                "value": f"{savings_rate:.1f}%",
                "icon": "🐷",
                "sub": "Ahorro / ingresos",
            },
        ],
        columns=4,
    )

    pdf_bytes = exportaciones.monthly_pdf(
        month,
        totals,
        category_rows,
        month_transactions,
        goals,
        prefs,
        user.get("name") or "Mi espacio",
    )
    download1, download2, download3 = st.columns(3)
    with download1:
        st.download_button(
            "📄 Descargar reporte PDF",
            data=pdf_bytes,
            file_name=f"MyFinance_Reporte_{month}.pdf",
            mime="application/pdf",
            type="primary",
            width="stretch",
            key="mf_export_pdf",
        )
    with download2:
        st.download_button(
            "⬇️ Movimientos del mes (CSV)",
            data=exportaciones.transactions_csv(month_transactions),
            file_name=f"MyFinance_Movimientos_{month}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_month_tx",
        )
    with download3:
        st.download_button(
            "⬇️ Resumen del mes (CSV)",
            data=exportaciones.monthly_summary_csv(
                [row for row in monthly_rows if row.get("month") == month]
            ),
            file_name=f"MyFinance_Resumen_{month}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_month_summary",
        )

    ui.section(
        "Historial completo",
        "Todos tus movimientos en un archivo CSV compatible con Excel y Google Sheets.",
    )
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "⬇️ Descargar todos los movimientos",
            data=exportaciones.transactions_csv(all_transactions),
            file_name=f"MyFinance_Movimientos_completos_{calculos.today_iso()}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_all_tx",
        )
    with col2:
        st.download_button(
            "⬇️ Descargar resumen ingresos y gastos",
            data=exportaciones.monthly_summary_csv(monthly_rows),
            file_name=f"MyFinance_Resumen_mensual_{calculos.today_iso()}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_all_summary",
        )
    st.caption(
        f"{len(all_transactions)} movimiento(s) en total. "
        "Los CSV incluyen encabezados en español y se abren directamente en Excel."
    )

    ui.section(
        "Presupuestos, metas y deudas",
        "Exporta tus límites mensuales y el avance de tus objetivos.",
    )
    budget_month = st.selectbox(
        "Mes de presupuestos",
        MONTH_KEYS,
        index=default_index,
        format_func=lambda key: MONTH_LABELS.get(key, key),
        key="mf_export_budget_month",
    )
    budgets = db.list_budgets(budget_month)
    budget_month_text = calculos.month_label(budget_month, capitalize=True)
    col3, col4, col5 = st.columns(3)
    with col3:
        st.download_button(
            "⬇️ Presupuestos (CSV)",
            data=exportaciones.budgets_csv(budgets, budget_month_text),
            file_name=f"MyFinance_Presupuestos_{budget_month}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_budgets",
        )
    with col4:
        st.download_button(
            "⬇️ Metas de ahorro (CSV)",
            data=exportaciones.goals_csv(goals),
            file_name=f"MyFinance_Metas_{calculos.today_iso()}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_goals",
        )
    with col5:
        st.download_button(
            "⬇️ Deudas (CSV)",
            data=exportaciones.debts_csv(debts),
            file_name=f"MyFinance_Deudas_{calculos.today_iso()}.csv",
            mime="text/csv",
            width="stretch",
            key="mf_export_debts",
        )

    st.html(
        '<div class="mf-note">💡 <b>Tip:</b> el reporte PDF incluye un resumen del mes, '
        "una gráfica de barras con tus categorías de gasto y tablas de movimientos y metas. "
        "Los archivos CSV son ideales si quieres analizar la información por tu cuenta.</div>"
    )
