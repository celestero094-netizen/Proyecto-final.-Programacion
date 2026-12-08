"""Página de inicio de FitCheck."""

import streamlit as st

from core import db, ui

FEATURES = [
    (
        "👚",
        "Armario digital",
        "Sube fotos de tus prendas o tómalas con la cámara y organízalas por categoría, color, estilo y temporada.",
    ),
    (
        "✨",
        "Creador de outfits",
        "Combina tus prendas, valida que el look esté completo y guarda tus combinaciones favoritas.",
    ),
    (
        "🔮",
        "Recomendador",
        "Dinos la ocasión, el clima y tus colores; te proponemos looks usando solo tu ropa.",
    ),
    (
        "📌",
        "Inspiración",
        "Sube una referencia de Pinterest, analiza su paleta y busca prendas parecidas en tu armario.",
    ),
    (
        "📊",
        "Estadísticas",
        "Descubre tus colores, categorías y prendas más (y menos) usadas.",
    ),
    (
        "🎲",
        "Outfit al azar",
        "¿Sin ideas? Deja que FitCheck arme una combinación válida por ti.",
    ),
]

STEPS = [
    ("01", "Sube tu ropa", "Registra tus prendas con foto, color, estilo y temporada."),
    ("02", "Crea tus looks", "Combina prendas, guarda favoritos y genera outfits al azar."),
    ("03", "Encuentra tu estilo", "Usa el recomendador, recrea inspiraciones y revisa tus estadísticas."),
]


def render() -> None:
    ui.show_flash()
    summary = db.counts_summary()

    st.markdown(
        """
        <div class="fc-hero">
            <span class="fc-hero-badge">✨ Tu armario digital inteligente</span>
            <h1>FitCheck</h1>
            <p>Tu armario, tu estilo. Sube tus prendas, crea outfits y descubre
            combinaciones que ya viven en tu clóset.</p>
            <div class="fc-cta-row">
                <a class="fc-cta" href="/armario" target="_self">👚 Abrir mi armario</a>
                <a class="fc-cta ghost" href="/creador" target="_self">✨ Crear un outfit</a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    columns = st.columns(3, gap="medium")
    tiles = [
        ("👕", summary["garments"], "prendas registradas"),
        ("💫", summary["outfits"], "outfits guardados"),
        ("💖", summary["favorites"], "favoritos"),
    ]
    for column, (emoji, value, label) in zip(columns, tiles):
        with column:
            st.markdown(ui.stat_card(emoji, value, label), unsafe_allow_html=True)

    if summary["garments"] == 0:
        st.write("")
        st.markdown(
            ui.empty_state(
                "🧺",
                "Tu armario está esperando",
                "Registra tu primera prenda y empieza a crear outfits con lo que ya tienes.",
            )
            + '<div style="text-align:center; margin-top:-6px;"><a class="fc-cta solid" href="/armario" target="_self">👚 Registrar mi primera prenda</a></div>',
            unsafe_allow_html=True,
        )

    ui.section("Todo lo que puedes hacer", "Una app hecha para tu estilo, no para el de nadie más.")
    for start in range(0, len(FEATURES), 3):
        columns = st.columns(3, gap="medium")
        for column, (emoji, title, text) in zip(columns, FEATURES[start : start + 3]):
            with column:
                st.markdown(
                    f"""
                    <div class="fc-feature-card">
                        <div class="fc-feature-emoji">{emoji}</div>
                        <h3>{ui.esc(title)}</h3>
                        <p>{ui.esc(text)}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    ui.section("Así de fácil", "Tres pasos y tu clóset cobra vida.")
    columns = st.columns(3, gap="medium")
    for column, (number, title, text) in zip(columns, STEPS):
        with column:
            st.markdown(
                f"""
                <div class="fc-feature-card">
                    <div class="fc-feature-emoji" style="font-family:'Outfit',sans-serif; font-weight:800;">{number}</div>
                    <h3>{ui.esc(title)}</h3>
                    <p>{ui.esc(text)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown(
        '<p style="text-align:center; color:#B4A7C4; font-size:.8rem;">'
        "Hecho con 💗 para closet lovers · FitCheck</p>",
        unsafe_allow_html=True,
    )
