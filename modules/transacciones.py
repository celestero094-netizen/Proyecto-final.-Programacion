"""Registro e historial de ingresos, gastos y transferencias."""

from datetime import date

import streamlit as st

from database import database as db
from utils import calculos, exportaciones, ui, validaciones
from utils.constants import PAYMENT_METHODS

TYPE_LABELS = {"gasto": "Gasto", "ingreso": "Ingreso", "transferencia": "Transferencia"}
LABEL_TYPES = {value: key for key, value in TYPE_LABELS.items()}


def _account_label(account: dict) -> str:
    return f"{account['name']} · {calculos.format_money(account['balance'])}"


def _category_label(category: dict) -> str:
    return f"{category['icon']} {category['name']}"


def _add_form(accounts: list[dict]) -> None:
    nonce = st.session_state.setdefault("mf_tx_form_nonce", 0)
    st.caption(
        "Una transferencia mueve dinero entre tus propias cuentas y no se cuenta como ingreso ni gasto."
    )
    selected_label = st.segmented_control(
        "Tipo de movimiento",
        list(LABEL_TYPES.keys()),
        default="Gasto",
        required=True,
        key="mf_tx_type",
    )
    tx_type = LABEL_TYPES.get(selected_label or "Gasto", "gasto")

    col1, col2 = st.columns(2)
    amount = col1.number_input(
        "Monto",
        min_value=0.0,
        value=0.0,
        step=100.0,
        format="%.2f",
        key=f"mf_tx_amount_{nonce}",
    )
    tx_date = col2.date_input(
        "Fecha", value=date.today(), key=f"mf_tx_date_{nonce}"
    )

    category = None
    transfer_account = None
    if tx_type in ("gasto", "ingreso"):
        categories = db.list_categories(tx_type)
        col3, col4 = st.columns(2)
        category = col3.selectbox(
            "Categoría",
            categories,
            format_func=_category_label,
            index=None,
            placeholder="Elige una categoría",
            key=f"mf_tx_category_{nonce}_{tx_type}",
        )
        payment_method = col4.selectbox(
            "Método de pago",
            PAYMENT_METHODS,
            key=f"mf_tx_method_{nonce}_{tx_type}",
        )
        description = st.text_input(
            "Descripción",
            placeholder="Ej. Comida con amigos, quincena, libros...",
            key=f"mf_tx_description_{nonce}",
        )
        account = st.selectbox(
            "Cuenta",
            accounts,
            format_func=_account_label,
            key=f"mf_tx_account_{nonce}",
        )
    else:
        payment_method = "Transferencia"
        description = st.text_input(
            "Descripción (opcional)",
            placeholder="Ej. Paso dinero a mi cuenta de ahorro",
            key=f"mf_tx_description_{nonce}",
        )
        col3, col4 = st.columns(2)
        account = col3.selectbox(
            "Cuenta origen",
            accounts,
            format_func=_account_label,
            key=f"mf_tx_from_{nonce}",
        )
        transfer_account = col4.selectbox(
            "Cuenta destino",
            accounts,
            format_func=_account_label,
            index=1 if len(accounts) > 1 else 0,
            key=f"mf_tx_to_{nonce}",
        )

    if st.button("Guardar movimiento", type="primary", key=f"mf_tx_save_{nonce}"):
        category_id = category["id"] if category else None
        transfer_id = transfer_account["id"] if transfer_account else None
        errors = validaciones.validate_transaction(
            tx_type,
            amount,
            category_id,
            account["id"] if account else None,
            transfer_id,
            tx_date,
        )
        if errors:
            for error in errors:
                st.error(error)
        else:
            db.add_transaction(
                tx_type,
                float(amount),
                category_id,
                description,
                tx_date.isoformat(),
                payment_method,
                account["id"],
                transfer_id,
            )
            st.session_state["mf_tx_form_nonce"] = nonce + 1
            ui.flash("success", "Movimiento guardado. Tus saldos y estadísticas ya están actualizados.")
            st.rerun()


def _filters(accounts: list[dict]):
    col1, col2 = st.columns([1.6, 1])
    search = col1.text_input(
        "Buscar", placeholder="🔍 Descripción o categoría", key="mf_tx_search"
    )
    account_filter = col2.selectbox(
        "Cuenta",
        [None] + accounts,
        format_func=lambda account: "Todas las cuentas"
        if account is None
        else ACCOUNT_LABEL(account),
        key="mf_tx_account_filter",
    )
    col3, col4 = st.columns(2)
    selected_type_labels = col3.multiselect(
        "Tipo de movimiento",
        list(LABEL_TYPES.keys()),
        key="mf_tx_type_filter",
        placeholder="Todos",
    )
    categories = db.list_categories()
    selected_categories = col4.multiselect(
        "Categorías",
        categories,
        format_func=_category_label,
        key="mf_tx_category_filter",
        placeholder="Todas",
    )
    use_dates = st.checkbox("Filtrar por rango de fechas", key="mf_tx_use_dates")
    start = end = None
    if use_dates:
        default_start = date.today().replace(day=1)
        col5, col6 = st.columns(2)
        start = col5.date_input(
            "Desde", value=default_start, key="mf_tx_start_date"
        )
        end = col6.date_input("Hasta", value=date.today(), key="mf_tx_end_date")
        if start > end:
            st.warning("La fecha inicial es posterior a la final; se invertirán.")
            start, end = end, start
    type_filter = [LABEL_TYPES[label] for label in selected_type_labels]
    category_ids = [category["id"] for category in selected_categories]
    return {
        "search": search,
        "account_filter": account_filter,
        "type_filter": type_filter,
        "category_ids": category_ids,
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
    }


