"""Capa de datos de FitCheck sobre SQLite.

Todas las funciones abren una conexión corta y devuelven estructuras simples
(dicts / listas de dicts) para que las vistas no dependan de sqlite3.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "fitcheck.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS garments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    color TEXT NOT NULL,
    style TEXT NOT NULL,
    season TEXT NOT NULL,
    image_path TEXT NOT NULL,
    dominant_color TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS outfits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    occasion TEXT,
    style TEXT,
    is_favorite INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS outfit_items (
    outfit_id INTEGER NOT NULL REFERENCES outfits(id) ON DELETE CASCADE,
    garment_id INTEGER NOT NULL REFERENCES garments(id) ON DELETE CASCADE,
    PRIMARY KEY (outfit_id, garment_id)
);

CREATE INDEX IF NOT EXISTS idx_garments_category ON garments(category);
CREATE INDEX IF NOT EXISTS idx_outfit_items_garment ON outfit_items(garment_id);
"""


@contextmanager
def connect():
    """Abre una conexión con foreign keys activas y commit automático."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Crea las tablas si no existen. Es seguro llamarla en cada arranque."""
    with connect() as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------- prendas
def add_garment(
    name: str,
    category: str,
    color: str,
    style: str,
    season: str,
    image_path: str,
    dominant_color: str | None = None,
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO garments (name, category, color, style, season, image_path, dominant_color)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, category, color, style, season, image_path, dominant_color),
        )
        return int(cur.lastrowid)


def update_garment(garment_id: int, **fields) -> None:
    allowed = {"name", "category", "color", "style", "season", "image_path", "dominant_color"}
    data = {key: value for key, value in fields.items() if key in allowed}
    if not data:
        return
    assignments = ", ".join(f"{key} = ?" for key in data)
    with connect() as conn:
        conn.execute(
            f"UPDATE garments SET {assignments} WHERE id = ?",
            (*data.values(), garment_id),
        )


def delete_garment(garment_id: int) -> str | None:
    """Elimina una prenda y devuelve su ruta de imagen para borrar el archivo."""
    with connect() as conn:
        row = conn.execute(
            "SELECT image_path FROM garments WHERE id = ?", (garment_id,)
        ).fetchone()
        conn.execute("DELETE FROM garments WHERE id = ?", (garment_id,))
        return row["image_path"] if row else None


def get_garment(garment_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM garments WHERE id = ?", (garment_id,)).fetchone()
        return dict(row) if row else None


def list_garments(
    category: str | None = None,
    style: str | None = None,
    season: str | None = None,
) -> list[dict]:
    clauses = []
    params: list = []
    if category:
        clauses.append("category = ?")
        params.append(category)
    if style:
        clauses.append("style = ?")
        params.append(style)
    if season:
        clauses.append("season = ?")
        params.append(season)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM garments {where} ORDER BY created_at DESC, id DESC", params
        ).fetchall()
        return [dict(row) for row in rows]


def count_garments() -> int:
    with connect() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM garments").fetchone()[0])


# ---------------------------------------------------------------- outfits
def add_outfit(
    name: str,
    occasion: str | None,
    style: str | None,
    garment_ids: list[int],
    is_favorite: bool = False,
) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO outfits (name, occasion, style, is_favorite) VALUES (?, ?, ?, ?)",
            (name, occasion, style, 1 if is_favorite else 0),
        )
        outfit_id = int(cur.lastrowid)
        conn.executemany(
            "INSERT OR IGNORE INTO outfit_items (outfit_id, garment_id) VALUES (?, ?)",
            [(outfit_id, garment_id) for garment_id in garment_ids],
        )
        return outfit_id


def list_outfits(favorites_only: bool = False) -> list[dict]:
    where = "WHERE o.is_favorite = 1" if favorites_only else ""
    with connect() as conn:
        rows = conn.execute(
            f"""
            SELECT o.*, COUNT(oi.garment_id) AS item_count
            FROM outfits o
            LEFT JOIN outfit_items oi ON oi.outfit_id = o.id
            {where}
            GROUP BY o.id
            ORDER BY o.is_favorite DESC, o.created_at DESC, o.id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def get_outfit_garments(outfit_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT g.*
            FROM garments g
            JOIN outfit_items oi ON oi.garment_id = g.id
            WHERE oi.outfit_id = ?
            ORDER BY g.category, g.name
            """,
            (outfit_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def delete_outfit(outfit_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM outfits WHERE id = ?", (outfit_id,))


def toggle_favorite(outfit_id: int) -> int:
    """Cambia el estado de favorito y devuelve el nuevo valor (0/1)."""
    with connect() as conn:
        row = conn.execute(
            "SELECT is_favorite FROM outfits WHERE id = ?", (outfit_id,)
        ).fetchone()
        if row is None:
            return 0
        new_value = 0 if row["is_favorite"] else 1
        conn.execute(
            "UPDATE outfits SET is_favorite = ? WHERE id = ?", (new_value, outfit_id)
        )
        return new_value


def garment_outfit_count(garment_id: int) -> int:
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) FROM outfit_items WHERE garment_id = ?", (garment_id,)
            ).fetchone()[0]
        )


# ---------------------------------------------------------------- resumen / stats
def counts_summary() -> dict:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM garments) AS garments,
                (SELECT COUNT(*) FROM outfits) AS outfits,
                (SELECT COUNT(*) FROM outfits WHERE is_favorite = 1) AS favorites
            """
        ).fetchone()
        return dict(row)


def stats_color_counts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT color, COUNT(*) AS count
            FROM garments
            GROUP BY color
            ORDER BY count DESC, color
            """
        ).fetchall()
        return [dict(row) for row in rows]


def stats_outfit_color_counts() -> list[dict]:
    """Colores de las prendas que el usuario realmente usa en outfits."""
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT g.color, COUNT(*) AS count
            FROM outfit_items oi
            JOIN garments g ON g.id = oi.garment_id
            GROUP BY g.color
            ORDER BY count DESC, g.color
            """
        ).fetchall()
        return [dict(row) for row in rows]


def stats_category_counts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM garments
            GROUP BY category
            ORDER BY count DESC, category
            """
        ).fetchall()
        return [dict(row) for row in rows]


def stats_style_counts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT style, COUNT(*) AS count
            FROM garments
            GROUP BY style
            ORDER BY count DESC, style
            """
        ).fetchall()
        return [dict(row) for row in rows]


def stats_occasion_counts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT COALESCE(NULLIF(occasion, ''), 'Sin ocasión') AS occasion, COUNT(*) AS count
            FROM outfits
            GROUP BY occasion
            ORDER BY count DESC, occasion
            """
        ).fetchall()
        return [dict(row) for row in rows]


def stats_garment_usage() -> list[dict]:
    """Cada prenda con el número de outfits guardados en los que aparece."""
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT
                g.id, g.name, g.category, g.color, g.style, g.season,
                g.image_path, g.dominant_color,
                COUNT(oi.outfit_id) AS uses
            FROM garments g
            LEFT JOIN outfit_items oi ON oi.garment_id = g.id
            GROUP BY g.id
            ORDER BY uses DESC, g.name
            """
        ).fetchall()
        return [dict(row) for row in rows]
