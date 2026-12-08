"""Vista «Recrea tu inspiración»: análisis local de color y coincidencias."""

import streamlit as st

from core import db, images, ui
from core.constants import CATEGORY_EMOJIS, CATEGORIES, STYLES
from core.images import distance_to_similarity
from core.outfits import propose_from_palette

UPLOAD_TYPES = ["jpg", "jpeg", "png", "webp"]


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "📌",
        "Recrea tu inspiración",
        "Encuentra en tu armario lo más parecido a esa foto que guardaste.",
    )

    st.markdown(
        """
        <div class="fc-note-box">
            💡 <b>Sobre Pinterest:</b> FitCheck no descarga imágenes de Pinterest
            automáticamente porque sus condiciones no lo permiten. Si pegas un enlace,
            úsalo como referencia y sube una captura del pin para analizarla.
        </div>
        """,
        unsafe_allow_html=True,
    )

    link = st.text_input(
        "Enlace de Pinterest (opcional)",
        placeholder="https://www.pinterest.com/pin/...",
        key="fc_inspiration_link",
    )
    if link.strip():
        st.info(
            "No podemos procesar el enlace directamente: sube una captura del pin "
            "para analizar sus colores."
        )

    reference_file = st.file_uploader(
        "Sube una imagen de referencia",
        type=UPLOAD_TYPES,
        key="fc_inspiration_file",
    )

    palette: list[str] | None = None
    analysis: dict | None = None
    if reference_file is not None:
        try:
            reference_image = images.load_uploaded_image(reference_file)
        except ValueError as exc:
            st.error(str(exc))
        else:
            analysis = images.analyze_reference(reference_image)
            palette = analysis["palette"]
            preview_col, palette_col = st.columns([1, 1.3], gap="medium")
            with preview_col:
                st.image(reference_image, caption="Tu referencia", width="stretch")
            with palette_col:
                st.markdown(
                    '<div class="fc-mini-title">🎨 Análisis de color</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(ui.palette_html(palette), unsafe_allow_html=True)
                st.caption(
                    f"Paleta {analysis['tone']} · luminosidad "
                    f"{analysis['brightness']}/255"
                )
                st.caption(
                    "El color se analiza automáticamente. La detección de tipos "
                    "de prenda no usa IA: la confirmas tú abajo."
                )

    style_reference = st.selectbox(
        "Estilo de la referencia",
        STYLES,
        index=None,
        placeholder="Elige un estilo",
        key="fc_inspiration_style",
    )
    wanted_categories = st.multiselect(
        "¿Qué prendas identificas en la referencia?",
        CATEGORIES,
        key="fc_inspiration_categories",
        placeholder="Marca las prendas visibles",
    )
    st.caption(
        "Confirmar las prendas manualmente permite buscar coincidencias reales "
        "sin depender de un servicio de visión externo."
    )

    search = st.button(
        "🔍 Buscar en mi armario",
        type="primary",
        key="fc_inspiration_search",
        disabled=palette is None,
    )
    if search:
        if palette is None or analysis is None:
            st.error("Sube primero una imagen de referencia.")
        elif not wanted_categories:
            st.error("Marca al menos una prenda de la referencia.")
        else:
            st.session_state["fc_inspiration_params"] = {
                "palette": palette,
                "tone": analysis["tone"],
                "style": style_reference,
                "wanted": wanted_categories,
            }

    params = st.session_state.get("fc_inspiration_params")
    if not params:
        return

    st.markdown("<hr class='fc-hr'>", unsafe_allow_html=True)
    ui.section(
        "✨ Tu inspiración, con tu ropa",
        "Resultados de tu última búsqueda de referencia.",
    )
    st.markdown(ui.palette_html(params["palette"]), unsafe_allow_html=True)
    st.caption(
        "Paleta de referencia: "
        + ", ".join(params["palette"])
        + " · Estilo: "
        + (params["style"] or "sin especificar")
        + " · Prendas buscadas: "
        + ", ".join(params["wanted"])
    )

    garments = db.list_garments()
    if not garments:
        st.warning("Tu armario está vacío: registra prendas para encontrar coincidencias.")
        st.markdown(
            '<a class="fc-cta solid" href="/armario" target="_self">👚 Ir a mi armario</a>',
            unsafe_allow_html=True,
        )
        return

    result = propose_from_palette(
        garments, params["palette"], params["wanted"], params.get("style")
    )
    if result is None:
        st.warning("No pude analizar esta referencia. Prueba con otra imagen.")
        return

    st.markdown(
        f'<div class="fc-match">🎨 Similitud de color: {result["similarity"]}%</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="fc-mini-title" style="margin-top:18px;">🧥 Propuesta con tu armario</div>',
        unsafe_allow_html=True,
    )
    if result["garments"]:
        columns = st.columns(min(5, len(result["garments"])), gap="medium")
        for index, garment in enumerate(result["garments"]):
            distance = result["distances"].get(garment["id"])
            badge = (
                f"Similitud {distance_to_similarity(distance)}%"
                if distance is not None
                else None
            )
            with columns[index % len(columns)]:
                st.markdown(ui.garment_card(garment, badge), unsafe_allow_html=True)
    else:
        st.info("No hay prendas suficientes para proponer un outfit.")

    st.markdown(
        '<div class="fc-mini-title" style="margin-top:18px;">🔎 Coincidencias de color</div>',
        unsafe_allow_html=True,
    )
    combo_ids = {g["id"] for g in result["garments"]}
    matches = [g for g in result["matches"] if g["id"] not in combo_ids][:8]
    if matches:
        ui.render_piece_grid(
            matches,
            columns=4,
            badge_fn=lambda g: f"Similitud {distance_to_similarity(result['distances'][g['id']])}%",
        )
    else:
        st.caption("Las coincidencias más cercanas ya forman parte de la propuesta.")

    have_col, missing_col = st.columns(2, gap="medium")
    with have_col:
        st.markdown(
            '<div class="fc-list-title">✅ Lo que tienes</div>',
            unsafe_allow_html=True,
        )
        have = [
            category
            for category in params["wanted"]
            if any(g["category"] == category for g in garments)
        ]
        if have:
            chips = "".join(
                f'<span class="fc-chip">{CATEGORY_EMOJIS.get(category, "")} '
                f"{ui.esc(category)}</span>"
                for category in have
            )
            st.markdown(chips, unsafe_allow_html=True)
        else:
            st.caption("Ninguna de las prendas que buscas está en tu armario.")
    with missing_col:
        st.markdown(
            '<div class="fc-list-title">🛍️ Lo que te falta</div>',
            unsafe_allow_html=True,
        )
        if result["missing"]:
            chips = "".join(
                f'<span class="fc-chip fc-chip-missing">{ui.esc(category)}</span>'
                for category in result["missing"]
            )
            st.markdown(chips, unsafe_allow_html=True)
        else:
            st.caption("Tienes al menos una prenda de cada categoría buscada.")

    for weak_message in result["weak"]:
        st.warning(weak_message)
    if result["needed_slots"]:
        st.info(
            "Para completar la propuesta te falta: "
            + ", ".join(result["needed_slots"])
            + "."
        )

    st.caption(
        "La similitud se calcula comparando los colores dominantes de la foto con "
        "los de tus prendas. No es una detección automática de prendas por IA."
    )