def ACCOUNT_LABEL(account: dict) -> str:  # noqa: N802 - ayudante local legible
    return account["name"]


def _transactions_table(transactions: list[dict]) -> None:
    rows = []
    for tx in transactions:
        is_transfer = tx["type"] == "transferencia"
        type_chip = (
            ui.chip("Transferencia")
            if is_transfer
            else ui.chip(
                "Ingreso" if tx["type"] == "ingreso" else "Gasto",
                "success" if tx["type"] == "ingreso" else "danger",
            )
        )
        if is_transfer:
            category_text = "—"
            account_text = f"{tx['account_name']} → {tx['transfer_account_name']}"
            amount_html = ui.money_html(float(tx["amount"]), "neutral")
        else:
            category_text = f"{tx.get('category_icon') or ''} {tx['category_name'] or '—'}"
            account_text = tx["account_name"]
            amount_html = ui.money_html(
                float(tx["amount"]),
                "positive" if tx["type"] == "ingreso" else "negative",
                sign=True,
            )
        rows.append(
            [
                ui.esc(calculos.human_date(tx["date"])),
                type_chip,
                ui.esc(category_text),
                ui.esc(tx.get("description") or "—"),
                ui.esc(account_text),
                ui.esc(tx.get("payment_method") or "—"),
                amount_html,
            ]
        )
    ui.render_table(
        ["Fecha", "Tipo", "Categoría", "Descripción", "Cuenta", "Método", "Monto"],
        rows,
        align=["left", "left", "left", "left", "left", "left", "right"],
        empty_text="No hay movimientos que coincidan con los filtros.",
    )


