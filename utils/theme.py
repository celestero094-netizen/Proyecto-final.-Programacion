"""Sistema de temas de MyFinance.

Los colores elegidos por el usuario se convierten en variables CSS que se
aplican a toda la interfaz, además de una paleta para las gráficas.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict
from copy import deepcopy

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

THEME_FIELDS = [
    "primary_color",
    "secondary_color",
    "background_color",
    "card_color",
    "button_color",
    "highlight_color",
    "mode",
    "palette_name",
]

DEFAULT_THEME = {
    "primary_color": "#0E9F6E",
    "secondary_color": "#A7E8D0",
    "background_color": "#F5FBF8",
    "card_color": "#FFFFFF",
    "button_color": "#0B8A5F",
    "highlight_color": "#F5B942",
    "mode": "claro",
    "palette_name": "Verde financiero",
}

PRESETS = OrderedDict(
    [
        (
            "Verde financiero",
            {
                "primary_color": "#0E9F6E",
                "secondary_color": "#A7E8D0",
                "background_color": "#F5FBF8",
                "card_color": "#FFFFFF",
                "button_color": "#0B8A5F",
                "highlight_color": "#F5B942",
                "mode": "claro",
                "palette_name": "Verde financiero",
            },
        ),
        (
            "Rosa pastel",
            {
                "primary_color": "#E75480",
                "secondary_color": "#F9B4C6",
                "background_color": "#FFF6F8",
                "card_color": "#FFFFFF",
                "button_color": "#D93B6C",
                "highlight_color": "#FFB86B",
                "mode": "claro",
                "palette_name": "Rosa pastel",
            },
        ),
        (
            "Lila aesthetic",
            {
                "primary_color": "#8B5CF6",
                "secondary_color": "#D8C4FF",
                "background_color": "#F9F7FF",
                "card_color": "#FFFFFF",
                "button_color": "#7C3AED",
                "highlight_color": "#F0A6CA",
                "mode": "claro",
                "palette_name": "Lila aesthetic",
            },
        ),
        (
            "Azul minimalista",
            {
                "primary_color": "#2563EB",
                "secondary_color": "#BFDBFE",
                "background_color": "#F5F8FF",
                "card_color": "#FFFFFF",
                "button_color": "#1D4ED8",
                "highlight_color": "#0EA5E9",
                "mode": "claro",
                "palette_name": "Azul minimalista",
            },
        ),
        (
            "Beige elegante",
            {
                "primary_color": "#A67C52",
                "secondary_color": "#E8D4BC",
                "background_color": "#FAF6F1",
                "card_color": "#FFFFFF",
                "button_color": "#8F6A45",
                "highlight_color": "#C9A227",
                "mode": "claro",
                "palette_name": "Beige elegante",
            },
        ),
        (
            "Negro y dorado",
            {
                "primary_color": "#D4AF37",
                "secondary_color": "#F0D98C",
                "background_color": "#0E0E11",
                "card_color": "#17171C",
                "button_color": "#C9A227",
                "highlight_color": "#E5C158",
                "mode": "oscuro",
                "palette_name": "Negro y dorado",
            },
        ),
        (
            "Blanco minimalista",
            {
                "primary_color": "#111827",
                "secondary_color": "#D1D5DB",
                "background_color": "#FAFAFA",
                "card_color": "#FFFFFF",
                "button_color": "#111827",
                "highlight_color": "#6366F1",
                "mode": "claro",
                "palette_name": "Blanco minimalista",
            },
        ),
        (
            "Tonos pastel",
            {
                "primary_color": "#5EA9E8",
                "secondary_color": "#F4A6C0",
                "background_color": "#FFFBF5",
                "card_color": "#FFFFFF",
                "button_color": "#EA7DA6",
                "highlight_color": "#77D6B1",
                "mode": "claro",
                "palette_name": "Tonos pastel",
            },
        ),
    ]
)


# ------------------------------------------------------------------ colores
def is_hex(value: str) -> bool:
    return bool(HEX_RE.match(str(value)))


def normalize_hex(value: str, fallback: str = "#64748B") -> str:
    value = str(value or "").strip()
    if not value.startswith("#"):
        value = f"#{value}"
    if HEX_RE.match(value):
        return value.upper()
    return fallback


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = normalize_hex(value).lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*(int(max(0, min(255, round(c)))) for c in rgb))


def mix(color_a: str, color_b: str, weight_a: float = 0.5) -> str:
    weight_a = max(0.0, min(1.0, weight_a))
    ra, ga, ba = hex_to_rgb(color_a)
    rb, gb, bb = hex_to_rgb(color_b)
    return rgb_to_hex(
        (
            ra * weight_a + rb * (1 - weight_a),
            ga * weight_a + gb * (1 - weight_a),
            ba * weight_a + bb * (1 - weight_a),
        )
    )


def rgba(color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(color)
    return f"rgba({r}, {g}, {b}, {max(0.0, min(1.0, alpha)):.3f})"


def relative_luminance(color: str) -> float:
    channels = []
    for value in hex_to_rgb(color):
        c = value / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def best_text(color: str) -> str:
    """Devuelve un texto claro u oscuro con buen contraste sobre el color."""
    return "#0B1220" if relative_luminance(color) > 0.46 else "#F8FAFC"


def contrast_ratio(color_a: str, color_b: str) -> float:
    lum_a = relative_luminance(color_a)
    lum_b = relative_luminance(color_b)
    brightest = max(lum_a, lum_b)
    darkest = min(lum_a, lum_b)
    return (brightest + 0.05) / (darkest + 0.05)


def ensure_visible(color: str, background: str) -> str:
    """Ajusta un color si queda demasiado cerca del fondo (para gráficas)."""
    if contrast_ratio(color, background) >= 2.1:
        return color
    target = best_text(background)
    return mix(color, target, 0.35)


# ------------------------------------------------------------------- tema
def normalize_prefs(prefs: dict | None) -> dict:
    result = deepcopy(DEFAULT_THEME)
    if not prefs:
        return result
    for key in THEME_FIELDS:
        value = prefs.get(key)
        if value in (None, ""):
            continue
        if key == "mode":
            result[key] = "oscuro" if str(value).lower() == "oscuro" else "claro"
        elif key == "palette_name":
            result[key] = str(value)
        else:
            result[key] = normalize_hex(str(value), result[key])
    return result


def derive(prefs: dict) -> dict:
    """Calcula todos los colores derivados usados por la interfaz."""
    p = normalize_prefs(prefs)
    background = p["background_color"]
    card = p["card_color"]
    primary = p["primary_color"]
    secondary = p["secondary_color"]
    button = p["button_color"]
    highlight = p["highlight_color"]

    text = best_text(background)
    muted = mix(text, background, 0.55)
    card_text = best_text(card)
    card_muted = mix(card_text, card, 0.55)
    border = mix(text, background, 0.16)

    sidebar = (
        mix(card, background, 0.72)
        if p["mode"] == "oscuro"
        else mix(primary, background, 0.075)
    )
    sidebar_text = best_text(sidebar)
    sidebar_muted = mix(sidebar_text, sidebar, 0.55)
    nav_active = mix(primary, sidebar, 0.30 if p["mode"] == "oscuro" else 0.18)
    nav_active_text = best_text(nav_active)

    primary_soft = mix(primary, background, 0.14 if p["mode"] == "oscuro" else 0.10)
    secondary_soft = mix(secondary, background, 0.20)
    highlight_soft = mix(highlight, background, 0.18)
    button_text = best_text(button)
    highlight_text = best_text(highlight)
    hero_text = best_text(mix(primary, secondary, 0.45))

    if p["mode"] == "oscuro":
        success, danger, warning = "#4ADE80", "#F87171", "#FBBF24"
        info = mix(primary, "#FFFFFF", 0.65)
        shadow = "rgba(0, 0, 0, 0.38)"
        glow_primary = rgba(primary, 0.12)
        glow_secondary = rgba(secondary, 0.10)
    else:
        success, danger, warning = "#15803D", "#DC2626", "#B45309"
        info = primary
        shadow = rgba(primary, 0.16)
        glow_primary = rgba(primary, 0.16)
        glow_secondary = rgba(secondary, 0.28)

    chart_colors = _chart_colors(p, background)

    return {
        **p,
        "bg": background,
        "card": card,
        "primary": primary,
        "secondary": secondary,
        "button": button,
        "highlight": highlight,
        "text": text,
        "muted": muted,
        "card_text": card_text,
        "card_muted": card_muted,
        "border": border,
        "sidebar": sidebar,
        "sidebar_text": sidebar_text,
        "sidebar_muted": sidebar_muted,
        "nav_active": nav_active,
        "nav_active_text": nav_active_text,
        "primary_soft": primary_soft,
        "secondary_soft": secondary_soft,
        "highlight_soft": highlight_soft,
        "btn": button,
        "btn_text": button_text,
        "highlight_text": highlight_text,
        "hero_text": hero_text,
        "gradient": f"linear-gradient(135deg, {primary} 0%, {secondary} 100%)",
        "glow_primary": glow_primary,
        "glow_secondary": glow_secondary,
        "shadow": shadow,
        "grid": rgba(text, 0.10),
        "nav_hover": rgba(primary, 0.10),
        "success": success,
        "danger": danger,
        "warning": warning,
        "info": info,
        "success_soft": rgba(success, 0.13),
        "danger_soft": rgba(danger, 0.13),
        "warning_soft": rgba(warning, 0.14),
        "chart_colors": chart_colors,
    }


def _chart_colors(prefs: dict, background: str) -> list[str]:
    primary = prefs["primary_color"]
    highlight = prefs["highlight_color"]
    secondary = prefs["secondary_color"]
    candidates = [
        ensure_visible(primary, background),
        ensure_visible(highlight, background),
        ensure_visible(mix(primary, highlight, 0.55), background),
        ensure_visible(mix(secondary, primary, 0.45), background),
        "#8B5CF6",
        "#0EA5E9",
        "#F97316",
        "#EC4899",
        "#14B8A6",
        "#F43F5E",
        "#84CC16",
        "#6366F1",
        "#A855F7",
        "#64748B",
    ]
    colors: list[str] = []
    for color in candidates:
        if color not in colors:
            colors.append(color)
    return colors


def css_variables(prefs: dict) -> str:
    d = derive(prefs)
    variables = {
        "--mf-primary": d["primary"],
        "--mf-secondary": d["secondary"],
        "--mf-bg": d["bg"],
        "--mf-card": d["card"],
        "--mf-text": d["text"],
        "--mf-muted": d["muted"],
        "--mf-card-text": d["card_text"],
        "--mf-card-muted": d["card_muted"],
        "--mf-border": d["border"],
        "--mf-sidebar": d["sidebar"],
        "--mf-sidebar-text": d["sidebar_text"],
        "--mf-sidebar-muted": d["sidebar_muted"],
        "--mf-nav-active": d["nav_active"],
        "--mf-nav-active-text": d["nav_active_text"],
        "--mf-primary-soft": d["primary_soft"],
        "--mf-secondary-soft": d["secondary_soft"],
        "--mf-highlight-soft": d["highlight_soft"],
        "--mf-btn": d["btn"],
        "--mf-btn-text": d["btn_text"],
        "--mf-highlight": d["highlight"],
        "--mf-highlight-text": d["highlight_text"],
        "--mf-hero-text": d["hero_text"],
        "--mf-gradient": d["gradient"],
        "--mf-glow-1": d["glow_primary"],
        "--mf-glow-2": d["glow_secondary"],
        "--mf-shadow": d["shadow"],
        "--mf-grid": d["grid"],
        "--mf-nav-hover": d["nav_hover"],
        "--mf-success": d["success"],
        "--mf-danger": d["danger"],
        "--mf-warning": d["warning"],
        "--mf-info": d["info"],
        "--mf-success-soft": d["success_soft"],
        "--mf-danger-soft": d["danger_soft"],
        "--mf-warning-soft": d["warning_soft"],
    }
    body = "\n".join(f"    {key}: {value};" for key, value in variables.items())
    return f":root {{\n{body}\n}}"


def chart_colors(prefs: dict) -> list[str]:
    return derive(prefs)["chart_colors"]


def preset_name(prefs: dict) -> str:
    candidate = normalize_prefs(prefs)
    for name, preset in PRESETS.items():
        normalized = normalize_prefs(preset)
        if all(
            candidate[field] == normalized[field]
            for field in THEME_FIELDS
            if field != "palette_name"
        ):
            return name
    return "Personalizada"


def signature(prefs: dict) -> str:
    payload = json.dumps(normalize_prefs(prefs), sort_keys=True)
    return hashlib.md5(payload.encode("utf-8")).hexdigest()[:12]
