"""Control de deudas, abonos e historial de pagos."""

from datetime import date, timedelta

import streamlit as st

from database import database as db
from utils import calculos, ui, validaciones


def _upcoming_html(debts: list[dict]) -> str:
    pending = [
        debt
        for debt in debts
        if float(debt.get("remaining_amount") or 0) > 0 and debt.get("due_date")
    ]
    pending.sort(key=lambda debt: debt["due_date"])
    items = []
    for debt in pending[:4]:
        days = calculos.days_until(debt["due_date"])
        tone = "mf-negative" if days is not None and days < 0 else "mf-positive"
        items.append(
            '<div class="mf-upcoming-item">'
            '<div class="mf-upcoming-icon">🧾</div>'
            '<div class="mf-upcoming-main">'
            f'<div class="mf-upcoming-title">{ui.esc(debt["name"])}</div>'
            f'<div class="mf-upcoming-meta">{ui.esc(debt.get("creditor") or "Acreedor")} · '
            f'{ui.esc(calculos.due_text(debt["due_date"]))}</div>'
            "</div>"
            f'<div class="mf-upcoming-amount {tone}">'
            f"{ui.esc(calculos.format_money(debt['remaining_amount']))}</div>"
            "</div>"
        )
    return "".join(items)


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Deudas",
        "Registra lo que debes, agenda tus pagos y mira cómo baja tu saldo con cada abono.",
        "🧾",
    )

    debts = db.list_debts()
    total_pending = sum(float(debt["remaining_amount"]) for debt in debts)
    total_paid = sum(float(debt["paid_amount"]) for debt in debts)
    active = [debt for debt in debts if float(debt["remaining_amount"]) > 0.005]
    upcoming = [
        debt
        for debt in active
        if debt.get("due_date") and (calculos.days_until(debt["due_date"]) or 0) <= 30
    ]
    next_debt = min(
        (debt for debt in active if debt.get("due_date")),
        key=lambda debt: debt["due_date"],
        default=None,
    )
    next_text = (
        f"{next_debt['name']} · {calculos.due_text(next_debt['due_date'])}"
        if next_debt
        else "Sin vencimientos pendientes"
    )

    ui.render_kpis(
        [
            {
                "label": "Deuda pendiente",
                "value": calculos.format_money(total_pending),
                "icon": "🧾",
                "sub": f"{len(active)} deuda(s) activa(s)",
                "tone": "danger" if total_pending > 0 else "",
                "accent": total_pending > 0,
            },
            {
                "label": "Total pagado",
                "value": calculos.format_money(total_paid),
                "icon": "✅",
                "sub": "Suma de abonos registrados",
            },
            {
                "label": "Deudas activas",
                "value": str(len(active)),
                "icon": "📋",
                "sub": f"{len(debts)} registradas en total",
            },
            {
                "label": "Próximo vencimiento",
                "value": calculos.human_date(next_debt["due_date"]) if next_debt else "—",
                "icon": "📅",
                "sub": next_text,
            },
        ],
        columns=4,
    )

    if upcoming:
        st.markdown(
            '<div class="mf-note">🔔 Tienes deudas que vencen en los próximos 30 días. '
            "Revisa la lista antes de que pase la fecha.</div>",
            unsafe_allow_html=True,
        )
        st.html(_upcoming_html(upcoming))

    with st.expander("➕ Nueva deuda", expanded=not debts):
        with st.form("mf_debt_create", clear_on_submit=True):
            col1, col2 = st.columns(2)
            name = col1.text_input("Nombre de la deuda", placeholder="Ej. Tarjeta departamental")
            creditor = col2.text_input("Acreedor", placeholder="Banco, tienda, persona...")
            col3, col4 = st.columns(2)
            initial_amount = col3.number_input(
                "Cantidad inicial", min_value=0.01, value=1000.0, step=100.0, format="%.2f"
            )
            interest_rate = col4.number_input(
                "Tasa de interés anual (%)",
                min_value=0.0,
                max_value=100.0,
                value=0.0,
                step=0.5,
                format="%.2f",
                help="Opcional. Sirve como referencia para tu planeación.",
            )
            col5, col6 = st.columns(2)
            minimum_payment = col5.number_input(
                "Pago mínimo", min_value=0.0, value=0.0, step=50.0, format="%.2f"
            )
            due_date = col6.date_input(
                "Fecha de vencimiento", value=date.today() + timedelta(days=30)
            )
            submitted = st.form_submit_button("Guardar deuda", type="primary")
        if submitted:
            errors = validaciones.validate_debt(
                name, creditor, initial_amount, interest_rate, minimum_payment, due_date
            )
            if errors:
                for error in errors:
                    st.error(error)
            else:
                db.add_debt(
                    name,
                    creditor,
                    float(initial_amount),
                    float(interest_rate),
                    float(minimum_payment),
                    due_date.isoformat(),
                )
                ui.flash("success", "Deuda registrada. Ya puedes abonar a ella.")
                st.rerun()

    if not debts:
        ui.empty_state(
            "🪙",
            "Sin deudas registradas",
            "Si tienes una tarjeta, un préstamo o dinero pendiente, regístralo aquí para "
            "darle seguimiento y ver tu progreso de pago.",
        )
        return

    ui.section(
        "Tus deudas",
        "Registra abonos para reducir el saldo. El progreso se actualiza automáticamente.",
    )

    columns = st.columns(2, gap="medium")
    for index, debt in enumerate(debts):
        with columns[index % 2]:
            st.html(ui.debt_card(debt))
            remaining = float(debt["remaining_amount"])
            if remaining > 0.005:
                with st.expander("💵 Registrar abono"):
                    with st.form(f"mf_debt_payment_{debt['id']}"):
                        amount = st.number_input(
                            "Cantidad del abono",
                            min_value=0.01,
                            max_value=max(0.01, remaining),
                            value=min(100.0, max(0.01, remaining)),
                            step=50.0,
                            format="%.2f",
                            key=f"mf_debt_pay_amount_{debt['id']}",
                        )
                        payment_date = st.date_input(
                            "Fecha del abono", value=date.today(), key=f"mf_debt_pay_date_{debt['id']}"
                        )
                        note = st.text_input(
                            "Nota (opcional)", key=f"mf_debt_pay_note_{debt['id']}"
                        )
                        paid = st.form_submit_button("Registrar abono", type="primary")
                    if paid:
                        errors = validaciones.validate_debt_payment(amount, remaining)
                        if errors:
                            for error in errors:
                                st.error(error)
                        else:
                            db.add_debt_payment(
                                debt["id"], float(amount), payment_date.isoformat(), note
                            )
                            ui.flash("success", "Abono registrado. Tu saldo pendiente disminuyó.")
                            st.rerun()
            else:
                st.caption("✅ Esta deuda está pagada. Puedes conservar el historial o eliminarla.")

            with st.expander("✏️ Editar / eliminar"):
                with st.form(f"mf_debt_edit_{debt['id']}"):
                    new_name = st.text_input(
                        "Nombre", value=debt["name"], key=f"mf_debt_edit_name_{debt['id']}"
                    )
                    new_creditor = st.text_input(
                        "Acreedor",
                        value=debt.get("creditor") or "",
                        key=f"mf_debt_edit_creditor_{debt['id']}",
                    )
                    col_a, col_b = st.columns(2)
                    new_interest = col_a.number_input(
                        "Tasa de interés (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=float(debt.get("interest_rate") or 0),
                        step=0.5,
                        key=f"mf_debt_edit_interest_{debt['id']}",
                    )
                    new_minimum = col_b.number_input(
                        "Pago mínimo",
                        min_value=0.0,
                        value=float(debt.get("minimum_payment") or 0),
                        step=50.0,
                        key=f"mf_debt_edit_min_{debt['id']}",
                    )
                    new_due = st.date_input(
                        "Vencimiento",
                        value=calculos.parse_date(debt.get("due_date")) or date.today(),
                        key=f"mf_debt_edit_due_{debt['id']}",
                    )
                    saved = st.form_submit_button("Guardar cambios", type="primary")
                if saved:
                    errors = validaciones.validate_debt(
                        new_name, new_creditor, debt["initial_amount"], new_interest, new_minimum, new_due
                    )
                    if errors:
                        for error in errors:
                            st.error(error)
                    else:
                        db.update_debt(
                            debt["id"],
                            new_name,
                            new_creditor,
                            float(new_interest),
                            float(new_minimum),
                            new_due.isoformat(),
                        )
                        ui.flash("success", "Deuda actualizada.")
                        st.rerun()
                st.divider()
                confirm = st.checkbox(
                    "Confirmo que quiero eliminar esta deuda y su historial",
                    key=f"mf_debt_delete_check_{debt['id']}",
                )
                if st.button(
                    "Eliminar deuda",
                    key=f"mf_debt_delete_{debt['id']}",
                    disabled=not confirm,
                ):
                    db.delete_debt(debt["id"])
                    ui.flash("success", "Deuda eliminada.")
                    st.rerun()

            payments = db.list_debt_payments(debt["id"])
            if payments:
                with st.expander(f"🧾 Historial de abonos ({len(payments)})"):
                    rows = [
                        [
                            ui.esc(calculos.human_date(payment["date"])),
                            ui.money_html(float(payment["amount"]), "positive"),
                            ui.esc(payment.get("note") or "—"),
                        ]
                        for payment in payments
                    ]
                    ui.render_table(
                        ["Fecha", "Abono", "Nota"],
                        rows,
                        align=["left", "right", "left"],
                    )
