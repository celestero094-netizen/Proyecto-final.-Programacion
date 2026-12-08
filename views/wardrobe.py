"""Vista del armario digital: alta, edición, eliminación y galería."""

import streamlit as st

from core import db, images, ui
from core.constants import (
    CATEGORIES,
    CATEGORY_SINGULAR,
    COLORS,
    SEASONS,
    STYLES,
)

UPLOAD_TYPES = ["jpg", "jpeg", "png", "webp"]


def _index(options: list, value) -> int:
    return options.index(value) if value in options else 0


def _add_garment_section(existing_count: int) -> None:
    with st.expander("➕ Agregar una prenda", expanded=(existing_count == 0)):
        method = st.radio(
            "¿Cómo agregas la foto?",
            ["📁 Subir archivo", "📸 Tomar foto"],
            horizontal=True,
            key="fc_add_method",
        )
        if method == "📁 Subir archivo":
            photo = st.file_uploader(
                "Sube una imagen (JPG, PNG o WEBP, máximo 12 MB)",
                type=UPLOAD_TYPES,
                key="fc_add_file",
            )
        else:
            photo = st.camera_input("Toma una foto de tu prenda", key="fc_add_camera")

        col1, col2, col3 = st.columns(3)
        name = col1.text_input(
            "Nombre (opcional)", placeholder="Ej. Playera oversize", key="fc_add_name"
        )
        category = col2.selectbox(
            "Categoría",
            CATEGORIES,
            index=None,
            placeholder="Elige categoría",
            key="fc_add_category",
        )
        color = col3.selectbox(
            "Color", COLORS, index=None, placeholder="Elige color", key="fc_add_color"
        )
        col4, col5 = st.columns(2)
        style = col4.selectbox(
            "Estilo", STYLES, index=None, placeholder="Elige estilo", key="fc_add_style"
        )
        season = col5.selectbox(
            "Temporada",
            SEASONS,
            index=None,
            placeholder="Elige temporada",
            key="fc_add_season",
        )

        if st.button("💾 Guardar prenda", type="primary", key="fc_add_save"):
            if photo is None:
                st.error("Sube o toma una foto de la prenda.")
            elif not all([category, color, style, season]):
                st.error("Completa categoría, color, estilo y temporada.")
            else:
                try:
                    image = images.load_uploaded_image(photo)
                    rel_path, dominant = images.save_image(image, prefix="prenda")
                    final_name = name.strip() or (
                        f"{CATEGORY_SINGULAR[category]} {color.lower()}"
                    )
                    db.add_garment(
                        final_name, category, color, style, season, rel_path, dominant
                    )
                    ui.flash("success", "¡Prenda guardada! Ya aparece en tu armario.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:  # pragma: no cover - defensa general
                    st.error(f"No se pudo guardar la prenda: {exc}")


def _edit_form(garment: dict) -> None:
    garment_id = garment["id"]
    with st.form(f"fc_edit_form_{garment_id}"):
        new_name = st.text_input(
            "Nombre", value=garment["name"], key=f"fc_edit_name_{garment_id}"
        )
        new_category = st.selectbox(
            "Categoría",
            CATEGORIES,
            index=_index(CATEGORIES, garment["category"]),
            key=f"fc_edit_category_{garment_id}",
        )
        new_color = st.selectbox(
            "Color",
            COLORS,
            index=_index(COLORS, garment["color"]),
            key=f"fc_edit_color_{garment_id}",
        )
        new_style = st.selectbox(
            "Estilo",
            STYLES,
            index=_index(STYLES, garment["style"]),
            key=f"fc_edit_style_{garment_id}",
        )
        new_season = st.selectbox(
            "Temporada",
            SEASONS,
            index=_index(SEASONS, garment["season"]),
            key=f"fc_edit_season_{garment_id}",
        )
        new_photo = st.file_uploader(
            "Reemplazar foto (opcional)",
            type=UPLOAD_TYPES,
            key=f"fc_edit_file_{garment_id}",
        )
        saved = st.form_submit_button("Guardar cambios", type="primary", width="stretch")

    if saved:
        try:
            fields = {
                "name": new_name.strip() or garment["name"],
                "category": new_category,
                "color": new_color,
                "style": new_style,
                "season": new_season,
            }
            if new_photo is not None:
                image = images.load_uploaded_image(new_photo)
                rel_path, dominant = images.save_image(image, prefix="prenda")
                old_path = garment["image_path"]
                fields["image_path"] = rel_path
                fields["dominant_color"] = dominant
                db.update_garment(garment_id, **fields)
                if old_path and old_path != rel_path:
                    images.delete_image(old_path)
            else:
                db.update_garment(garment_id, **fields)
            ui.flash("success", "Prenda actualizada correctamente.")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:  # pragma: no cover - defensa general
            st.error(f"No se pudo actualizar la prenda: {exc}")


def _delete_controls(garment: dict) -> None:
    garment_id = garment["id"]
    uses = db.garment_outfit_count(garment_id)
    st.caption(f"Aparece en {uses} outfit(s) guardado(s).")
    confirm = st.checkbox(
        "Confirmo que quiero eliminarla", key=f"fc_delete_check_{garment_id}"
    )
    if st.button(
        "🗑️ Eliminar prenda",
        key=f"fc_delete_button_{garment_id}",
        disabled=not confirm,
        width="stretch",
    ):
        image_path = db.delete_garment(garment_id)
        images.delete_image(image_path)
        ui.flash("success", "Prenda eliminada del armario.")
        st.rerun()


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "👚",
        "Mi armario",
        "Tus prendas, organizadas y siempre a la mano.",
    )

    garments = db.list_garments()
    _add_garment_section(len(garments))

    if not garments:
        st.write("")
        st.markdown(
            ui.empty_state(
                "🧺",
                "Tu armario está vacío",
                "Agrega tu primera prenda con foto, categoría, color, estilo y temporada.",
            ),
            unsafe_allow_html=True,
        )
        return

    ui.section("Tu colección", f"{len(garments)} prendas registradas.")

    filter1, filter2, filter3 = st.columns([1.4, 1.1, 0.9])
    search = filter1.text_input(
        "Buscar", placeholder="🔍 Buscar por nombre o color", key="fc_wardrobe_search"
    )
    category_filter = filter2.multiselect(
        "Categorías", CATEGORIES, placeholder="Todas", key="fc_wardrobe_categories"
    )
    style_filter = filter3.selectbox(
        "Estilo", ["Todos"] + STYLES, key="fc_wardrobe_style"
    )

    filtered = garments
    if search.strip():
        needle = search.strip().lower()
        filtered = [
            g
            for g in filtered
            if needle in g["name"].lower()
            or needle in g["color"].lower()
            or needle in g["style"].lower()
        ]
    if category_filter:
        filtered = [g for g in filtered if g["category"] in category_filter]
    if style_filter != "Todos":
        filtered = [g for g in filtered if g["style"] == style_filter]

    st.caption(f"Mostrando {len(filtered)} de {len(garments)} prendas.")
    if not filtered:
        st.markdown(
            ui.empty_state(
                "🔍",
                "Sin resultados",
                "Prueba con otros filtros o registra una prenda nueva.",
            ),
            unsafe_allow_html=True,
        )
        return

    columns = st.columns(min(4, len(filtered)), gap="medium")
    for index, garment in enumerate(filtered):
        with columns[index % len(columns)]:
            st.markdown(ui.garment_card(garment), unsafe_allow_html=True)
            with st.expander("✏️ Editar / eliminar"):
                _edit_form(garment)
                st.markdown("<hr class='fc-hr'>", unsafe_allow_html=True)
                _delete_controls(garment)
