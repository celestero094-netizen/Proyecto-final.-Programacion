"""Metas de ahorro con imágenes, aportes, retiros y progreso."""

from datetime import date, timedelta

import streamlit as st

from database import database as db
from utils import calculos, images, ui, validaciones
from utils.constants import GOAL_IDEAS


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Metas de ahorro",
        "Convierte tus planes en objetivos medibles y celebra cada avance.",
        "🎯",
    )

    goals = db.list_goals()
    total_saved = sum(float(goal["saved_amount"]) for goal in goals)
    total_target = sum(float(goal["target_amount"]) for goal in goals)
    overall = calculos.percentage(total_saved, total_target) if total_target else 0
    achieved = sum(
        1 for goal in goals if float(goal["saved_amount"]) >= float(goal["target_amount"])
    )

    ui.render_kpis(
        [
            {
                "label": "Ahorrado total",
                "value": calculos.format_money(total_saved),
                "icon": "🐷",
                "sub": "Entre todas tus metas",
                "accent": True,
            },
            {
                "label": "Objetivo total",
                "value": calculos.format_money(total_target),
                "icon": "🎯",
                "sub": "Suma de tus metas",
            },
            {
                "label": "Progreso general",
                "value": f"{overall:.0f}%",
                "icon": "📈",
                "sub": "Ahorrado / objetivo",
            },
            {
                "label": "Metas logradas",
                "value": str(achieved),
                "icon": "🏆",
                "sub": f"{len(goals)} meta(s) en total",
            },
        ],
        columns=4,
    )

    with st.expander("➕ Nueva meta de ahorro", expanded=not goals):
        with st.form("mf_goal_create", clear_on_submit=True):
            col1, col2 = st.columns(2)
            name = col1.text_input("Nombre de la meta", placeholder="Ej. Fondo de emergencia")
            target_amount = col2.number_input(
                "Cantidad objetivo",
                min_value=0.01,
                value=5000.0,
                step=500.0,
                format="%.2f",
            )
            col3, col4 = st.columns(2)
            deadline = col3.date_input(
                "Fecha límite", value=date.today() + timedelta(days=180), min_value=date.today()
            )
            description = col4.text_input(
                "Descripción breve (opcional)", placeholder="¿Para qué es esta meta?"
            )
            image = st.file_uploader(
                "Imagen de portada (opcional, JPG/PNG/WEBP)",
                type=["jpg", "jpeg", "png", "webp"],
            )
            submitted = st.form_submit_button("Crear meta", type="primary")
        if submitted:
            errors = validaciones.validate_goal(name, target_amount, deadline)
            if errors:
                for error in errors:
                    st.error(error)
            else:
                image_path = None
                try:
                    if image is not None:
                        image_path = images.save_goal_image(image)
                    db.add_goal(
                        name,
                        float(target_amount),
                        deadline.isoformat(),
                        description,
                        image_path,
                    )
                    ui.flash("success", "Meta creada. Empieza a aportar cuando quieras.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"No se pudo crear la meta: {exc}")

    if not goals:
        ideas = "".join(
            ui.chip(f"{emoji} {name}", "success") for emoji, name in GOAL_IDEAS
        )
        ui.empty_state(
            "🌱",
            "Todavía no tienes metas",
            "Ahorrar es más fácil cuando sabes para qué. Crea una meta y define una fecha límite.",
            extra_html=f'<div class="mf-idea-row">{ideas}</div>',
        )
        return

    st.caption(
        "Las aportaciones a metas son un registro de tu ahorro; no descuentan dinero de tus "
        "cuentas automáticamente."
    )
    ui.section(
        "Tus objetivos",
        "Agrega o retira dinero, ajusta la fecha y revisa cuánto necesitas ahorrar cada semana.",
    )

    columns = st.columns(2, gap="medium")
    for index, goal in enumerate(goals):
        with columns[index % 2]:
            st.html(ui.goal_card(goal))
            goal_id = goal["id"]
            saved = float(goal["saved_amount"])

            with st.expander("💸 Aportar o retirar dinero"):
                with st.form(f"mf_goal_money_{goal_id}"):
                    operation = st.radio(
                        "Movimiento",
                        ["Agregar dinero", "Retirar dinero"],
                        horizontal=True,
                        key=f"mf_goal_op_{goal_id}",
                    )
                    amount = st.number_input(
                        "Cantidad",
                        min_value=0.01,
                        value=min(500.0, max(0.01, saved if operation == "Retirar dinero" else 500.0)),
                        step=50.0,
                        format="%.2f",
                        key=f"mf_goal_amount_{goal_id}",
                    )
                    movement_date = st.date_input(
                        "Fecha", value=date.today(), key=f"mf_goal_date_{goal_id}"
                    )
                    note = st.text_input(
                        "Nota (opcional)", key=f"mf_goal_note_{goal_id}"
                    )
                    moved = st.form_submit_button("Registrar movimiento", type="primary")
                if moved:
                    signed_amount = float(amount) if operation == "Agregar dinero" else -float(amount)
                    if signed_amount < 0 and abs(signed_amount) > saved + 0.005:
                        st.error("No puedes retirar más de lo que tienes ahorrado en esta meta.")
                    else:
                        try:
                            db.add_goal_money(
                                goal_id, signed_amount, note, movement_date.isoformat()
                            )
                            ui.flash("success", "Meta actualizada.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

            with st.expander("✏️ Editar / eliminar meta"):
                current_deadline = calculos.parse_date(goal.get("deadline")) or date.today()
                with st.form(f"mf_goal_edit_{goal_id}"):
                    new_name = st.text_input(
                        "Nombre", value=goal["name"], key=f"mf_goal_edit_name_{goal_id}"
                    )
                    new_target = st.number_input(
                        "Objetivo",
                        min_value=0.01,
                        value=float(goal["target_amount"]),
                        step=500.0,
                        format="%.2f",
                        key=f"mf_goal_edit_target_{goal_id}",
                    )
                    new_deadline = st.date_input(
                        "Fecha límite",
                        value=current_deadline,
                        key=f"mf_goal_edit_deadline_{goal_id}",
                    )
                    new_description = st.text_area(
                        "Descripción",
                        value=goal.get("description") or "",
                        key=f"mf_goal_edit_desc_{goal_id}",
                        height=80,
                    )
                    new_image = st.file_uploader(
                        "Reemplazar imagen (opcional)",
                        type=["jpg", "jpeg", "png", "webp"],
                        key=f"mf_goal_edit_image_{goal_id}",
                    )
                    saved_changes = st.form_submit_button("Guardar cambios", type="primary")
                if saved_changes:
                    errors = []
                    if not (new_name or "").strip():
                        errors.append("Escribe un nombre para la meta.")
                    if float(new_target) <= 0:
                        errors.append("El objetivo debe ser mayor que cero.")
                    if errors:
                        for error in errors:
                            st.error(error)
                    else:
                        image_path = goal.get("image_path")
                        try:
                            if new_image is not None:
                                new_path = images.save_goal_image(new_image)
                                old_path = image_path
                                image_path = new_path
                                db.update_goal(
                                    goal_id,
                                    new_name,
                                    float(new_target),
                                    new_deadline.isoformat(),
                                    new_description,
                                    image_path,
                                )
                                images.delete_image(old_path)
                            else:
                                db.update_goal(
                                    goal_id,
                                    new_name,
                                    float(new_target),
                                    new_deadline.isoformat(),
                                    new_description,
                                    image_path,
                                )
                            ui.flash("success", "Meta actualizada.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                st.divider()
                confirm = st.checkbox(
                    "Confirmo que quiero eliminar esta meta y su historial",
                    key=f"mf_goal_delete_check_{goal_id}",
                )
                if st.button(
                    "Eliminar meta",
                    key=f"mf_goal_delete_{goal_id}",
                    disabled=not confirm,
                ):
                    image_path = db.delete_goal(goal_id)
                    images.delete_image(image_path)
                    ui.flash("success", "Meta eliminada.")
                    st.rerun()

            contributions = db.list_goal_contributions(goal_id)
            if contributions:
                with st.expander(f"🧾 Historial de aportes ({len(contributions)})"):
                    rows = []
                    for item in contributions:
                        amount = float(item["amount"])
                        rows.append(
                            [
                                ui.esc(calculos.human_date(item["date"])),
                                ui.chip(
                                    "Aporte" if amount >= 0 else "Retiro",
                                    "success" if amount >= 0 else "warning",
                                ),
                                ui.esc(item.get("note") or "—"),
                                ui.money_html(amount, "positive" if amount >= 0 else "negative", sign=True),
                            ]
                        )
                    ui.render_table(
                        ["Fecha", "Tipo", "Nota", "Monto"],
                        rows,
                        align=["left", "left", "left", "right"],
                    )
