"""Componentes visuales compartidos por las vistas de FitCheck."""

from __future__ import annotations

import html as _html
import re
from pathlib import Path

import streamlit as st

from . import images
from .constants import CATEGORY_EMOJIS, COLOR_SWATCHES

BASE_DIR = Path(__file__).resolve().parent.parent
CSS_PATH = BASE_DIR / "assets" / "style.css"
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ---------------------------------------------------------------- utilidades
def esc(value) -> str:
    return _html.escape(str(value), quote=True)


def _safe_hex(value) -> str:
    value = str(value)
    return value if _HEX_RE.match(value) else "#FFD1E3"


def inject_css() -> None:
    try:
        css = CSS_PATH.read_text(encoding="utf-8")
    except OSError:
        css = ""
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def flash(kind: str, message: str) -> None:
    """Guarda un mensaje para mostrarlo después del siguiente rerun."""
    st.session_state["_fc_flash"] = (kind, message)


def show_flash() -> None:
    item = st.session_state.pop("_fc_flash", None)
    if not item:
        return
    kind, message = item
    renderer = {
        "success": st.success,
        "error": st.error,
        "warning": st.warning,
        "info": st.info,
    }.get(kind, st.info)
    renderer(message)


# ------------------------------------------------------------------ bloques
def page_header(emoji: str, title: str, subtitle: str = "") -> None:
    st.markdown(
        f"""
        <div class="fc-page-head">
            <h1>{emoji} {esc(title)}</h1>
            {f"<p>{esc(subtitle)}</p>" if subtitle else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, subtitle: str = "") -> None:
    st.markdown(
        f"""
        <div class="fc-section">
            <h2>{esc(title)}</h2>
            {f"<p>{esc(subtitle)}</p>" if subtitle else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_state(emoji: str, title: str, text: str) -> str:
    return (
        f'<div class="fc-empty"><div class="fc-empty-emoji">{emoji}</div>'
        f"<h3>{esc(title)}</h3><p>{esc(text)}</p></div>"
    )


def stat_card(emoji: str, value, label: str) -> str:
    return (
        f'<div class="fc-stat"><div class="fc-stat-emoji">{emoji}</div>'
        f'<div class="fc-stat-value">{esc(value)}</div>'
        f'<div class="fc-stat-label">{esc(label)}</div></div>'
    )


def palette_html(hexes: list[str]) -> str:
    swatches = "".join(
        f'<span class="fc-swatch" style="background:{_safe_hex(h)};" title="{esc(h)}"></span>'
        for h in hexes
    )
    codes = "".join(f'<span class="fc-swatch-code">{esc(h)}</span>' for h in hexes)
    return f'<div class="fc-palette">{swatches}</div><div class="fc-palette-codes">{codes}</div>'


def outfit_header(name: str, meta: str, right_html: str = "") -> str:
    return (
        '<div class="fc-outfit-head"><div>'
        f'<div class="fc-outfit-name">{esc(name)}</div>'
        f'<div class="fc-outfit-meta">{esc(meta)}</div>'
        f"</div>{right_html}</div>"
    )


# ----------------------------------------------------------------- tarjetas
@st.cache_data(show_spinner=False, max_entries=600)
def _thumb_b64(rel_path: str, mtime: float, width: int, height: int) -> str:
    try:
        return images.image_to_base64(rel_path, (width, height))
    except Exception:
        return ""


def garment_image_b64(garment: dict, size: tuple[int, int] = (480, 600)) -> str:
    rel_path = garment.get("image_path") or ""
    if not rel_path:
        return images.placeholder_base64()
    try:
        mtime = (BASE_DIR / rel_path).stat().st_mtime
    except OSError:
        return images.placeholder_base64()
    encoded = _thumb_b64(rel_path, mtime, size[0], size[1])
    return encoded or images.placeholder_base64()


def garment_card(garment: dict, badge: str | None = None) -> str:
    b64 = garment_image_b64(garment)
    color_hex = COLOR_SWATCHES.get(garment.get("color", ""), "#FF4D8D")
    category = garment.get("category", "")
    badge_html = f'<span class="fc-card-badge">{esc(badge)}</span>' if badge else ""
    # Importante: sin líneas vacías; Markdown las interpretaría como fin
    # del bloque HTML y mostraría el resto como código.
    return (
        '<div class="fc-card">'
        f"{badge_html}"
        '<div class="fc-card-img">'
        f'<img src="data:image/jpeg;base64,{b64}" alt="{esc(garment.get("name", "Prenda"))}">'
        "</div>"
        '<div class="fc-card-body">'
        f'<div class="fc-card-name">{esc(garment.get("name", "Sin nombre"))}</div>'
        '<div class="fc-chips">'
        f'<span class="fc-chip">{CATEGORY_EMOJIS.get(category, "")} {esc(category)}</span>'
        f'<span class="fc-chip fc-chip-color"><span class="fc-dot" style="background:{_safe_hex(color_hex)};"></span>{esc(garment.get("color", ""))}</span>'
        "</div>"
        f'<div class="fc-card-meta">{esc(garment.get("style", ""))} · {esc(garment.get("season", ""))}</div>'
        "</div>"
        "</div>"
    )


def render_piece_grid(garments: list[dict], columns: int = 4, badge_fn=None) -> None:
    if not garments:
        return
    cols = st.columns(min(columns, len(garments)), gap="medium")
    for index, garment in enumerate(garments):
        with cols[index % len(cols)]:
            badge = badge_fn(garment) if badge_fn else None
            st.markdown(garment_card(garment, badge), unsafe_allow_html=True)


def outfit_strip(garments: list[dict]) -> str:
    parts = []
    for garment in garments:
        b64 = garment_image_b64(garment, size=(260, 320))
        parts.append(
            f'<div class="fc-strip-item">'
            f'<img src="data:image/jpeg;base64,{b64}" alt="{esc(garment.get("name", "Prenda"))}">'
            f'<span>{esc(garment.get("category", ""))}</span></div>'
        )
    return f'<div class="fc-outfit-strip">{"".join(parts)}</div>'
