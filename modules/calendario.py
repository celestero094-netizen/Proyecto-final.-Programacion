"""Calendario financiero: eventos, vencimientos y próximos pagos."""

from __future__ import annotations

import calendar as pycalendar
from datetime import date, timedelta

import streamlit as st

from database import database as db
from utils import calculos, ui
from utils.constants import EVENT_ICONS, EVENT_TYPES, WEEKDAYS_ES

EVENT_TYPE_NAMES = [name for name, _ in EVENT_TYPES]


def _shift_month(delta: int) -> None:
    current = st.session_state.get("mf_calendar_month", calculos.month_key())
    st.session_state["mf_calendar_month"] = calculos.shift_month(current, delta)


def _go_today() -> None:
    st.session_state["mf_calendar_month"] = calculos.month_key()


def _calendar_html(month: str, events: list[dict], debts: list[dict]) -> str:
    year, mon = [int(part) for part in month.split("-")]
    weeks = pycalendar.Calendar(firstweekday=0).monthdatescalendar(year, mon)
    today = date.today()
    by_date: dict[str, list[tuple[str, dict]]] = {}
    for event in events:
        by_date.setdefault(event["date"], []).append(("event", event))
    for debt in debts:
        due = debt.get("due_date")
        if due:
            by_date.setdefault(due, []).append(("debt", debt))

    cells = []
    for week in weeks:
        for day in week:
            classes = ["mf-cal-day"]
            if day.month != mon:
                classes.append("out")
            if day == today:
                classes.append("today")
            items = by_date.get(day.isoformat(), [])
            chips = []
            for kind, item in items[:2]:
                if kind == "event":
                    icon = EVENT_ICONS.get(item.get("event_type"), "📌")
                    title = item.get("title", "")
                    chips.append(
                        f'<div class="mf-cal-event" title="{ui.esc(title)}">'
                        f'{ui.esc(icon)} {ui.esc(title)}</div>'
                    )
                else:
                    title = f"Deuda: {item.get('name', '')}"
                    chips.append(
                        f'<div class="mf-cal-event debt" title="{ui.esc(title)}">'
                        f"🧾 {ui.esc(title)}</div>"
                    )
            if len(items) > 2:
                chips.append(f'<div class="mf-cal-more">+{len(items) - 2} más</div>')
            cells.append(
                f'<div class="{" ".join(classes)}">'
                f'<span class="mf-cal-num">{day.day}</span>{"".join(chips)}</div>'
            )

    weekdays = "".join(
        f'<div class="mf-cal-weekday">{ui.esc(day)}</div>' for day in WEEKDAYS_ES
    )
    return (
        '<div class="mf-calendar">'
        f'<div class="mf-cal-weekdays">{weekdays}</div>'
        f'<div class="mf-cal-grid">{"".join(cells)}</div>'
        "</div>"
    )


