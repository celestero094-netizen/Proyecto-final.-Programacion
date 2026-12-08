"""Validaciones de formularios y datos financieros."""

from __future__ import annotations

from datetime import date

from utils.calculos import parse_date
from utils.constants import ACCOUNT_TYPES, PAYMENT_METHODS, TRANSACTION_TYPES


def validate_amount(value, field: str = "La cantidad") -> list[str]:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return [f"{field} debe ser un número."]
    if amount <= 0:
        return [f"{field} debe ser mayor que cero."]
    if amount > 1_000_000_000:
        return [f"{field} es demasiado grande."]
    return []


def validate_account(name: str, account_type: str) -> list[str]:
    errors: list[str] = []
    if not (name or "").strip():
        errors.append("Escribe un nombre para la cuenta.")
    if account_type not in ACCOUNT_TYPES:
        errors.append("Selecciona un tipo de cuenta válido.")
    return errors


def validate_transaction(
    tx_type: str,
    amount,
    category_id: int | None,
    account_id: int | None,
    transfer_account_id: int | None,
    tx_date,
) -> list[str]:
    errors: list[str] = []
    if tx_type not in TRANSACTION_TYPES:
        errors.append("Selecciona un tipo de movimiento válido.")
    errors.extend(validate_amount(amount, "El monto"))
    if not tx_date:
        errors.append("Selecciona una fecha.")
    if account_id is None:
        errors.append("Selecciona una cuenta.")
    if tx_type in ("ingreso", "gasto"):
        if category_id is None:
            errors.append("Selecciona una categoría.")
        if tx_type not in ("ingreso", "gasto"):
            errors.append("Tipo de movimiento inválido.")
    if tx_type == "transferencia":
        if transfer_account_id is None:
            errors.append("Selecciona la cuenta destino.")
        elif account_id is not None and transfer_account_id == account_id:
            errors.append("La cuenta origen y destino deben ser diferentes.")
    return errors


def validate_budget(amount) -> list[str]:
    errors = validate_amount(amount, "El presupuesto")
    try:
        if float(amount) > 100_000_000:
            errors.append("El presupuesto es demasiado grande.")
    except (TypeError, ValueError):
        pass
    return errors


def validate_goal(name: str, target_amount, deadline) -> list[str]:
    errors: list[str] = []
    if not (name or "").strip():
        errors.append("Escribe un nombre para la meta.")
    errors.extend(validate_amount(target_amount, "La cantidad objetivo"))
    parsed_deadline = parse_date(deadline)
    if parsed_deadline is None:
        errors.append("Selecciona una fecha límite.")
    elif parsed_deadline < date.today():
        errors.append("La fecha límite debe ser hoy o una fecha futura.")
    return errors


def validate_debt(
    name: str,
    creditor: str,
    initial_amount,
    interest_rate,
    minimum_payment,
    due_date,
) -> list[str]:
    errors: list[str] = []
    if not (name or "").strip():
        errors.append("Escribe un nombre para la deuda.")
    if not (creditor or "").strip():
        errors.append("Escribe el nombre del acreedor.")
    errors.extend(validate_amount(initial_amount, "La cantidad inicial"))
    try:
        rate = float(interest_rate)
        if rate < 0 or rate > 100:
            errors.append("La tasa de interés debe estar entre 0 y 100.")
    except (TypeError, ValueError):
        errors.append("La tasa de interés debe ser un número.")
    try:
        minimum = float(minimum_payment)
        if minimum < 0:
            errors.append("El pago mínimo no puede ser negativo.")
    except (TypeError, ValueError):
        errors.append("El pago mínimo debe ser un número.")
    if due_date is not None and not parse_date(due_date):
        errors.append("La fecha de vencimiento no es válida.")
    return errors


def validate_debt_payment(amount, remaining: float) -> list[str]:
    errors = validate_amount(amount, "El abono")
    try:
        value = float(amount)
        if value > float(remaining) + 0.005:
            errors.append("El abono no puede ser mayor que el saldo pendiente.")
    except (TypeError, ValueError):
        pass
    return errors


def validate_event(title: str, amount, event_date) -> list[str]:
    errors: list[str] = []
    if not (title or "").strip():
        errors.append("Escribe un título para el evento.")
    try:
        value = float(amount)
        if value < 0:
            errors.append("La cantidad no puede ser negativa.")
    except (TypeError, ValueError):
        errors.append("La cantidad debe ser un número.")
    if parse_date(event_date) is None:
        errors.append("Selecciona una fecha válida.")
    return errors


def validate_payment_method(method: str) -> list[str]:
    return [] if method in PAYMENT_METHODS else ["Selecciona un método de pago válido."]
