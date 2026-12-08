"""Procesamiento de imágenes para las metas de ahorro (Pillow)."""

from __future__ import annotations

import base64
import io
import uuid
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent.parent
GOALS_DIR = BASE_DIR / "uploads" / "goals"
MAX_BYTES = 10 * 1024 * 1024
MAX_SIDE = 1200


def ensure_dirs() -> None:
    GOALS_DIR.mkdir(parents=True, exist_ok=True)


def load_uploaded_image(uploaded_file) -> Image.Image:
    data = uploaded_file.getvalue()
    if not data:
        raise ValueError("El archivo está vacío.")
    if len(data) > MAX_BYTES:
        raise ValueError("La imagen pesa más de 10 MB. Usa una más ligera.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValueError("No pudimos leer la imagen. Usa JPG, PNG o WEBP válido.")
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        return background
    return image.convert("RGB")


def save_goal_image(uploaded_file) -> str:
    ensure_dirs()
    image = load_uploaded_image(uploaded_file)
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    filename = f"goal_{uuid.uuid4().hex[:12]}.jpg"
    path = GOALS_DIR / filename
    image.convert("RGB").save(path, "JPEG", quality=87, optimize=True)
    return f"uploads/goals/{filename}"


def delete_image(rel_path: str | None) -> bool:
    if not rel_path:
        return False
    path = (BASE_DIR / rel_path).resolve()
    try:
        path.relative_to(GOALS_DIR.resolve())
    except ValueError:
        return False
    if path.is_file():
        path.unlink()
        return True
    return False


@lru_cache(maxsize=256)
def _cached_base64(path_str: str, width: int, height: int) -> str:
    with Image.open(path_str) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((width, height))
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=82)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def image_to_base64(rel_path: str, size: tuple[int, int] = (640, 420)) -> str:
    if not rel_path:
        return ""
    path = (BASE_DIR / rel_path).resolve()
    if not path.is_file():
        return ""
    try:
        return _cached_base64(str(path), size[0], size[1])
    except Exception:
        return ""
