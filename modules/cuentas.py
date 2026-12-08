"""Cuentas personales: alta, edición, borrado y saldos calculados."""

import streamlit as st

from database import database as db
from utils import calculos, theme, ui, validaciones
from utils.constants import ACCOUNT_TYPES


def _account_form_values(prefix: str, account: dict | None = None):
    name = st.text_input(
        "Nombre de la cuenta",
        value=account["name"] if account else "",
        placeholder="Ej. Cuenta nómina, Efectivo, Ahorro viaje",
        key=f"{prefix}_name",
    )
    col1, col2 = st.columns(2)
    account_type = col1.selectbox(
        "Tipo de cuenta",
        ACCOUNT_TYPES,
        index=ACCOUNT_TYPES.index(account["type"]) if account and account["type"] in ACCOUNT_TYPES else 0,
        key=f"{prefix}_type",
    )
    initial_balance = col2.number_input(
        "Saldo inicial",
        value=float(account["initial_balance"]) if account else 0.0,
        step=100.0,
        format="%.2f",
        key=f"{prefix}_initial",
        help="El saldo que ya tenías en esta cuenta antes de empezar a registrar movimientos.",
    )
    color = st.color_picker(
        "Color de la cuenta",
        value=theme.normalize_hex(account["color"]) if account else ui.current_prefs()["primary_color"],
        key=f"{prefix}_color",
    )
    return name, account_type, initial_balance, color


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Cuentas",
        "Tu dinero repartido en efectivo, banco, débito, crédito o ahorro.",
        "🏦",
    )

    accounts = db.list_accounts()
    total = sum(float(account["balance"]) for account in accounts)
    movements = sum(int(account["movement_count"]) for account in accounts)
    ui.render_kpis(
        [
            {
                "label": "Saldo total",
                "value": calculos.format_money(total),
                "icon": "💳",
                "sub": "Suma de todas tus cuentas",
                "accent": True,
            },
            {
                "label": "Cuentas activas",
                "value": str(len(accounts)),
                "icon": "🏦",
                "sub": "Efectivo, banco, tarjetas y ahorro",
            },
            {
                "label": "Movimientos asociados",
                "value": str(movements),
                "icon": "🔁",
                "sub": "Incluye transferencias entre cuentas",
            },
        ],
        columns=3,
    )

    with st.expander("➕ Nueva cuenta", expanded=not accounts):
        with st.form("mf_account_create", clear_on_submit=True):
            name, account_type, initial_balance, color = _account_form_values("mf_new_acc")
            submitted = st.form_submit_button("Guardar cuenta", type="primary")
        if submitted:
            errors = validaciones.validate_account(name, account_type)
            if errors:
                for error in errors:
                    st.error(error)
            else:
                db.add_account(name, account_type, float(initial_balance), color)
                ui.flash("success", "Cuenta creada. Ya puedes registrar movimientos.")
                st.rerun()

    if not accounts:
        ui.empty_state(
            "🏦",
            "Aún no tienes cuentas",
            "Crea tu primera cuenta para empezar a registrar ingresos, gastos y transferencias. "
            "Puedes empezar con una cuenta de efectivo.",
        )
        return

    ui.section(
        "Tus cuentas",
        "Los saldos se calculan automáticamente con tus movimientos. Las transferencias no cuentan como ingreso ni gasto.",
    )

    columns = st.columns(2, gap="medium")
    for index, account in enumerate(accounts):
        with columns[index % 2]:
            st.html(ui.account_card(account))
            with st.expander("✏️ Editar / eliminar cuenta"):
                with st.form(f"mf_account_edit_{account['id']}"):
                    name, account_type, initial_balance, color = _account_form_values(
                        f"mf_edit_acc_{account['id']}", account
                    )
                    saved = st.form_submit_button("Guardar cambios", type="primary")
                if saved:
                    errors = validaciones.validate_account(name, account_type)
                    if errors:
                        for error in errors:
                            st.error(error)
                    else:
                        db.update_account(
                            account["id"],
                            name,
                            account_type,
                            float(initial_balance),
                            color,
                        )
                        ui.flash("success", "Cuenta actualizada.")
                        st.rerun()

                st.divider()
                movement_count = int(account.get("movement_count") or 0)
                if movement_count > 0:
                    st.caption(
                        f"Esta cuenta tiene {movement_count} movimiento(s) asociado(s). "
                        "Para eliminarla, primero elimina o reasigna esos movimientos."
                    )
                else:
                    confirm = st.checkbox(
                        "Confirmo que quiero eliminar esta cuenta",
                        key=f"mf_delete_acc_check_{account['id']}",
                    )
                    if st.button(
                        "Eliminar cuenta",
                        key=f"mf_delete_acc_{account['id']}",
                        disabled=not confirm,
                    ):
                        ok, message = db.delete_account(account["id"])
                        if ok:
                            ui.flash("success", message)
                            st.rerun()
                        else:
                            st.error(message)
