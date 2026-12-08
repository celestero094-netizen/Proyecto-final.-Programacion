"""Constantes compartidas por toda la aplicación FitCheck."""

# ---------------------------------------------------------------- categorías
CATEGORIES = [
    "Playeras",
    "Blusas",
    "Pantalones",
    "Faldas",
    "Vestidos",
    "Zapatos",
    "Chamarras",
    "Accesorios",
]

CATEGORY_SINGULAR = {
    "Playeras": "Playera",
    "Blusas": "Blusa",
    "Pantalones": "Pantalón",
    "Faldas": "Falda",
    "Vestidos": "Vestido",
    "Zapatos": "Zapatos",
    "Chamarras": "Chamarra",
    "Accesorios": "Accesorio",
}

CATEGORY_EMOJIS = {
    "Playeras": "👕",
    "Blusas": "👚",
    "Pantalones": "👖",
    "Faldas": "👗",
    "Vestidos": "👗",
    "Zapatos": "👟",
    "Chamarras": "🧥",
    "Accesorios": "👜",
}

TOPS = {"Playeras", "Blusas"}
BOTTOMS = {"Pantalones", "Faldas"}
DRESSES = {"Vestidos"}
SHOES = {"Zapatos"}
OUTERWEAR = {"Chamarras"}
ACCESSORIES = {"Accesorios"}

# ------------------------------------------------------------------- estilos
STYLES = [
    "Aesthetic",
    "Streetwear",
    "Casual",
    "Elegante",
    "Minimalista",
    "Deportivo",
]

SEASONS = ["Verano", "Otoño", "Invierno", "Primavera", "Todo el año"]

OCCASIONS = [
    "Escuela",
    "Universidad",
    "Fiesta",
    "Cita",
    "Salida casual",
    "Evento formal",
]

# -------------------------------------------------------------------- colores
COLOR_SWATCHES = {
    "Negro": "#1F1B24",
    "Blanco": "#F7F5F2",
    "Gris": "#9AA0A6",
    "Beige": "#D9C7A7",
    "Café": "#7A5230",
    "Rojo": "#D62828",
    "Rosa": "#F48FB1",
    "Naranja": "#F77F00",
    "Amarillo": "#F6C445",
    "Verde": "#4C9F70",
    "Celeste": "#8ED1E8",
    "Azul": "#2A6FDB",
    "Azul marino": "#1B2A4A",
    "Morado": "#7C5CFF",
    "Plateado": "#C0C0C0",
    "Dorado": "#D4AF37",
    "Multicolor": "#FF4D8D",
}
COLORS = list(COLOR_SWATCHES)
NEUTRAL_COLORS = {
    "Negro",
    "Blanco",
    "Gris",
    "Beige",
    "Café",
    "Azul marino",
    "Plateado",
    "Dorado",
}

# --------------------------------------------------------- afinidad de estilo
OCCASION_STYLE_FIT = {
    "Escuela": {"Casual", "Deportivo", "Streetwear", "Minimalista"},
    "Universidad": {"Casual", "Streetwear", "Minimalista", "Deportivo", "Aesthetic"},
    "Fiesta": {"Elegante", "Aesthetic", "Streetwear"},
    "Cita": {"Aesthetic", "Elegante", "Casual", "Minimalista"},
    "Salida casual": {"Streetwear", "Casual", "Aesthetic", "Deportivo"},
    "Evento formal": {"Elegante", "Minimalista"},
}

# Puntos extra por categoría según la ocasión.
OCCASION_CATEGORY_BONUS = {
    "Escuela": {"Playeras": 1.5, "Pantalones": 1.2, "Zapatos": 1.0, "Chamarras": 0.6, "Accesorios": 0.3},
    "Universidad": {"Playeras": 1.0, "Blusas": 0.7, "Pantalones": 1.0, "Faldas": 0.4, "Zapatos": 1.0, "Accesorios": 0.4},
    "Fiesta": {"Vestidos": 2.0, "Faldas": 1.2, "Blusas": 1.2, "Zapatos": 1.0, "Accesorios": 0.8, "Chamarras": 0.2},
    "Cita": {"Vestidos": 1.8, "Blusas": 1.0, "Faldas": 1.0, "Pantalones": 0.4, "Zapatos": 1.0, "Accesorios": 0.6},
    "Salida casual": {"Playeras": 1.0, "Pantalones": 1.0, "Faldas": 0.6, "Vestidos": 0.8, "Zapatos": 1.0, "Chamarras": 0.5, "Accesorios": 0.4},
    "Evento formal": {"Vestidos": 2.0, "Blusas": 1.2, "Pantalones": 0.8, "Faldas": 1.0, "Zapatos": 1.2, "Accesorios": 0.8},
}

# ------------------------------------------------------------ clima/temporada
SEASON_TEMP_BONUS = {
    "Verano": {"caluroso": 2.0, "templado": 0.5, "frío": -1.5},
    "Otoño": {"caluroso": -0.5, "templado": 1.5, "frío": 1.0},
    "Invierno": {"caluroso": -2.0, "templado": 0.5, "frío": 2.0},
    "Primavera": {"caluroso": 1.0, "templado": 1.5, "frío": 0.0},
    "Todo el año": {"caluroso": 0.75, "templado": 0.75, "frío": 0.75},
}

CATEGORY_TEMP_BONUS = {
    "caluroso": {"Chamarras": -2.0, "Vestidos": 0.5, "Faldas": 0.5, "Playeras": 0.5},
    "templado": {},
    "frío": {"Chamarras": 1.0, "Pantalones": 0.5, "Vestidos": -0.4, "Faldas": -0.4},
}


def temp_bucket(temp_c: float) -> str:
    """Convierte una temperatura en grados a categoría de clima."""
    if temp_c >= 25:
        return "caluroso"
    if temp_c <= 14:
        return "frío"
    return "templado"


# ------------------------------------------------------------------ gráficas
PLOTLY_COLORS = [
    "#FF4D8D",
    "#7C5CFF",
    "#FF9F68",
    "#3EC5C0",
    "#F7C948",
    "#5B8DEF",
    "#F06AAE",
    "#8E7BEF",
]
