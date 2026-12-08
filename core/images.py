"""Procesamiento de imágenes con Pillow: validación, guardado y paletas."""

from __future__ import annotations

import base64
import io
import uuid
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"

MAX_BYTES = 12 * 1024 * 1024  # 12 MB
MAX_SIDE = 1000  # lado máximo al guardar
PLACEHOLDER_SIZE = (600, 750)


def ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def load_uploaded_image(uploaded_file) -> Image.Image:
    """Valida y convierte un archivo subido (o de cámara) en imagen RGB."""
    data = uploaded_file.getvalue()
    if not data:
        raise ValueError("El archivo está vacío. Intenta con otra imagen.")
    if len(data) > MAX_BYTES:
        raise ValueError("La imagen pesa más de 12 MB. Usa una más ligera.")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValueError(
            "No pudimos leer la imagen. Asegúrate de que sea un archivo JPG, PNG o WEBP válido."
        )

    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.getchannel("A"))
        return background
    return img.convert("RGB")


def save_image(img: Image.Image, prefix: str = "prenda") -> tuple[str, str]:
    """Redimensiona, guarda como JPEG y devuelve (ruta relativa, color dominante)."""
    ensure_dirs()
    img = img.copy()
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.jpg"
    path = UPLOAD_DIR / filename
    img.convert("RGB").save(path, "JPEG", quality=88, optimize=True)
    dominant = dominant_color(img)
    return f"uploads/{filename}", dominant


def delete_image(rel_path: str | None) -> bool:
    """Borra un archivo de imagen solo si vive dentro de uploads/."""
    if not rel_path:
        return False
    path = (BASE_DIR / rel_path).resolve()
    try:
        path.relative_to(UPLOAD_DIR.resolve())
    except ValueError:
        return False
    if path.is_file():
        path.unlink()
        return True
    return False


# ------------------------------------------------------------------ colores
def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    if len(value) != 6:
        return (204, 204, 204)
    try:
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (204, 204, 204)


def color_distance(hex_a: str, hex_b: str) -> float:
    """Distancia euclidiana aproximada entre dos colores (0 a ~441)."""
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    return ((ra - rb) ** 2 + (ga - gb) ** 2 + (ba - bb) ** 2) ** 0.5


def _dedupe_similar(hexes: list[str], threshold: float = 26) -> list[str]:
    result: list[str] = []
    for candidate in hexes:
        if all(color_distance(candidate, kept) > threshold for kept in result):
            result.append(candidate)
    return result


def dominant_palette(img: Image.Image, n: int = 5) -> list[str]:
    """Extrae los colores dominantes de una imagen usando cuantización."""
    small = img.convert("RGB")
    small.thumbnail((96, 96))
    try:
        quant = small.quantize(colors=max(2, n), method=Image.Quantize.MEDIANCUT)
        palette = quant.getpalette() or []
        data = (
            quant.get_flattened_data()
            if hasattr(quant, "get_flattened_data")
            else quant.getdata()
        )
        counts = Counter(data)
        colors: list[str] = []
        for index, _count in counts.most_common(n):
            rgb = palette[index * 3 : index * 3 + 3]
            if len(rgb) == 3:
                colors.append(_rgb_to_hex(tuple(rgb)))  # type: ignore[arg-type]
        colors = _dedupe_similar(colors)
        return colors or ["#CCCCCC"]
    except Exception:
        return ["#CCCCCC"]


def dominant_color(img: Image.Image) -> str:
    palette = dominant_palette(img, n=3)
    return palette[0] if palette else "#CCCCCC"


def hex_luminance(hex_value: str) -> float:
    r, g, b = hex_to_rgb(hex_value)
    return 0.299 * r + 0.587 * g + 0.114 * b


def analyze_reference(img: Image.Image) -> dict:
    """Análisis local (sin IA) de una imagen de referencia."""
    palette = dominant_palette(img, n=5)
    thumb = img.convert("L")
    thumb.thumbnail((64, 64))
    pixels = list(thumb.getdata())
    brightness = sum(pixels) / len(pixels) if pixels else 0
    if brightness >= 185:
        tone = "clara"
    elif brightness <= 90:
        tone = "oscura"
    else:
        tone = "equilibrada"
    return {"palette": palette, "tone": tone, "brightness": round(brightness)}


def distance_to_similarity(distance: float) -> int:
    """Traduce una distancia de color a un porcentaje legible (5–99)."""
    return int(max(5, min(99, round(100 - distance / 4.5))))


# --------------------------------------------------------------- utilidades
@lru_cache(maxsize=512)
def _encode_cached(path_str: str, max_width: int, max_height: int) -> str:
    with Image.open(path_str) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((max_width, max_height))
        buffer = io.BytesIO()
        img.save(buffer, "JPEG", quality=82)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def image_to_base64(rel_path: str, size: tuple[int, int] = (560, 700)) -> str:
    path = (BASE_DIR / rel_path).resolve()
    return _encode_cached(str(path), size[0], size[1])


@lru_cache(maxsize=1)
def placeholder_base64() -> str:
    """Placeholder bonito cuando una prenda no tiene foto disponible."""
    width, height = PLACEHOLDER_SIZE
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    # Degradado vertical rosa -> lila
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(255 * (1 - ratio) + 233 * ratio)
        g = int(227 * (1 - ratio) + 226 * ratio)
        b = int(239 * (1 - ratio) + 255 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    draw.ellipse((width * 0.22, height * 0.2, width * 0.78, height * 0.76), fill=(255, 255, 255))
    try:
        font = ImageFont.load_default(size=34)
    except TypeError:
        font = ImageFont.load_default()
    text = "FitCheck"
    bbox = draw.textbbox((0, 0), text, font=font)
    draw.text(
        ((width - (bbox[2] - bbox[0])) / 2, (height - (bbox[3] - bbox[1])) / 2),
        text,
        fill=(255, 77, 141),
        font=font,
    )
    buffer = io.BytesIO()
    img.save(buffer, "JPEG", quality=85)
    return base64.b64encode(buffer.getvalue()).decode("ascii")
