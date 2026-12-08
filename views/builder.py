"""Vista del creador de outfits y de los outfits guardados."""

from collections import Counter

import streamlit as st

from core import db, ui
from core.constants import CATEGORY_EMOJIS, OCCASIONS, STYLES
from core.outfits import random_outfit, validate_outfit


def _index(options: list, value) -> int:
    return options.index(value) if value in options else 0


def _label(garment: dict) -> str:
    emoji = CATEGORY_EMOJIS.get(garment["category"], "👗")
    return f"{emoji} {garment['name']} · {garment['color']} ({garment['category']})"


def _random_callback(garments: list[dict]) -> None:
    combo, error = random_outfit(garments)
    if error:
        ui.flash("warning", error)
        return
    st.session_state["fc_builder_selection"] = [g["id"] for g in combo]
    ui.flash("info", "✨ Outfit al azar generado. Ajusta lo que quieras.")


def _save_callback(
    garment_ids: list[int], name: str, occasion: str, style: str
) -> None:
    db.add_outfit(name, occasion, style, garment_ids)
    st.session_state["fc_builder_selection"] = []
    ui.flash("success", f"¡«{name}» guardado en tus outfits!")


def _render_saved_outfits() -> None:
    st.markdown("<hr class='fc-hr'>", unsafe_allow_html=True)
    ui.section("💖 Tus outfits guardados", "Los looks que ya armaste, listos para repetir.")
    favorites_only = st.toggle(
        "Solo favoritos", key="fc_outfits_favorites_only"
    )
    outfits = db.list_outfits(favorites_only=favorites_only)
    if not outfits:
        st.markdown(
            ui.empty_state(
                "🫧",
                "Aún no hay outfits guardados",
                "Combina prendas arriba y guarda tu primer look.",
            ),
            unsafe_allow_html=True,
        )
        return

    for outfit in outfits:
        pieces = db.get_outfit_garments(outfit["id"])
        prefix = "⭐ " if outfit["is_favorite"] else ""
        meta = (
            f"{outfit['occasion'] or 'Sin ocasión'} · "
            f"{outfit['style'] or 'Sin estilo'} · "
            f"{outfit['item_count']} pieza(s)"
        )
        with st.container(border=True):
            st.markdown(
                ui.outfit_header(
                    f"{prefix}{outfit['name']}",
                    meta,
                    f'<div class="fc-outfit-date">{ui.esc(outfit["created_at"][:10])}</div>',
                )
                + ui.outfit_strip(pieces),
                unsafe_allow_html=True,
            )
            col1, col2, col3 = st.columns([1, 1, 2.2])
            favorite_label = (
                "☆ Quitar de favoritos"
                if outfit["is_favorite"]
                else "⭐ Marcar favorito"
            )
            if col1.button(
                favorite_label,
                key=f"fc_favorite_{outfit['id']}",
                width="stretch",
            ):
                db.toggle_favorite(outfit["id"])
                ui.flash("success", "Favoritos actualizados.")
                st.rerun()
            if col2.button(
                "🗑️ Eliminar",
                key=f"fc_delete_outfit_{outfit['id']}",
                width="stretch",
            ):
                st.session_state["fc_pending_outfit_delete"] = outfit["id"]
                st.rerun()

            if st.session_state.get("fc_pending_outfit_delete") == outfit["id"]:
                st.warning(f"¿Eliminar «{outfit['name']}»? No se puede deshacer.")
                confirm_col, cancel_col = st.columns(2)
                if confirm_col.button(
                    "Sí, eliminar",
                    key=f"fc_confirm_delete_{outfit['id']}",
                    type="primary",
                    width="stretch",
                ):
                    db.delete_outfit(outfit["id"])
                    st.session_state.pop("fc_pending_outfit_delete", None)
                    ui.flash("success", "Outfit eliminado.")
                    st.rerun()
                if cancel_col.button(
                    "Cancelar",
                    key=f"fc_cancel_delete_{outfit['id']}",
                    width="stretch",
                ):
                    st.session_state.pop("fc_pending_outfit_delete", None)
                    st.rerun()
            col3.caption(
                "Usa ⭐ para guardar tus looks favoritos en la parte superior."
                if outfit["is_favorite"]
                else "Tu outfit queda guardado en la base de datos."
            )


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "✨",
        "Creador de outfits",
        "Combina tus prendas, valida el look y guárdalo en favoritos.",
    )

    garments = db.list_garments()
    if not garments:
        st.markdown(
            ui.empty_state(
                "🧺",
                "Tu armario está vacío",
                "Agrega prendas en «Mi armario» para empezar a crear outfits.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<a class="fc-cta solid" href="/armario" target="_self">👚 Ir a mi armario</a>',
            unsafe_allow_html=True,
        )
        return

    if "fc_builder_selection" not in st.session_state:
        st.session_state["fc_builder_selection"] = []

    ui.section("1. Elige tus prendas", "Puedes combinar una prenda de cada categoría como base.")
    selector_col, random_col = st.columns([3, 1], gap="medium")
    with random_col:
        st.write("")
        st.button(
            "🎲 Al azar",
            type="primary",
            width="stretch",
            key="fc_random_outfit",
            on_click=_random_callback,
            args=(garments,),
        )
        st.caption("Genera un look válido con tu ropa.")
    with selector_col:
        by_id = {g["id"]: g for g in garments}
        sorted_garments = sorted(
            garments,
            key=lambda g: (CATEGORY_EMOJIS.get(g["category"], ""), g["name"].lower()),
        )
        selected_ids = st.multiselect(
            "Prendas del outfit",
            options=[g["id"] for g in sorted_garments],
            format_func=lambda garment_id: _label(by_id[garment_id]),
            key="fc_builder_selection",
            placeholder="Elige una parte superior, una inferior y zapatos (o un vestido)",
        )

    selected = [by_id[garment_id] for garment_id in selected_ids if garment_id in by_id]

    if not selected:
        st.markdown(
            ui.empty_state(
                "👗",
                "Tu outfit empieza aquí",
                "Selecciona prendas o pulsa 🎲 para generar una combinación aleatoria.",
            ),
            unsafe_allow_html=True,
        )
        _render_saved_outfits()
        return

    errors, warnings = validate_outfit(selected)

    ui.section("2. Revisa tu combinación", "Así se ve tu look con las prendas reales.")
    ui.render_piece_grid(selected, columns=5)

    if errors:
        st.error("Para guardar este outfit:\n\n" + "\n".join(f"- {e}" for e in errors))
    for warning in warnings:
        st.warning(warning)
    if not errors:
        st.success("¡Tu outfit está completo y es válido! 💖")

    with st.container(border=True):
        st.markdown(
            '<div class="fc-mini-title">💾 Guardar este outfit</div>',
            unsafe_allow_html=True,
        )
        name_col, occasion_col, style_col = st.columns([2, 1.2, 1.2])
        outfit_name = name_col.text_input(
            "Nombre",
            placeholder="Ej. Look de universidad",
            key="fc_outfit_name",
        )
        occasion = occasion_col.selectbox(
            "Ocasión",
            OCCASIONS,
            index=_index(OCCASIONS, "Salida casual"),
            key="fc_outfit_occasion",
        )
        dominant_style = Counter(g["style"] for g in selected).most_common(1)[0][0]
        style = style_col.selectbox(
            "Estilo",
            STYLES,
            index=_index(STYLES, dominant_style),
            key="fc_outfit_style",
        )
        final_name = outfit_name.strip() or f"Look {occasion.lower()} · {dominant_style}"
        st.button(
            "💖 Guardar outfit",
            type="primary",
            key="fc_save_outfit",
            disabled=bool(errors),
            on_click=_save_callback,
            args=([g["id"] for g in selected], final_name, occasion, style),
        )
        if errors:
            st.caption("Corrige las observaciones para poder guardar el outfit.")

    _render_saved_outfits()
