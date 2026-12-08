"""Presupuestos mensuales con límites por categoría y alertas."""

import streamlit as st

from database import database as db
from utils import calculos, ui, validaciones

MONTH_OPTIONS = calculos.month_options(past=11, future=1)
MONTH_LABELS = dict(MONTH_OPTIONS)
MONTH_KEYS = [key for key, _ in MONTH_OPTIONS]


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Presupuestos",
        "Define cuánto quieres gastar en cada categoría y revisa tu avance en tiempo real.",
        "🧮",
    )

    current = calculos.month_key()
    default_index = MONTH_KEYS.index(current) if current in MONTH_KEYS else 0
    selected_month = st.selectbox(
        "Mes del presupuesto",
        MONTH_KEYS,
        index=default_index,
        format_func=lambda key: MONTH_LABELS.get(key, key),
        key="mf_budget_month",
    )
    month_text = calculos.month_label(selected_month, capitalize=True)
    start, end = calculos.month_bounds(selected_month)
    budgets = db.list_budgets(selected_month)
    categories = db.list_categories("gasto")

    total_budget = sum(float(item["amount"]) for item in budgets)
    total_spent = sum(float(item["spent"]) for item in budgets)
    available = total_budget - total_spent
    exceeded = [item for item in budgets if item["percent"] > 100]
    near = [item for item in budgets if 80 <= item["percent"] <= 100]

    ui.render_kpis(
        [
            {
                "label": "Presupuesto total",
                "value": calculos.format_money(total_budget),
                "icon": "📌",
                "sub": month_text,
            },
            {
                "label": "Gastado",
                "value": calculos.format_money(total_spent),
                "icon": "🛍️",
                "sub": "En categorías presupuestadas",
            },
            {
                "label": "Disponible",
                "value": calculos.format_money(available),
                "icon": "🪙",
                "sub": "Límite menos gasto",
                "tone": "danger" if available < 0 else "",
            },
            {
                "label": "Excedidos",
                "value": str(len(exceeded)),
                "icon": "🚨",
                "sub": f"{len(near)} cerca del límite",
            },
        ],
        columns=4,
    )

    with st.expander("➕ Establecer o actualizar un presupuesto"):
        if not categories:
            st.warning("No hay categorías de gasto disponibles.")
        else:
            category = st.selectbox(
                "Categoría",
                categories,
                format_func=lambda item: f"{item['icon']} {item['name']}",
                key="mf_budget_category",
            )
            existing = db.get_budget(category["id"], selected_month)
            amount = st.number_input(
                f"Límite mensual para {category['name']}",
                value=float(existing["amount"]) if existing else 0.0,
                min_value=0.0,
                step=100.0,
                format="%.2f",
                key=f"mf_budget_amount_{category['id']}",
                help="Si ya existe un presupuesto para esta categoría y mes, se actualizará.",
            )
            if st.button("Guardar presupuesto", type="primary", key="mf_budget_save"):
                errors = validaciones.validate_budget(amount)
                if errors:
                    for error in errors:
                        st.error(error)
                else:
                    db.upsert_budget(category["id"], selected_month, float(amount))
                    ui.flash(
                        "success",
                        f"Presupuesto de {category['name']} guardado para {month_text}.",
                    )
                    st.rerun()

    if exceeded:
        names = ", ".join(item["name"] for item in exceeded)
        total_over = sum(abs(item["remaining"]) for item in exceeded)
        st.error(
            f"Presupuestos excedidos ({names}). Has gastado {calculos.format_money(total_over)} "
            f"por encima del límite en total."
        )
    if near:
        names = ", ".join(item["name"] for item in near)
        st.warning(
            f"Estás cerca del límite en: {names}. Revisa esos gastos antes de que termine el mes."
        )

    if not budgets:
        ui.empty_state(
            "🧮",
            f"No hay presupuestos para {month_text.lower()}",
            "Define un límite por categoría para recibir alertas cuando te acerques al máximo. "
            "Puedes empezar con las categorías donde más gastas.",
        )
        return

    ui.section(
        "Detalle por categoría",
        "Cada barra muestra el gasto real del mes frente al límite que definiste.",
    )

    columns = st.columns(2, gap="medium")
    for index, budget in enumerate(budgets):
        with columns[index % 2]:
            st.html(ui.budget_card(budget))
            with st.expander("Ajustar presupuesto"):
                with st.form(f"mf_budget_edit_{budget['id']}"):
                    new_amount = st.number_input(
                        "Nuevo límite mensual",
                        value=float(budget["amount"]),
                        min_value=0.0,
                        step=100.0,
                        format="%.2f",
                        key=f"mf_budget_edit_amount_{budget['id']}",
                    )
                    saved = st.form_submit_button("Actualizar", type="primary")
                if saved:
                    errors = validaciones.validate_budget(new_amount)
                    if errors:
                        for error in errors:
                            st.error(error)
                    else:
                        db.upsert_budget(budget["category_id"], selected_month, float(new_amount))
                        ui.flash("success", f"Presupuesto de {budget['name']} actualizado.")
                        st.rerun()
                st.divider()
                confirm = st.checkbox(
                    "Confirmo que quiero quitar este presupuesto",
                    key=f"mf_budget_delete_check_{budget['id']}",
                )
                if st.button(
                    "Quitar presupuesto",
                    key=f"mf_budget_delete_{budget['id']}",
                    disabled=not confirm,
                ):
                    db.delete_budget(budget["id"])
                    ui.flash("success", "Presupuesto eliminado.")
                    st.rerun()
