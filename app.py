"""FitCheck — Tu armario, tu estilo.

Punto de entrada de la aplicación Streamlit.
Ejecuta:  streamlit run app.py
"""

import streamlit as st

from core import db, ui
from core.images import ensure_dirs
from views import builder, home, inspiration, recommender, stats, wardrobe

st.set_page_config(
    page_title="FitCheck · Tu armario, tu estilo",
    page_icon="👗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Preparar datos, carpetas y estilos antes de montar la navegación.
db.init_db()
ensure_dirs()
ui.inject_css()

with st.sidebar:
    st.markdown(
        """
        <div class="fc-brand">
            <span class="fc-brand-name">👗 FitCheck</span>
            <span class="fc-brand-tag">Tu armario, tu estilo</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

pages = [
    st.Page(home.render, title="Inicio", icon="🏠", url_path="inicio", default=True),
    st.Page(wardrobe.render, title="Mi armario", icon="👚", url_path="armario"),
    st.Page(builder.render, title="Crea tu outfit", icon="✨", url_path="creador"),
    st.Page(recommender.render, title="Recomendador", icon="🔮", url_path="recomendador"),
    st.Page(inspiration.render, title="Recrea tu inspiración", icon="📌", url_path="inspiracion"),
    st.Page(stats.render, title="Estadísticas", icon="📊", url_path="estadisticas"),
]

page = st.navigation(pages, position="sidebar")
page.run()

with st.sidebar:
    st.markdown(
        '<div class="fc-side-foot">Hecho con 💗 para closet lovers</div>',
        unsafe_allow_html=True,
    )
