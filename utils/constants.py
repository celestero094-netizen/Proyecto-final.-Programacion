"""Constantes de dominio de MyFinance."""

APP_NAME = "MyFinance"
APP_TAGLINE = "Tus finanzas, tus reglas"
DEFAULT_USER_ID = 1

ACCOUNT_TYPES = [
    "Efectivo",
    "Cuenta bancaria",
    "Tarjeta de débito",
    "Tarjeta de crédito",
    "Cuenta de ahorro",
]

ACCOUNT_ICONS = {
    "Efectivo": "💵",
    "Cuenta bancaria": "🏦",
    "Tarjeta de débito": "💳",
    "Tarjeta de crédito": "💳",
    "Cuenta de ahorro": "🐷",
}

PAYMENT_METHODS = [
    "Efectivo",
    "Tarjeta de débito",
    "Tarjeta de crédito",
    "Transferencia",
    "Otro",
]

TRANSACTION_TYPES = {
    "ingreso": "Ingreso",
    "gasto": "Gasto",
    "transferencia": "Transferencia",
}

EXPENSE_CATEGORIES = [
    ("Alimentación", "🍽️", "#F97316"),
    ("Transporte", "🚌", "#3B82F6"),
    ("Educación", "🎓", "#6366F1"),
    ("Vivienda", "🏠", "#0EA5E9"),
    ("Servicios", "💡", "#F59E0B"),
    ("Salud", "🩺", "#EF4444"),
    ("Entretenimiento", "🎬", "#EC4899"),
    ("Ropa", "👕", "#8B5CF6"),
    ("Suscripciones", "📱", "#14B8A6"),
    ("Compras personales", "🛍️", "#F43F5E"),
    ("Otros", "✨", "#64748B"),
]

INCOME_CATEGORIES = [
    ("Salario", "💼", "#16A34A"),
    ("Becas", "🎓", "#0EA5E9"),
    ("Negocios", "📈", "#6366F1"),
    ("Ventas", "🏷️", "#F59E0B"),
    ("Apoyo familiar", "🤝", "#EC4899"),
    ("Inversiones", "💹", "#14B8A6"),
    ("Otros", "✨", "#64748B"),
]

ESSENTIAL_CATEGORIES = {
    "Alimentación",
    "Transporte",
    "Educación",
    "Vivienda",
    "Servicios",
    "Salud",
}

NON_ESSENTIAL_CATEGORIES = {
    "Entretenimiento",
    "Ropa",
    "Suscripciones",
    "Compras personales",
}

EVENT_TYPES = [
    ("Pago de servicio", "💡"),
    ("Tarjeta de crédito", "💳"),
    ("Deuda", "🧾"),
    ("Colegiatura", "🎓"),
    ("Suscripción", "📱"),
    ("Ingreso programado", "💰"),
    ("Ahorro programado", "🎯"),
    ("Otro", "📌"),
]

EVENT_ICONS = dict(EVENT_TYPES)

MONTHS_ES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

MONTHS_ABBR = [
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
]

# Alias usado por utils/calculos.py
MONTH_ABBR = MONTHS_ABBR

WEEKDAYS_ES = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

GOAL_IDEAS = [
    ("🛟", "Fondo de emergencia"),
    ("💻", "Comprar una computadora"),
    ("✈️", "Viajar"),
    ("📱", "Comprar un teléfono"),
    ("🎓", "Universidad"),
    ("🚗", "Automóvil"),
]

PERIOD_PRESETS = ["Esta semana", "Este mes", "Este año", "Personalizado"]
