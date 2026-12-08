"""MyFinance — Tus finanzas, tus reglas.

Punto de entrada de la aplicación Streamlit.
Ejecuta:  streamlit run app.py
"""

import streamlit as st

from database import database as db
from modules import (
    ahorros,
    calendario,
    consejos,
    cuentas,
    dashboard,
    deudas,
    estadisticas,
    exportar,
    personalizacion,
    presupuestos,
    transacciones,
)
from utils import ui

st.set_page_config(
    page_title="MyFinance · Tus finanzas, tus reglas",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

db.init_db()
prefs = db.get_preferences()
st.session_state["mf_prefs"] = prefs
ui.inject_styles(prefs)

logo_path = ui.sidebar_logo(prefs)
if logo_path:
    st.logo(logo_path, size="large")

pages = {
    "Principal": [
        st.Page(
            dashboard.render,
            title="Dashboard",
            icon="🏠",
            url_path="dashboard",
            default=True,
        ),
        st.Page(
            estadisticas.render,
            title="Estadísticas",
            icon="📊",
            url_path="estadisticas",
        ),
        st.Page(
            consejos.render,
            title="Bienestar",
            icon="🌿",
            url_path="bienestar",
        ),
    ],
    "Gestión": [
        st.Page(
            transacciones.render,
            title="Movimientos",
            icon="💸",
            url_path="movimientos",
        ),
        st.Page(cuentas.render, title="Cuentas", icon="🏦", url_path="cuentas"),
        st.Page(
            presupuestos.render,
            title="Presupuestos",
            icon="🧮",
            url_path="presupuestos",
        ),
        st.Page(ahorros.render, title="Metas", icon="🎯", url_path="metas"),
        st.Page(deudas.render, title="Deudas", icon="🧾", url_path="deudas"),
        st.Page(
            calendario.render,
            title="Calendario",
            icon="📅",
            url_path="calendario",
        ),
    ],
    "Tu espacio": [
        st.Page(
            personalizacion.render,
            title="Personalizar",
            icon="🎨",
            url_path="personalizar",
        ),
        st.Page(
            exportar.render,
            title="Exportar",
            icon="📤",
            url_path="exportar",
        ),
    ],
}

page = st.navigation(pages, position="sidebar")
page.run()

with st.sidebar:
    ui.sidebar_balance(db.total_balance(), len(db.list_accounts()))
    st.html(
        '<div class="mf-side-foot">MyFinance<br>Tus finanzas, tus reglas.</div>'
    )
