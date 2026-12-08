"""Vista del recomendador inteligente de outfits."""

import streamlit as st

from core import db, ui
from core.constants import COLORS, OCCASIONS, STYLES
from core.outfits import recommend_outfits, wardrobe_gaps


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "🔮",
        "Recomendador inteligente",
        "Dinos qué necesitas y armamos looks solo con tu ropa.",
    )

    garments = db.list_garments()
    if not garments:
        st.markdown(
            ui.empty_state(
                "🧺",
                "Aún no puedes recibir recomendaciones",
                "Registra prendas en tu armario y vuelve para que armemos looks con ellas.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<a class="fc-cta solid" href="/armario" target="_self">👚 Ir a mi armario</a>',
            unsafe_allow_html=True,
        )
        return

    gaps = wardrobe_gaps(garments)
    if gaps:
        st.info(
            "Para armar outfits completos aún necesitas: "
            + ", ".join(gaps)
            + ". Mientras tanto, las recomendaciones usarán lo que tienes."
        )

    with st.container(border=True):
        st.markdown(
            '<div class="fc-mini-title">✨ Cuéntanos sobre la ocasión</div>',
            unsafe_allow_html=True,
        )
        col1, col2 = st.columns(2)
        occasion = col1.selectbox("Ocasión", OCCASIONS, key="fc_recommender_occasion")
        style = col2.selectbox("Estilo", STYLES, key="fc_recommender_style")
        temperature = st.slider(
            "Temperatura aproximada (°C)",
            min_value=0,
            max_value=40,
            value=22,
            key="fc_recommender_temperature",
        )
        preferred_colors = st.multiselect(
            "Colores que te gustan (opcional)",
            COLORS,
            key="fc_recommender_colors",
            placeholder="Elige uno o varios",
        )
        if st.button(
            "🔮 Generar recomendaciones",
            type="primary",
            key="fc_recommender_go",
        ):
            st.session_state["fc_recommender_params"] = {
                "occasion": occasion,
                "style": style,
                "temperature": temperature,
                "colors": preferred_colors,
            }

    params = st.session_state.get("fc_recommender_params")
    if not params:
        st.caption("Completa los datos y pulsa «Generar recomendaciones».")
        return

    recommendations = recommend_outfits(
        garments,
        params["occasion"],
        params["style"],
        params["temperature"],
        params["colors"],
    )

    ui.section(
        "Tus looks recomendados",
        f"Basados en tu ocasión, clima y {len(garments)} prendas registradas.",
    )
    st.caption(
        "Parámetros usados: "
        f"{params['occasion']} · {params['style']} · {params['temperature']} °C"
        + (
            " · colores: " + ", ".join(params["colors"])
            if params["colors"]
            else ""
        )
        + ". Pulsa de nuevo «Generar recomendaciones» para actualizar."
    )

    if not recommendations:
        st.warning(
            "No pude armar un outfit completo con esas preferencias. "
            "Revisa que tengas zapatos y una base (vestido, o parte superior + inferior)."
        )
        return

    saved_keys: set[str] = st.session_state.setdefault("fc_recommender_saved", set())
    for index, recommendation in enumerate(recommendations):
        with st.container(border=True):
            st.markdown(
                ui.outfit_header(
                    f"Look #{index + 1}",
                    f"{params['occasion']} · {params['style']} · {params['temperature']} °C",
                    f'<span class="fc-match">{recommendation["match"]}% match</span>',
                )
                + ui.outfit_strip(recommendation["garments"]),
                unsafe_allow_html=True,
            )
            chips = "".join(
                f'<span class="fc-chip">{ui.esc(reason)}</span>'
                for reason in recommendation["reasons"]
            )
            st.markdown(f'<div class="fc-chips">{chips}</div>', unsafe_allow_html=True)

            button_col, caption_col = st.columns([1, 2.2])
            key = recommendation["key"]
            if key in saved_keys:
                button_col.button(
                    "Guardado ✓",
                    key=f"fc_save_recommendation_{key}",
                    disabled=True,
                    width="stretch",
                )
            else:
                if button_col.button(
                    "💖 Guardar outfit",
                    key=f"fc_save_recommendation_{key}",
                    width="stretch",
                ):
                    name = (
                        f"Look {params['style'].lower()} para "
                        f"{params['occasion'].lower()}"
                    )
                    db.add_outfit(
                        name,
                        params["occasion"],
                        params["style"],
                        [g["id"] for g in recommendation["garments"]],
                    )
                    saved_keys.add(key)
                    ui.flash("success", f"¡«{name}» guardado en tus outfits!")
                    st.rerun()
            caption_col.caption("Este look usa únicamente prendas de tu armario.")
