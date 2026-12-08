"""Lógica de outfits: validación, combinación aleatoria y recomendaciones.

Todas las funciones trabajan con los dicts que devuelve core.db (prendas y
outfits), de modo que la lógica se puede probar sin Streamlit.
"""

from __future__ import annotations

import random
from collections import Counter

from .constants import (
    ACCESSORIES,
    BOTTOMS,
    CATEGORY_TEMP_BONUS,
    COLOR_SWATCHES,
    DRESSES,
    NEUTRAL_COLORS,
    OCCASION_CATEGORY_BONUS,
    OCCASION_STYLE_FIT,
    OUTERWEAR,
    SEASON_TEMP_BONUS,
    SHOES,
    TOPS,
    temp_bucket,
)
from .images import color_distance, distance_to_similarity

#: Categorías de las que solo cabe una prenda por outfit (accesorios aparte).
SINGLE_PIECE_CATEGORIES = [
    "Playeras",
    "Blusas",
    "Pantalones",
    "Faldas",
    "Vestidos",
    "Zapatos",
    "Chamarras",
]


# ------------------------------------------------------------------ validación
def validate_outfit(garments: list[dict]) -> tuple[list[str], list[str]]:
    """Devuelve (errores, advertencias) para una combinación de prendas.

    Los errores impiden guardar el outfit; las advertencias solo avisan.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if not garments:
        return ["Selecciona al menos una prenda."], []

    categories = [g["category"] for g in garments]
    for category in SINGLE_PIECE_CATEGORIES:
        if categories.count(category) > 1:
            errors.append(f"Incluye solo una prenda de la categoría «{category}».")
    if categories.count("Accesorios") > 3:
        errors.append("Puedes incluir como máximo 3 accesorios.")

    has_dress = "Vestidos" in categories
    has_top = any(category in TOPS for category in categories)
    has_bottom = any(category in BOTTOMS for category in categories)
    has_shoes = "Zapatos" in categories

    if has_dress and (has_top or has_bottom):
        errors.append(
            "Un vestido ya es la base del outfit: no lo combines con playeras, "
            "blusas, pantalones ni faldas."
        )
    if not has_dress:
        if not has_top:
            errors.append("Falta una parte superior (playera o blusa).")
        if not has_bottom:
            errors.append("Falta una parte inferior (pantalón o falda).")
    if not has_shoes:
        errors.append("Falta el calzado (zapatos).")

    accent_colors = {
        g["color"]
        for g in garments
        if g["color"] not in NEUTRAL_COLORS and g["color"] != "Multicolor"
    }
    if len(accent_colors) > 3:
        warnings.append(
            "Hay más de 3 colores protagonistas en el look; podría verse cargado."
        )
    styles = {g["style"] for g in garments}
    if len(styles) > 2:
        warnings.append(
            "Estás mezclando más de 2 estilos; revisa si el resultado te convence."
        )
    return errors, warnings


def wardrobe_gaps(garments: list[dict]) -> list[str]:
    """Indica qué falta para poder armar un outfit completo."""
    categories = {g["category"] for g in garments}
    gaps: list[str] = []
    if "Zapatos" not in categories:
        gaps.append("Zapatos")
    if "Vestidos" not in categories:
        if not (categories & TOPS):
            gaps.append("una parte superior (playera o blusa)")
        if not (categories & BOTTOMS):
            gaps.append("una parte inferior (pantalón o falda)")
    return gaps


# ------------------------------------------------------------ outfit aleatorio
def _affinity_weight(garment: dict, occasion: str | None, style: str | None) -> float:
    weight = 1.0
    if style and garment["style"] == style:
        weight += 3.0
    if occasion:
        if garment["style"] in OCCASION_STYLE_FIT.get(occasion, set()):
            weight += 1.2
        weight += OCCASION_CATEGORY_BONUS.get(occasion, {}).get(garment["category"], 0.0)
    return max(0.2, weight)


def _pick(pool: list[dict], weights: list[float]) -> dict:
    return random.choices(pool, weights=weights, k=1)[0]


def random_outfit(
    garments: list[dict],
    occasion: str | None = None,
    style: str | None = None,
    temperature: float | None = None,
) -> tuple[list[dict] | None, str | None]:
    """Genera un outfit válido al azar. Devuelve (prendas, mensaje_error)."""
    if not garments:
        return None, "Primero registra algunas prendas en tu armario."

    by_category: dict[str, list[dict]] = {}
    for garment in garments:
        by_category.setdefault(garment["category"], []).append(garment)

    tops = by_category.get("Playeras", []) + by_category.get("Blusas", [])
    bottoms = by_category.get("Pantalones", []) + by_category.get("Faldas", [])
    dresses = by_category.get("Vestidos", [])
    shoes = by_category.get("Zapatos", [])

    if not shoes:
        return None, "Necesitas registrar al menos unos zapatos para completar un outfit."
    can_separate = bool(tops and bottoms)
    can_dress = bool(dresses)
    if not can_separate and not can_dress:
        return None, (
            "Necesitas un vestido, o una parte superior + una parte inferior, "
            "para armar un outfit."
        )

    def weights(pool: list[dict]) -> list[float]:
        return [_affinity_weight(g, occasion, style) for g in pool]

    use_dress = can_dress and (not can_separate or random.random() < 0.45)
    if use_dress:
        combo = [_pick(dresses, weights(dresses)), _pick(shoes, weights(shoes))]
    else:
        combo = [
            _pick(tops, weights(tops)),
            _pick(bottoms, weights(bottoms)),
            _pick(shoes, weights(shoes)),
        ]

    outers = by_category.get("Chamarras", [])
    if outers:
        include_outer = False
        if temperature is not None:
            if temperature <= 16:
                include_outer = random.random() < 0.85
            elif temperature <= 22:
                include_outer = random.random() < 0.2
        else:
            include_outer = random.random() < 0.3
        if include_outer:
            combo.append(_pick(outers, weights(outers)))

    accessories = by_category.get("Accesorios", [])
    if accessories and random.random() < 0.5:
        combo.append(_pick(accessories, weights(accessories)))

    errors, _ = validate_outfit(combo)
    if errors:
        return None, "No se pudo armar una combinación válida con tu armario."
    return combo, None


# ------------------------------------------------------------- recomendador
def score_garment(
    garment: dict,
    occasion: str,
    style: str,
    temperature: float,
    preferred_colors: list[str],
) -> float:
    """Puntúa qué tan adecuada es una prenda para la petición del usuario."""
    score = 0.0
    if style and garment["style"] == style:
        score += 4.0
    elif occasion and garment["style"] in OCCASION_STYLE_FIT.get(occasion, set()):
        score += 1.2

    score += OCCASION_CATEGORY_BONUS.get(occasion, {}).get(garment["category"], 0.0)

    bucket = temp_bucket(temperature)
    score += SEASON_TEMP_BONUS.get(garment.get("season", "Todo el año"), {}).get(bucket, 0.0)
    score += CATEGORY_TEMP_BONUS.get(bucket, {}).get(garment["category"], 0.0)

    if preferred_colors and garment["color"] in preferred_colors:
        score += 3.0
    elif garment["color"] in NEUTRAL_COLORS:
        score += 0.8
    if garment.get("color") == "Multicolor" and preferred_colors:
        score += 0.5
    return score


def _combo_synergy(garments: list[dict]) -> float:
    styles = Counter(g["style"] for g in garments)
    synergy = 2.0 * (max(styles.values()) - 1)
    accent_colors = {
        g["color"]
        for g in garments
        if g["color"] not in NEUTRAL_COLORS and g["color"] != "Multicolor"
    }
    if len(accent_colors) <= 2:
        synergy += 1.0
    elif len(accent_colors) > 3:
        synergy -= 0.75 * (len(accent_colors) - 3)
    return synergy


def _combo_reasons(
    garments: list[dict],
    occasion: str,
    style: str,
    temperature: float,
    preferred_colors: list[str],
) -> list[str]:
    reasons: list[str] = []
    if style and any(g["style"] == style for g in garments):
        reasons.append(f"Estilo {style}")
    if occasion and any(g["style"] in OCCASION_STYLE_FIT.get(occasion, set()) for g in garments):
        reasons.append(f"Ideal para {occasion.lower()}")
    if preferred_colors and any(g["color"] in preferred_colors for g in garments):
        reasons.append("Incluye tus colores favoritos")
    accent_colors = {
        g["color"]
        for g in garments
        if g["color"] not in NEUTRAL_COLORS and g["color"] != "Multicolor"
    }
    if len(accent_colors) <= 1:
        reasons.append("Paleta fácil de combinar")
    bucket = temp_bucket(temperature)
    if bucket == "frío" and any(g["category"] == "Chamarras" for g in garments):
        reasons.append("Abriga para el frío")
    if bucket == "caluroso" and not any(g["category"] == "Chamarras" for g in garments):
        reasons.append("Fresco para el calor")
    return reasons[:4] or ["Combina con lo que tienes"]


def recommend_outfits(
    garments: list[dict],
    occasion: str,
    style: str,
    temperature: float,
    preferred_colors: list[str],
    top_n: int = 3,
) -> list[dict]:
    """Genera hasta `top_n` outfits completos y válidos, ordenados por afinidad."""
    if not garments:
        return []

    scores = {
        g["id"]: score_garment(g, occasion, style, temperature, preferred_colors)
        for g in garments
    }

    def best(categories: set[str], limit: int) -> list[dict]:
        pool = [g for g in garments if g["category"] in categories]
        return sorted(pool, key=lambda g: scores[g["id"]], reverse=True)[:limit]

    tops = best(TOPS, 4)
    bottoms = best(BOTTOMS, 4)
    dresses = best(DRESSES, 4)
    shoes = best(SHOES, 3)
    outers = best(OUTERWEAR, 2)
    accessories = best(ACCESSORIES, 2)

    combos: list[dict] = []
    seen: set[frozenset[int]] = set()
    cold = temp_bucket(temperature) == "frío"

    def add(combo: list[dict]) -> None:
        key = frozenset(g["id"] for g in combo)
        if not key or key in seen:
            return
        errors, _ = validate_outfit(combo)
        if errors:
            return
        seen.add(key)
        total = sum(scores[g["id"]] for g in combo) + _combo_synergy(combo)
        combos.append(
            {
                "garments": combo,
                "score": total,
                "key": "-".join(str(i) for i in sorted(key)),
                "reasons": _combo_reasons(
                    combo, occasion, style, temperature, preferred_colors
                ),
            }
        )

    if not shoes:
        return []

    accessory = accessories[0] if accessories else None
    add_accessory = accessory is not None and scores[accessory["id"]] >= 2.0

    for dress in dresses:
        for shoe in shoes:
            add([dress, shoe])
            if cold and outers:
                add([dress, shoe, outers[0]])
            if add_accessory:
                add([dress, shoe, accessory])

    for top in tops:
        for bottom in bottoms:
            for shoe in shoes:
                add([top, bottom, shoe])
                if cold and outers:
                    add([top, bottom, shoe, outers[0]])
                if add_accessory:
                    add([top, bottom, shoe, accessory])

    if not combos:
        return []

    combos.sort(key=lambda c: c["score"], reverse=True)
    best_score = combos[0]["score"] or 1.0
    for combo in combos:
        combo["match"] = int(round(70 + 28 * min(1.0, combo["score"] / best_score)))

    # Diversidad: evitar que los 3 looks compartan la misma prenda base.
    selected: list[dict] = []
    used_anchors: set[int] = set()
    for combo in combos:
        anchor = next(
            (g["id"] for g in combo["garments"] if g["category"] == "Vestidos"), None
        )
        if anchor is None:
            anchor = next(
                (g["id"] for g in combo["garments"] if g["category"] in TOPS), None
            )
        if anchor is None:
            anchor = combo["garments"][0]["id"]
        if anchor in used_anchors:
            continue
        selected.append(combo)
        used_anchors.add(anchor)
        if len(selected) >= top_n:
            break

    if len(selected) < top_n:
        selected_keys = {c["key"] for c in selected}
        for combo in combos:
            if combo["key"] in selected_keys:
                continue
            selected.append(combo)
            selected_keys.add(combo["key"])
            if len(selected) >= top_n:
                break
    return selected


# --------------------------------------------- inspiración (solo color local)
def propose_from_palette(
    garments: list[dict],
    palette: list[str],
    wanted_categories: list[str],
    style: str | None = None,
) -> dict | None:
    """Propone un outfit con las prendas cuyo color se acerca a la paleta.

    No detecta prendas con IA: compara colores dominantes de la referencia
    contra los colores guardados de cada prenda. Si se indica un estilo, las
    prendas de ese estilo tienen preferencia al ordenar las coincidencias.
    """
    palette = [color for color in palette if color]
    if not garments or not palette:
        return None

    def distance(garment: dict) -> float:
        garment_hex = garment.get("dominant_color") or COLOR_SWATCHES.get(
            garment.get("color", ""), "#CCCCCC"
        )
        return min(color_distance(garment_hex, color) for color in palette)

    distances = {g["id"]: distance(g) for g in garments}
    # Distancia efectiva: pequeña ventaja para las prendas del estilo elegido.
    ranks = {
        g["id"]: distances[g["id"]] * (0.85 if style and g["style"] == style else 1.0)
        for g in garments
    }

    def closest(categories: set[str], limit: int = 2) -> list[dict]:
        pool = [g for g in garments if g["category"] in categories]
        return sorted(pool, key=lambda g: ranks[g["id"]])[:limit]

    tops = closest(TOPS)
    bottoms = closest(BOTTOMS)
    dresses = closest(DRESSES)
    shoes = closest(SHOES)
    outers = closest(OUTERWEAR, 1)
    accessories = closest(ACCESSORIES, 1)
    owned_categories = {g["category"] for g in garments}

    options: list[tuple[list[dict], float]] = []
    if dresses and shoes:
        for dress in dresses:
            for shoe in shoes:
                avg = (ranks[dress["id"]] + ranks[shoe["id"]]) / 2
                options.append(([dress, shoe], avg))
    if tops and bottoms:
        for top in tops:
            for bottom in bottoms:
                if shoes:
                    for shoe in shoes:
                        avg = (
                            ranks[top["id"]]
                            + ranks[bottom["id"]]
                            + ranks[shoe["id"]]
                        ) / 3
                        options.append(([top, bottom, shoe], avg))
                else:
                    avg = (ranks[top["id"]] + ranks[bottom["id"]]) / 2
                    options.append(([top, bottom], avg))
    if not options:
        if dresses:
            options.append(([dresses[0]], ranks[dresses[0]["id"]]))
        elif tops or bottoms:
            partial = ([tops[0]] if tops else []) + ([bottoms[0]] if bottoms else [])
            if shoes:
                partial.append(shoes[0])
            options.append((partial, sum(ranks[g["id"]] for g in partial) / len(partial)))
        else:
            best_garment = min(garments, key=lambda g: ranks[g["id"]])
            options.append(([best_garment], ranks[best_garment["id"]]))

    def structure_fit(combo: list[dict]) -> int:
        categories = {g["category"] for g in combo}
        fit = 0
        if any(c in wanted_categories for c in DRESSES) and "Vestidos" in categories:
            fit += 1
        if any(c in wanted_categories for c in TOPS) and (categories & TOPS):
            fit += 1
        if any(c in wanted_categories for c in BOTTOMS) and (categories & BOTTOMS):
            fit += 1
        if "Zapatos" in wanted_categories and "Zapatos" in categories:
            fit += 1
        return fit

    combo, avg_distance = min(
        options, key=lambda option: option[1] - 20 * structure_fit(option[0])
    )

    # Añadir accesorios o chamarra solo si la referencia los incluye y el color encaja.
    if (
        "Accesorios" in wanted_categories
        and accessories
        and accessories[0] not in combo
        and distances[accessories[0]["id"]] <= 130
    ):
        combo = combo + [accessories[0]]
    if (
        "Chamarras" in wanted_categories
        and outers
        and outers[0] not in combo
        and distances[outers[0]["id"]] <= 130
    ):
        combo = combo + [outers[0]]

    core_distances = [distances[g["id"]] for g in combo]
    avg_distance = sum(core_distances) / len(core_distances) if core_distances else avg_distance

    combo_categories = {g["category"] for g in combo}
    has_dress = "Vestidos" in combo_categories

    missing = [c for c in wanted_categories if c not in owned_categories]

    needed_slots: list[str] = []
    if "Zapatos" not in combo_categories:
        needed_slots.append("zapatos")
    if not has_dress:
        if not (combo_categories & TOPS):
            needed_slots.append("una playera o blusa")
        if not (combo_categories & BOTTOMS):
            needed_slots.append("un pantalón o falda")

    weak: list[str] = []
    for category in wanted_categories:
        pool = [g for g in garments if g["category"] == category]
        if pool and min(distances[g["id"]] for g in pool) > 140:
            weak.append(
                f"Tienes «{category}», pero ningún color se acerca mucho a la paleta."
            )

    interesting = [g for g in garments if g["category"] in wanted_categories] or garments
    matches = sorted(interesting, key=lambda g: ranks[g["id"]])[:8]

    return {
        "garments": combo,
        "matches": matches,
        "distances": distances,
        "missing": missing,
        "needed_slots": needed_slots,
        "weak": weak,
        "similarity": distance_to_similarity(avg_distance),
        "avg_distance": avg_distance,
    }