def _upcoming_rows(events: list[dict], debts: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for event in events:
        rows.append(
            {
                "date": event["date"],
                "icon": EVENT_ICONS.get(event.get("event_type"), "📌"),
                "title": event.get("title", ""),
                "meta": event.get("event_type", ""),
                "amount": float(event.get("amount") or 0),
                "is_debt": False,
            }
        )
    today = date.today()
    limit = today + timedelta(days=45)
    for debt in debts:
        due = calculos.parse_date(debt.get("due_date"))
        if not due or float(debt.get("remaining_amount") or 0) <= 0:
            continue
        if today <= due <= limit:
            rows.append(
                {
                    "date": due.isoformat(),
                    "icon": "🧾",
                    "title": debt.get("name", ""),
                    "meta": f"Deuda · {debt.get('creditor') or 'Acreedor'}",
                    "amount": float(debt.get("minimum_payment") or 0)
                    or float(debt.get("remaining_amount") or 0),
                    "is_debt": True,
                }
            )
    rows.sort(key=lambda item: item["date"])
    return rows


def _upcoming_html(rows: list[dict]) -> str:
    items = []
    for row in rows[:8]:
        amount = row["amount"]
        items.append(
            '<div class="mf-upcoming-item">'
            f'<div class="mf-upcoming-icon">{ui.esc(row["icon"])}</div>'
            '<div class="mf-upcoming-main">'
            f'<div class="mf-upcoming-title">{ui.esc(row["title"])}</div>'
            f'<div class="mf-upcoming-meta">{ui.esc(row["meta"])} · '
            f'{ui.esc(calculos.human_date(row["date"]))} · '
            f'{ui.esc(calculos.due_text(row["date"]))}</div>'
            "</div>"
            + (
                f'<div class="mf-upcoming-amount">{ui.esc(calculos.format_money(amount))}</div>'
                if amount > 0
                else ""
            )
            + "</div>"
        )
    return "".join(items)


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Calendario financiero",
        "Organiza pagos, suscripciones, colegiaturas e ingresos programados en un solo lugar.",
        "📅",
    )

    if "mf_calendar_month" not in st.session_state:
        st.session_state["mf_calendar_month"] = calculos.month_key()
    month = st.session_state["mf_calendar_month"]
    month_text = calculos.month_label(month, capitalize=True)

    events = db.list_events(month=month)
    debts = db.list_debts()
    debts_in_month = [
        debt for debt in debts if (debt.get("due_date") or "").startswith(month)
    ]

    nav1, nav2, nav3, title_col = st.columns([0.45, 0.85, 0.45, 4.2])
    nav1.button(
        "‹",
        key="mf_calendar_prev",
        on_click=_shift_month,
        args=(-1,),
        width="stretch",
        help="Mes anterior",
    )
    nav2.button("Hoy", key="mf_calendar_today", on_click=_go_today, width="stretch")
    nav3.button(
        "›",
        key="mf_calendar_next",
        on_click=_shift_month,
        args=(1,),
        width="stretch",
        help="Mes siguiente",
    )
    with title_col:
        st.html(
            f'<div class="mf-cal-title">{ui.esc(month_text)}</div>'
            f'<div class="mf-page-head" style="margin:0;"><p style="margin:0;font-size:.78rem;">'
            f"{len(events)} evento(s) · {len(debts_in_month)} vencimiento(s) de deuda</p></div>"
        )

    calendar_col, upcoming_col = st.columns([2.25, 1], gap="large")
    with calendar_col:
        st.html(_calendar_html(month, events, debts_in_month))
        if not events and not debts_in_month:
            st.caption("No hay eventos en este mes. Agrega uno con el formulario de abajo.")

    with upcoming_col:
        ui.section("Próximos pagos", "Siguientes 45 días")
        upcoming_events = db.upcoming_events(45)
        upcoming_rows = _upcoming_rows(upcoming_events, debts)
        if upcoming_rows:
            st.html(_upcoming_html(upcoming_rows))
        else:
            st.html(
                '<div class="mf-mini-empty">Sin pagos ni eventos próximos.<br>'
                "Añade compromisos para verlos aquí.</div>"
            )

    with st.expander("➕ Agregar evento financiero"):
        with st.form("mf_event_create", clear_on_submit=True):
            title = st.text_input(
                "Título", placeholder="Ej. Pago de internet, colegiatura, suscripción..."
            )
            col1, col2 = st.columns(2)
            event_type = col1.selectbox("Tipo de evento", EVENT_TYPE_NAMES)
            amount = col2.number_input(
                "Cantidad (opcional)",
                min_value=0.0,
                value=0.0,
                step=50.0,
                format="%.2f",
            )
            event_date = st.date_input("Fecha", value=date.today())
            notes = st.text_area("Notas (opcional)", height=70)
            submitted = st.form_submit_button("Guardar evento", type="primary")
        if submitted:
            if not (title or "").strip():
                st.error("Escribe un título para el evento.")
            elif amount < 0:
                st.error("La cantidad no puede ser negativa.")
            else:
                db.add_event(
                    title,
                    event_type,
                    float(amount),
                    event_date.isoformat(),
                    notes,
                )
                st.session_state["mf_calendar_month"] = calculos.month_key(event_date)
                ui.flash("success", "Evento agregado al calendario.")
                st.rerun()

    with st.expander("✏️ Editar o eliminar un evento de este mes"):
        if not events:
            st.caption("Este mes no tiene eventos editables.")
        else:
            nonce = st.session_state.setdefault("mf_event_mgmt_nonce", 0)
            by_id = {event["id"]: event for event in events}
            selected_id = st.selectbox(
                "Evento",
                list(by_id.keys()),
                format_func=lambda event_id: (
                    f"{calculos.human_date(by_id[event_id]['date'])} · "
                    f"{by_id[event_id]['title']}"
                ),
                key=f"mf_event_manage_{nonce}",
            )
            event = by_id[selected_id]
            with st.form(f"mf_event_edit_{event['id']}"):
                new_title = st.text_input("Título", value=event["title"])
                col1, col2 = st.columns(2)
                type_index = (
                    EVENT_TYPE_NAMES.index(event["event_type"])
                    if event["event_type"] in EVENT_TYPE_NAMES
                    else 0
                )
                new_type = col1.selectbox(
                    "Tipo", EVENT_TYPE_NAMES, index=type_index
                )
                new_amount = col2.number_input(
                    "Cantidad",
                    min_value=0.0,
                    value=float(event.get("amount") or 0),
                    step=50.0,
                    format="%.2f",
                )
                new_date = st.date_input(
                    "Fecha",
                    value=calculos.parse_date(event["date"]) or date.today(),
                )
                new_notes = st.text_area("Notas", value=event.get("notes") or "", height=70)
                saved = st.form_submit_button("Guardar cambios", type="primary")
            if saved:
                if not (new_title or "").strip():
                    st.error("Escribe un título para el evento.")
                else:
                    db.update_event(
                        event["id"],
                        new_title,
                        new_type,
                        float(new_amount),
                        new_date.isoformat(),
                        new_notes,
                    )
                    st.session_state["mf_calendar_month"] = calculos.month_key(new_date)
                    ui.flash("success", "Evento actualizado.")
                    st.rerun()
            st.divider()
            confirm = st.checkbox(
                "Confirmo que quiero eliminar este evento",
                key=f"mf_event_delete_check_{event['id']}",
            )
            if st.button(
                "Eliminar evento",
                key=f"mf_event_delete_{event['id']}",
                disabled=not confirm,
            ):
                db.delete_event(event["id"])
                st.session_state["mf_event_mgmt_nonce"] = nonce + 1
                ui.flash("success", "Evento eliminado.")
                st.rerun()