def _edit_section(transactions: list[dict], accounts: list[dict]) -> None:
    if not transactions:
        st.caption("Registra movimientos para poder editarlos aquí.")
        return
    nonce = st.session_state.setdefault("mf_tx_mgmt_nonce", 0)
    by_id = {tx["id"]: tx for tx in transactions}
    selected_id = st.selectbox(
        "Elige un movimiento",
        list(by_id.keys()),
        format_func=lambda tx_id: (
            f"{calculos.human_date(by_id[tx_id]['date'])} · "
            f"{TYPE_LABELS.get(by_id[tx_id]['type'], '')} · "
            f"{by_id[tx_id].get('description') or by_id[tx_id].get('category_name') or 'Movimiento'} · "
            f"{calculos.format_money(by_id[tx_id]['amount'])}"
        ),
        key=f"mf_tx_manage_select_{nonce}",
    )
    tx = by_id[selected_id]
    tx_id = tx["id"]
    current_type = tx["type"]

    type_labels = list(LABEL_TYPES.keys())
    current_label = TYPE_LABELS.get(current_type, "Gasto")
    selected_label = st.selectbox(
        "Tipo",
        type_labels,
        index=type_labels.index(current_label) if current_label in type_labels else 0,
        key=f"mf_tx_edit_type_{tx_id}",
    )
    tx_type = LABEL_TYPES[selected_label]
    col1, col2 = st.columns(2)
    amount = col1.number_input(
        "Monto",
        min_value=0.01,
        value=float(tx["amount"]),
        step=50.0,
        format="%.2f",
        key=f"mf_tx_edit_amount_{tx_id}",
    )
    tx_date = col2.date_input(
        "Fecha",
        value=calculos.parse_date(tx["date"]) or date.today(),
        key=f"mf_tx_edit_date_{tx_id}",
    )
    category = None
    transfer_account = None
    if tx_type in ("gasto", "ingreso"):
        categories = db.list_categories(tx_type)
        category = st.selectbox(
            "Categoría",
            categories,
            format_func=_category_label,
            index=next(
                (
                    i
                    for i, item in enumerate(categories)
                    if item["id"] == tx.get("category_id")
                ),
                0,
            ),
            key=f"mf_tx_edit_category_{tx_id}_{tx_type}",
        )
        payment_method = st.selectbox(
            "Método de pago",
            PAYMENT_METHODS,
            index=PAYMENT_METHODS.index(tx["payment_method"])
            if tx.get("payment_method") in PAYMENT_METHODS
            else 0,
            key=f"mf_tx_edit_method_{tx_id}",
        )
        description = st.text_input(
            "Descripción", value=tx.get("description") or "", key=f"mf_tx_edit_desc_{tx_id}"
        )
        account = st.selectbox(
            "Cuenta",
            accounts,
            format_func=_account_label,
            index=next(
                (i for i, item in enumerate(accounts) if item["id"] == tx["account_id"]), 0
            ),
            key=f"mf_tx_edit_account_{tx_id}",
        )
    else:
        payment_method = "Transferencia"
        description = st.text_input(
            "Descripción", value=tx.get("description") or "", key=f"mf_tx_edit_desc_{tx_id}"
        )
        col3, col4 = st.columns(2)
        account = col3.selectbox(
            "Cuenta origen",
            accounts,
            format_func=_account_label,
            index=next(
                (i for i, item in enumerate(accounts) if item["id"] == tx["account_id"]), 0
            ),
            key=f"mf_tx_edit_account_{tx_id}",
        )
        transfer_account = col4.selectbox(
            "Cuenta destino",
            accounts,
            format_func=_account_label,
            index=next(
                (
                    i
                    for i, item in enumerate(accounts)
                    if item["id"] == tx.get("transfer_account_id")
                ),
                1 if len(accounts) > 1 else 0,
            ),
            key=f"mf_tx_edit_transfer_{tx_id}",
        )

    if st.button("Guardar cambios", type="primary", key=f"mf_tx_edit_save_{tx_id}"):
        category_id = category["id"] if category else None
        transfer_id = transfer_account["id"] if transfer_account else None
        errors = validaciones.validate_transaction(
            tx_type,
            amount,
            category_id,
            account["id"] if account else None,
            transfer_id,
            tx_date,
        )
        if errors:
            for error in errors:
                st.error(error)
        else:
            db.update_transaction(
                tx_id,
                tx_type,
                float(amount),
                category_id,
                description,
                tx_date.isoformat(),
                payment_method,
                account["id"],
                transfer_id,
            )
            ui.flash("success", "Movimiento actualizado.")
            st.rerun()

    st.divider()
    confirm = st.checkbox(
        "Confirmo que quiero eliminar este movimiento",
        key=f"mf_tx_delete_check_{tx_id}",
    )
    if st.button(
        "Eliminar movimiento",
        key=f"mf_tx_delete_{tx_id}",
        disabled=not confirm,
    ):
        db.delete_transaction(tx_id)
        st.session_state["mf_tx_mgmt_nonce"] = nonce + 1
        ui.flash("success", "Movimiento eliminado.")
        st.rerun()


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Movimientos",
        "Cada ingreso y gasto que registras actualiza tu saldo, tus presupuestos y tus estadísticas.",
        "💸",
    )

    accounts = db.list_accounts()
    if not accounts:
        ui.empty_state(
            "🏦",
            "Primero necesitas una cuenta",
            "Crea una cuenta (puede ser Efectivo) para poder registrar ingresos, gastos y transferencias.",
            "Ir a cuentas",
            "/cuentas",
        )
        return

    tab_add, tab_history = st.tabs(["➕ Registrar movimiento", "📜 Historial"])

    with tab_add:
        _add_form(accounts)

    with tab_history:
        filters = _filters(accounts)
        transactions = db.list_transactions(
            start=filters["start"],
            end=filters["end"],
            type_filter=filters["type_filter"] or None,
            category_ids=filters["category_ids"] or None,
            account_id=filters["account_filter"]["id"] if filters["account_filter"] else None,
            search=filters["search"],
            limit=500,
        )
        filtered_totals = {"income": 0.0, "expenses": 0.0}
        for tx in transactions:
            if tx["type"] == "ingreso":
                filtered_totals["income"] += float(tx["amount"])
            elif tx["type"] == "gasto":
                filtered_totals["expenses"] += float(tx["amount"])
        ui.render_kpis(
            [
                {
                    "label": "Movimientos",
                    "value": str(len(transactions)),
                    "icon": "📜",
                    "sub": "Según tus filtros actuales",
                },
                {
                    "label": "Ingresos",
                    "value": calculos.format_money(filtered_totals["income"]),
                    "icon": "📈",
                    "sub": "Sin contar transferencias",
                },
                {
                    "label": "Gastos",
                    "value": calculos.format_money(filtered_totals["expenses"]),
                    "icon": "🛍️",
                    "sub": "Sin contar transferencias",
                },
            ],
            columns=3,
        )

        if transactions:
            export_all = db.list_transactions(
                start=filters["start"],
                end=filters["end"],
                type_filter=filters["type_filter"] or None,
                category_ids=filters["category_ids"] or None,
                account_id=filters["account_filter"]["id"]
                if filters["account_filter"]
                else None,
                search=filters["search"],
            )
            st.download_button(
                "⬇️ Descargar CSV de estos movimientos",
                data=exportaciones.transactions_csv(export_all),
                file_name=f"myfinance_movimientos_{calculos.today_iso()}.csv",
                mime="text/csv",
                key="mf_tx_download",
            )

        _transactions_table(transactions)

        with st.expander("✏️ Editar o eliminar un movimiento"):
            recent = db.list_transactions(limit=200)
            _edit_section(recent, accounts)
