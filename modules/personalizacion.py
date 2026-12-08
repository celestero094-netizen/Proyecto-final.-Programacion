"""Personalización completa de colores, modo y vista previa."""

from __future__ import annotations

import streamlit as st

from database import database as db
from utils import theme, ui

COLOR_FIELDS = [
    (
        "primary_color",
        "mf_primary",
        "Color principal",
        "Marca, enlaces y acentos principales.",
    ),
    (
        "secondary_color",
        "mf_secondary",
        "Color secundario",
        "Degradados y superficies suaves.",
    ),
    (
        "background_color",
        "mf_background",
        "Fondo de la aplicación",
        "El lienzo general de MyFinance.",
    ),
    (
        "card_color",
        "mf_card",
        "Color de tarjetas",
        "Tarjetas, formularios y superficies.",
    ),
    (
        "button_color",
        "mf_button",
        "Color de botones",
        "Fondo de los botones principales.",
    ),
    (
        "highlight_color",
        "mf_highlight",
        "Color destacado",
        "Gráficas, avisos y detalles especiales.",
    ),
]

MODE_LABELS = {"claro": "☀️ Claro", "oscuro": "🌙 Oscuro"}


def _apply_preset(preset: dict) -> None:
    for field, key, _, _ in COLOR_FIELDS:
        st.session_state[key] = preset[field]
    st.session_state["mf_mode"] = preset["mode"]


def _reset_draft() -> None:
    _apply_preset(theme.DEFAULT_THEME)


def _initialize_state(prefs: dict) -> None:
    if st.session_state.get("mf_theme_ready"):
        return
    for field, key, _, _ in COLOR_FIELDS:
        st.session_state[key] = prefs[field]
    st.session_state["mf_mode"] = prefs["mode"]
    st.session_state["mf_user_name"] = db.get_user().get("name") or "Mi espacio"
    st.session_state["mf_theme_ready"] = True


def _draft() -> dict:
    data = {
        field: st.session_state[key]
        for field, key, _, _ in COLOR_FIELDS
    }
    data["mode"] = st.session_state.get("mf_mode", "claro")
    data["palette_name"] = ""
    return theme.normalize_prefs(data)


def _preset_card(name: str, preset: dict, active: bool) -> str:
    mode_label = "Oscuro" if preset["mode"] == "oscuro" else "Claro"
    dots = "".join(
        f'<span class="mf-preset-dot" style="background:{preset[field]};"></span>'
        for field in (
            "primary_color",
            "secondary_color",
            "button_color",
            "highlight_color",
        )
    )
    active_class = " active" if active else ""
    return (
        f'<div class="mf-preset-card{active_class}">'
        '<div class="mf-preset-top">'
        f'<div class="mf-preset-name">{ui.esc(name)}</div>'
        f'<span class="mf-preset-mode">{mode_label}</span>'
        "</div>"
        f'<div class="mf-preset-dots">{dots}</div>'
        '<div class="mf-preset-mini" style="background:'
        f'{preset["background_color"]};border-color:{theme.mix(preset["primary_color"], preset["background_color"], 0.2)};">'
        f'<span style="background:{preset["card_color"]};"></span>'
        f'<span style="background:{preset["primary_color"]};"></span>'
        f'<span style="background:{preset["highlight_color"]};"></span>'
        "</div>"
        "</div>"
    )


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "Personaliza tu espacio",
        "Haz que MyFinance se sienta tuyo: colores, modo y estilo visual en toda la app.",
        "🎨",
    )

    saved = db.get_preferences()
    _initialize_state(saved)
    draft = _draft()
    current_name = theme.preset_name(draft)
    saved_name = theme.preset_name(saved)

    st.html(
        '<div class="mf-note">🎨 <b>Tu identidad, tus reglas.</b> Elige una paleta o ajusta '
        "cada color. El texto se adapta automáticamente para mantener el contraste y todo "
        "se guarda en la base de datos, incluso si cierras la sesión.</div>"
    )

    dirty = any(
        draft[field] != saved[field]
        for field in theme.THEME_FIELDS
        if field != "palette_name"
    )
    user_name = st.session_state.get("mf_user_name", "")
    saved_user_name = db.get_user().get("name") or "Mi espacio"
    if dirty or user_name.strip() != saved_user_name:
        st.info(
            "Tienes cambios sin guardar. La vista previa los muestra; la app se "
            "actualizará al guardar."
        )

    ui.section(
        "Paletas prediseñadas",
        "Ocho combinaciones listas para cambiar el ambiente en un clic.",
    )
    preset_items = list(theme.PRESETS.items())
    for start in range(0, len(preset_items), 4):
        columns = st.columns(4, gap="medium")
        for column, (name, preset) in zip(columns, preset_items[start : start + 4]):
            with column:
                active = all(
                    draft[field] == theme.normalize_prefs(preset)[field]
                    for field in theme.THEME_FIELDS
                    if field != "palette_name"
                )
                st.html(_preset_card(name, preset, active))
                st.button(
                    "En uso" if active else "Aplicar paleta",
                    key=f"mf_preset_{name.lower().replace(' ', '_')}",
                    on_click=_apply_preset,
                    args=(preset,),
                    disabled=active,
                    width="stretch",
                )

    ui.section(
        "Ajustes finos",
        "Elige cualquier color con el selector. La vista previa se actualiza al instante.",
    )
    color_columns = st.columns(3, gap="medium")
    for index, (field, key, label, help_text) in enumerate(COLOR_FIELDS):
        with color_columns[index % 3]:
            st.color_picker(label, key=key, help=help_text)
    col_mode, col_name = st.columns([1, 1.4])
    with col_mode:
        st.segmented_control(
            "Modo de la interfaz",
            ["claro", "oscuro"],
            format_func=lambda value: MODE_LABELS.get(value, value),
            key="mf_mode",
            required=True,
        )
    with col_name:
        st.text_input(
            "Tu nombre",
            key="mf_user_name",
            max_chars=40,
            help="Aparecerá en el saludo del dashboard.",
        )

    st.html(
        f'<div style="margin-top:8px;">{ui.chip("Paleta actual: " + current_name)} '
        f'{ui.chip("Modo: " + ("Oscuro" if draft["mode"] == "oscuro" else "Claro"))}</div>'
    )

    ui.section(
        "Vista previa",
        "Así se verá tu espacio con los colores seleccionados. Aún no se ha guardado.",
    )
    ui.theme_preview(draft)
    st.caption(
        "La vista previa es una simulación de la interfaz. Al guardar, los colores se aplican "
        "al menú lateral, tarjetas, botones, formularios y gráficas de toda la aplicación."
    )

    st.divider()
    save_col, reset_col, note_col = st.columns([1, 1, 2.3])
    if save_col.button("💾 Guardar y aplicar", type="primary", key="mf_save_theme"):
        final = _draft()
        final["palette_name"] = theme.preset_name(final)
        db.save_preferences(final)
        db.update_user_name(st.session_state.get("mf_user_name", "Mi espacio"))
        st.session_state["mf_prefs"] = final
        st.session_state["mf_theme_ready"] = True
        ui.flash("success", "Apariencia guardada. MyFinance ya tiene tu estilo.")
        st.rerun()
    reset_col.button(
        "↺ Restablecer colores",
        key="mf_reset_theme",
        on_click=_reset_draft,
    )
    note_col.caption(
        f"Apariencia guardada actualmente: {saved_name}. "
        "El nombre guardado se usa en el saludo del dashboard."
    )
