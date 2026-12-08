"""Capa de datos de MyFinance sobre SQLite.

Contiene el esquema, la siembra de categorías y todas las operaciones CRUD
que usan los módulos. Los saldos nunca se almacenan "a mano": se calculan a
partir de los movimientos para mantener la información consistente.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

from utils.constants import (
    DEFAULT_USER_ID,
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
)
from utils.theme import DEFAULT_THEME, normalize_prefs

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "myfinance.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT 'Mi espacio',
    email TEXT UNIQUE,
    password_hash TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    initial_balance REAL NOT NULL DEFAULT 0,
    color TEXT NOT NULL DEFAULT '#0E9F6E',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('ingreso', 'gasto')),
    icon TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '#64748B',
    UNIQUE (name, type)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('ingreso', 'gasto', 'transferencia')),
    amount REAL NOT NULL CHECK (amount > 0),
    category_id INTEGER REFERENCES categories(id) ON DELETE RESTRICT,
    description TEXT NOT NULL DEFAULT '',
    date TEXT NOT NULL,
    payment_method TEXT NOT NULL DEFAULT 'Efectivo',
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    transfer_account_id INTEGER REFERENCES accounts(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    CHECK (
        (type = 'transferencia' AND transfer_account_id IS NOT NULL AND category_id IS NULL)
        OR
        (type IN ('ingreso', 'gasto') AND transfer_account_id IS NULL AND category_id IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    month TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (user_id, category_id, month)
);

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    target_amount REAL NOT NULL CHECK (target_amount > 0),
    saved_amount REAL NOT NULL DEFAULT 0 CHECK (saved_amount >= 0),
    deadline TEXT,
    image_path TEXT,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS goal_contributions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    amount REAL NOT NULL,
    date TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS debts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    creditor TEXT NOT NULL DEFAULT '',
    initial_amount REAL NOT NULL CHECK (initial_amount > 0),
    remaining_amount REAL NOT NULL CHECK (remaining_amount >= 0),
    interest_rate REAL NOT NULL DEFAULT 0,
    minimum_payment REAL NOT NULL DEFAULT 0,
    due_date TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS debt_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    debt_id INTEGER NOT NULL REFERENCES debts(id) ON DELETE CASCADE,
    amount REAL NOT NULL CHECK (amount > 0),
    date TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS financial_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    event_type TEXT NOT NULL,
    amount REAL NOT NULL DEFAULT 0,
    date TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS preferences (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    primary_color TEXT NOT NULL,
    secondary_color TEXT NOT NULL,
    background_color TEXT NOT NULL,
    card_color TEXT NOT NULL,
    button_color TEXT NOT NULL,
    highlight_color TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'claro',
    palette_name TEXT NOT NULL DEFAULT 'Verde financiero',
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_budgets_month ON budgets(month);
CREATE INDEX IF NOT EXISTS idx_events_date ON financial_events(date);
CREATE INDEX IF NOT EXISTS idx_debts_due ON debts(due_date);
"""


@contextmanager
def connect():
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


def _dict(row) -> dict | None:
    return dict(row) if row is not None else None


def _list(rows) -> list[dict]:
    return [dict(row) for row in rows]


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)",
            (DEFAULT_USER_ID, "Mi espacio"),
        )
        for name, icon, color in EXPENSE_CATEGORIES:
            conn.execute(
                "INSERT OR IGNORE INTO categories (name, type, icon, color) VALUES (?, 'gasto', ?, ?)",
                (name, icon, color),
            )
        for name, icon, color in INCOME_CATEGORIES:
            conn.execute(
                "INSERT OR IGNORE INTO categories (name, type, icon, color) VALUES (?, 'ingreso', ?, ?)",
                (name, icon, color),
            )
        conn.execute(
            """
            INSERT OR IGNORE INTO preferences
                (user_id, primary_color, secondary_color, background_color,
                 card_color, button_color, highlight_color, mode, palette_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEFAULT_USER_ID,
                DEFAULT_THEME["primary_color"],
                DEFAULT_THEME["secondary_color"],
                DEFAULT_THEME["background_color"],
                DEFAULT_THEME["card_color"],
                DEFAULT_THEME["button_color"],
                DEFAULT_THEME["highlight_color"],
                DEFAULT_THEME["mode"],
                DEFAULT_THEME["palette_name"],
            ),
        )


# ----------------------------------------------------------------- usuarios
def get_user() -> dict:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (DEFAULT_USER_ID,)
        ).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users (id, name) VALUES (?, 'Mi espacio')",
                (DEFAULT_USER_ID,),
            )
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (DEFAULT_USER_ID,)
            ).fetchone()
        return dict(row)


def update_user_name(name: str) -> None:
    name = name.strip() or "Mi espacio"
    with connect() as conn:
        conn.execute(
            "UPDATE users SET name = ? WHERE id = ?", (name, DEFAULT_USER_ID)
        )


# ------------------------------------------------------------------ cuentas
def _account_select() -> str:
    return """
        SELECT a.*,
            ROUND(
                a.initial_balance
                + COALESCE((SELECT SUM(t.amount) FROM transactions t
                            WHERE t.account_id = a.id AND t.type = 'ingreso'), 0)
                - COALESCE((SELECT SUM(t.amount) FROM transactions t
                            WHERE t.account_id = a.id AND t.type = 'gasto'), 0)
                + COALESCE((SELECT SUM(t.amount) FROM transactions t
                            WHERE t.transfer_account_id = a.id AND t.type = 'transferencia'), 0)
                - COALESCE((SELECT SUM(t.amount) FROM transactions t
                            WHERE t.account_id = a.id AND t.type = 'transferencia'), 0),
                2
            ) AS balance,
            (SELECT COUNT(*) FROM transactions t
             WHERE t.account_id = a.id OR t.transfer_account_id = a.id) AS movement_count
        FROM accounts a
        WHERE a.user_id = ?
    """


def list_accounts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            _account_select() + " ORDER BY a.created_at ASC, a.id ASC",
            (DEFAULT_USER_ID,),
        ).fetchall()
        return _list(rows)


def get_account(account_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM accounts WHERE id = ? AND user_id = ?",
            (account_id, DEFAULT_USER_ID),
        ).fetchone()
        return _dict(row)


def add_account(
    name: str, account_type: str, initial_balance: float = 0.0, color: str = "#0E9F6E"
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO accounts (user_id, name, type, initial_balance, color)
            VALUES (?, ?, ?, ?, ?)
            """,
            (DEFAULT_USER_ID, name.strip(), account_type, initial_balance, color),
        )
        return int(cur.lastrowid)


def update_account(
    account_id: int, name: str, account_type: str, initial_balance: float, color: str
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE accounts
            SET name = ?, type = ?, initial_balance = ?, color = ?
            WHERE id = ? AND user_id = ?
            """,
            (name.strip(), account_type, initial_balance, color, account_id, DEFAULT_USER_ID),
        )


def delete_account(account_id: int) -> tuple[bool, str]:
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE account_id = ? OR transfer_account_id = ?",
            (account_id, account_id),
        ).fetchone()
        if row and int(row[0]) > 0:
            return (
                False,
                "Esta cuenta tiene movimientos asociados. Elimina o mueve esos movimientos primero.",
            )
        conn.execute(
            "DELETE FROM accounts WHERE id = ? AND user_id = ?",
            (account_id, DEFAULT_USER_ID),
        )
        return True, "Cuenta eliminada."


def total_balance() -> float:
    return round(sum(account["balance"] for account in list_accounts()), 2)


def total_initial_balance() -> float:
    with connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(initial_balance), 0) FROM accounts WHERE user_id = ?",
            (DEFAULT_USER_ID,),
        ).fetchone()
        return float(row[0] or 0)


# --------------------------------------------------------------- categorías
def list_categories(tx_type: str | None = None) -> list[dict]:
    query = "SELECT * FROM categories"
    params: list = []
    if tx_type:
        query += " WHERE type = ?"
        params.append(tx_type)
    query += " ORDER BY type DESC, name ASC"
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return _list(rows)


def get_category(category_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        return _dict(row)


def category_map() -> dict[int, dict]:
    return {category["id"]: category for category in list_categories()}


# ------------------------------------------------------------- movimientos
def _transaction_select() -> str:
    return """
        SELECT t.*,
            c.name AS category_name,
            c.icon AS category_icon,
            c.color AS category_color,
            a.name AS account_name,
            ta.name AS transfer_account_name
        FROM transactions t
        LEFT JOIN categories c ON c.id = t.category_id
        JOIN accounts a ON a.id = t.account_id
        LEFT JOIN accounts ta ON ta.id = t.transfer_account_id
        WHERE t.user_id = ?
    """


def add_transaction(
    tx_type: str,
    amount: float,
    category_id: int | None,
    description: str,
    tx_date: str,
    payment_method: str,
    account_id: int,
    transfer_account_id: int | None = None,
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO transactions
                (user_id, type, amount, category_id, description, date,
                 payment_method, account_id, transfer_account_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEFAULT_USER_ID,
                tx_type,
                round(amount, 2),
                category_id,
                description.strip(),
                tx_date,
                payment_method,
                account_id,
                transfer_account_id,
            ),
        )
        return int(cur.lastrowid)


def update_transaction(
    transaction_id: int,
    tx_type: str,
    amount: float,
    category_id: int | None,
    description: str,
    tx_date: str,
    payment_method: str,
    account_id: int,
    transfer_account_id: int | None = None,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE transactions SET
                type = ?, amount = ?, category_id = ?, description = ?, date = ?,
                payment_method = ?, account_id = ?, transfer_account_id = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                tx_type,
                round(amount, 2),
                category_id,
                description.strip(),
                tx_date,
                payment_method,
                account_id,
                transfer_account_id,
                transaction_id,
                DEFAULT_USER_ID,
            ),
        )


def delete_transaction(transaction_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "DELETE FROM transactions WHERE id = ? AND user_id = ?",
            (transaction_id, DEFAULT_USER_ID),
        )


def get_transaction(transaction_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            _transaction_select() + " AND t.id = ?",
            (DEFAULT_USER_ID, transaction_id),
        ).fetchone()
        return _dict(row)


def list_transactions(
    start: str | None = None,
    end: str | None = None,
    type_filter: list[str] | None = None,
    category_ids: list[int] | None = None,
    account_id: int | None = None,
    search: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    query = _transaction_select()
    params: list = [DEFAULT_USER_ID]
    if start:
        query += " AND t.date >= ?"
        params.append(start)
    if end:
        query += " AND t.date <= ?"
        params.append(end)
    if type_filter:
        placeholders = ",".join("?" for _ in type_filter)
        query += f" AND t.type IN ({placeholders})"
        params.extend(type_filter)
    if category_ids:
        placeholders = ",".join("?" for _ in category_ids)
        query += f" AND t.category_id IN ({placeholders})"
        params.extend(category_ids)
    if account_id:
        query += " AND (t.account_id = ? OR t.transfer_account_id = ?)"
        params.extend([account_id, account_id])
    if search:
        needle = f"%{search.strip().lower()}%"
        query += " AND (LOWER(t.description) LIKE ? OR LOWER(COALESCE(c.name, '')) LIKE ?)"
        params.extend([needle, needle])
    query += " ORDER BY t.date DESC, t.id DESC"
    if limit:
        query += " LIMIT ?"
        params.append(limit)
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return _list(rows)


def count_transactions() -> int:
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE user_id = ?", (DEFAULT_USER_ID,)
        ).fetchone()
        return int(row[0])


def totals(start: str | None = None, end: str | None = None) -> dict:
    query = """
        SELECT
            COALESCE(SUM(CASE WHEN type = 'ingreso' THEN amount ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE WHEN type = 'gasto' THEN amount ELSE 0 END), 0) AS expenses
        FROM transactions
        WHERE user_id = ? AND type IN ('ingreso', 'gasto')
    """
    params: list = [DEFAULT_USER_ID]
    if start:
        query += " AND date >= ?"
        params.append(start)
    if end:
        query += " AND date <= ?"
        params.append(end)
    with connect() as conn:
        row = conn.execute(query, params).fetchone()
        income = round(float(row["income"] or 0), 2)
        expenses = round(float(row["expenses"] or 0), 2)
        return {
            "income": income,
            "expenses": expenses,
            "balance": round(income - expenses, 2),
        }


def expense_by_category(start: str, end: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.name, c.icon, c.color,
                   ROUND(SUM(t.amount), 2) AS total,
                   COUNT(*) AS count
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE t.user_id = ? AND t.type = 'gasto' AND t.date BETWEEN ? AND ?
            GROUP BY c.id
            ORDER BY total DESC, c.name
            """,
            (DEFAULT_USER_ID, start, end),
        ).fetchall()
        return _list(rows)


def income_by_category(start: str, end: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.name, c.icon, c.color,
                   ROUND(SUM(t.amount), 2) AS total,
                   COUNT(*) AS count
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE t.user_id = ? AND t.type = 'ingreso' AND t.date BETWEEN ? AND ?
            GROUP BY c.id
            ORDER BY total DESC, c.name
            """,
            (DEFAULT_USER_ID, start, end),
        ).fetchall()
        return _list(rows)


def monthly_totals(start: str | None = None, end: str | None = None) -> list[dict]:
    query = """
        SELECT substr(date, 1, 7) AS month,
               ROUND(SUM(CASE WHEN type = 'ingreso' THEN amount ELSE 0 END), 2) AS income,
               ROUND(SUM(CASE WHEN type = 'gasto' THEN amount ELSE 0 END), 2) AS expenses
        FROM transactions
        WHERE user_id = ? AND type IN ('ingreso', 'gasto')
    """
    params: list = [DEFAULT_USER_ID]
    if start:
        query += " AND date >= ?"
        params.append(start)
    if end:
        query += " AND date <= ?"
        params.append(end)
    query += " GROUP BY substr(date, 1, 7) ORDER BY month"
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return _list(rows)


def balance_series(start: str, end: str) -> list[dict]:
    """Saldo total al final de cada día del rango indicado."""
    start_date = date.fromisoformat(start)
    end_date = date.fromisoformat(end)
    if end_date < start_date:
        return []
    with connect() as conn:
        initial = float(
            conn.execute(
                "SELECT COALESCE(SUM(initial_balance), 0) FROM accounts WHERE user_id = ?",
                (DEFAULT_USER_ID,),
            ).fetchone()[0]
            or 0
        )
        prior = conn.execute(
            """
            SELECT COALESCE(SUM(CASE WHEN type = 'ingreso' THEN amount ELSE -amount END), 0)
            FROM transactions
            WHERE user_id = ? AND type IN ('ingreso', 'gasto') AND date < ?
            """,
            (DEFAULT_USER_ID, start),
        ).fetchone()[0]
        daily_rows = conn.execute(
            """
            SELECT date,
                   SUM(CASE WHEN type = 'ingreso' THEN amount ELSE -amount END) AS net
            FROM transactions
            WHERE user_id = ? AND type IN ('ingreso', 'gasto')
              AND date BETWEEN ? AND ?
            GROUP BY date
            ORDER BY date
            """,
            (DEFAULT_USER_ID, start, end),
        ).fetchall()
    daily = {row["date"]: float(row["net"] or 0) for row in daily_rows}
    balance = initial + float(prior or 0)
    series: list[dict] = []
    current = start_date
    while current <= end_date:
        balance += daily.get(current.isoformat(), 0.0)
        series.append({"date": current.isoformat(), "balance": round(balance, 2)})
        current += timedelta(days=1)
    return series


# ---------------------------------------------------------------- presupuestos
def upsert_budget(category_id: int, month: str, amount: float) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO budgets (user_id, category_id, month, amount)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (user_id, category_id, month)
            DO UPDATE SET amount = excluded.amount
            """,
            (DEFAULT_USER_ID, category_id, month, round(amount, 2)),
        )


def list_budgets(month: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT b.id, b.month, b.amount, b.category_id,
                   c.name, c.icon, c.color,
                   COALESCE((
                       SELECT SUM(t.amount)
                       FROM transactions t
                       WHERE t.user_id = b.user_id
                         AND t.type = 'gasto'
                         AND t.category_id = b.category_id
                         AND substr(t.date, 1, 7) = b.month
                   ), 0) AS spent
            FROM budgets b
            JOIN categories c ON c.id = b.category_id
            WHERE b.user_id = ? AND b.month = ?
            ORDER BY c.name
            """,
            (DEFAULT_USER_ID, month),
        ).fetchall()
        result = _list(rows)
        for item in result:
            item["spent"] = round(float(item["spent"]), 2)
            item["amount"] = round(float(item["amount"]), 2)
            item["remaining"] = round(item["amount"] - item["spent"], 2)
            item["percent"] = (
                round(item["spent"] / item["amount"] * 100, 1) if item["amount"] > 0 else 0.0
            )
        return result


def get_budget(category_id: int, month: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM budgets WHERE user_id = ? AND category_id = ? AND month = ?",
            (DEFAULT_USER_ID, category_id, month),
        ).fetchone()
        return _dict(row)


def delete_budget(budget_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "DELETE FROM budgets WHERE id = ? AND user_id = ?",
            (budget_id, DEFAULT_USER_ID),
        )


# -------------------------------------------------------------------- metas
def list_goals() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM goals WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (DEFAULT_USER_ID,),
        ).fetchall()
        return _list(rows)


def get_goal(goal_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM goals WHERE id = ? AND user_id = ?",
            (goal_id, DEFAULT_USER_ID),
        ).fetchone()
        return _dict(row)


def add_goal(
    name: str,
    target_amount: float,
    deadline: str | None,
    description: str = "",
    image_path: str | None = None,
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO goals (user_id, name, target_amount, saved_amount, deadline, description, image_path)
            VALUES (?, ?, ?, 0, ?, ?, ?)
            """,
            (
                DEFAULT_USER_ID,
                name.strip(),
                round(target_amount, 2),
                deadline,
                description.strip(),
                image_path,
            ),
        )
        return int(cur.lastrowid)


def update_goal(
    goal_id: int,
    name: str,
    target_amount: float,
    deadline: str | None,
    description: str,
    image_path: str | None,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE goals
            SET name = ?, target_amount = ?, deadline = ?, description = ?, image_path = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                name.strip(),
                round(target_amount, 2),
                deadline,
                description.strip(),
                image_path,
                goal_id,
                DEFAULT_USER_ID,
            ),
        )


def delete_goal(goal_id: int) -> str | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT image_path FROM goals WHERE id = ? AND user_id = ?",
            (goal_id, DEFAULT_USER_ID),
        ).fetchone()
        conn.execute(
            "DELETE FROM goals WHERE id = ? AND user_id = ?",
            (goal_id, DEFAULT_USER_ID),
        )
        return row["image_path"] if row else None


def add_goal_money(
    goal_id: int, amount: float, note: str = "", contribution_date: str | None = None
) -> float:
    """Aporta (positivo) o retira (negativo) dinero de una meta."""
    if amount == 0:
        raise ValueError("La cantidad no puede ser cero.")
    goal = get_goal(goal_id)
    if goal is None:
        raise ValueError("La meta no existe.")
    new_saved = round(float(goal["saved_amount"]) + amount, 2)
    if new_saved < 0:
        raise ValueError("No puedes retirar más de lo que tienes ahorrado en esta meta.")
    with connect() as conn:
        conn.execute(
            "UPDATE goals SET saved_amount = ? WHERE id = ? AND user_id = ?",
            (new_saved, goal_id, DEFAULT_USER_ID),
        )
        conn.execute(
            """
            INSERT INTO goal_contributions (goal_id, amount, date, note)
            VALUES (?, ?, ?, ?)
            """,
            (
                goal_id,
                round(amount, 2),
                contribution_date or date.today().isoformat(),
                note.strip(),
            ),
        )
    return new_saved


def list_goal_contributions(goal_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM goal_contributions
            WHERE goal_id = ?
            ORDER BY date DESC, id DESC
            """,
            (goal_id,),
        ).fetchall()
        return _list(rows)


# ------------------------------------------------------------------- deudas
def list_debts() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT d.*,
                   ROUND(d.initial_amount - d.remaining_amount, 2) AS paid_amount,
                   (SELECT COUNT(*) FROM debt_payments p WHERE p.debt_id = d.id) AS payment_count
            FROM debts d
            WHERE d.user_id = ?
            ORDER BY (d.due_date IS NULL), d.due_date ASC, d.id DESC
            """,
            (DEFAULT_USER_ID,),
        ).fetchall()
        return _list(rows)


def get_debt(debt_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM debts WHERE id = ? AND user_id = ?",
            (debt_id, DEFAULT_USER_ID),
        ).fetchone()
        return _dict(row)


def add_debt(
    name: str,
    creditor: str,
    initial_amount: float,
    interest_rate: float,
    minimum_payment: float,
    due_date: str | None,
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO debts
                (user_id, name, creditor, initial_amount, remaining_amount,
                 interest_rate, minimum_payment, due_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEFAULT_USER_ID,
                name.strip(),
                creditor.strip(),
                round(initial_amount, 2),
                round(initial_amount, 2),
                round(interest_rate, 2),
                round(minimum_payment, 2),
                due_date,
            ),
        )
        return int(cur.lastrowid)


def update_debt(
    debt_id: int,
    name: str,
    creditor: str,
    interest_rate: float,
    minimum_payment: float,
    due_date: str | None,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE debts
            SET name = ?, creditor = ?, interest_rate = ?, minimum_payment = ?, due_date = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                name.strip(),
                creditor.strip(),
                round(interest_rate, 2),
                round(minimum_payment, 2),
                due_date,
                debt_id,
                DEFAULT_USER_ID,
            ),
        )


def delete_debt(debt_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "DELETE FROM debts WHERE id = ? AND user_id = ?",
            (debt_id, DEFAULT_USER_ID),
        )


def add_debt_payment(
    debt_id: int, amount: float, payment_date: str, note: str = ""
) -> float:
    debt = get_debt(debt_id)
    if debt is None:
        raise ValueError("La deuda no existe.")
    amount = round(float(amount), 2)
    if amount <= 0:
        raise ValueError("El abono debe ser mayor que cero.")
    if amount > round(float(debt["remaining_amount"]), 2) + 0.005:
        raise ValueError("El abono no puede ser mayor que el saldo pendiente.")
    new_remaining = round(max(0.0, float(debt["remaining_amount"]) - amount), 2)
    with connect() as conn:
        conn.execute(
            "UPDATE debts SET remaining_amount = ? WHERE id = ? AND user_id = ?",
            (new_remaining, debt_id, DEFAULT_USER_ID),
        )
        conn.execute(
            """
            INSERT INTO debt_payments (debt_id, amount, date, note)
            VALUES (?, ?, ?, ?)
            """,
            (debt_id, amount, payment_date, note.strip()),
        )
    return new_remaining


def list_debt_payments(debt_id: int) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM debt_payments
            WHERE debt_id = ?
            ORDER BY date DESC, id DESC
            """,
            (debt_id,),
        ).fetchall()
        return _list(rows)


def total_debt() -> float:
    with connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(remaining_amount), 0) FROM debts WHERE user_id = ?",
            (DEFAULT_USER_ID,),
        ).fetchone()
        return round(float(row[0] or 0), 2)


# ------------------------------------------------------------ eventos / agenda
def list_events(
    month: str | None = None,
    start: str | None = None,
    end: str | None = None,
) -> list[dict]:
    query = "SELECT * FROM financial_events WHERE user_id = ?"
    params: list = [DEFAULT_USER_ID]
    if month:
        query += " AND substr(date, 1, 7) = ?"
        params.append(month)
    if start:
        query += " AND date >= ?"
        params.append(start)
    if end:
        query += " AND date <= ?"
        params.append(end)
    query += " ORDER BY date ASC, id ASC"
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return _list(rows)


def add_event(
    title: str, event_type: str, amount: float, event_date: str, notes: str = ""
) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO financial_events (user_id, title, event_type, amount, date, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                DEFAULT_USER_ID,
                title.strip(),
                event_type,
                round(amount, 2),
                event_date,
                notes.strip(),
            ),
        )
        return int(cur.lastrowid)


def update_event(
    event_id: int,
    title: str,
    event_type: str,
    amount: float,
    event_date: str,
    notes: str = "",
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE financial_events
            SET title = ?, event_type = ?, amount = ?, date = ?, notes = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                title.strip(),
                event_type,
                round(amount, 2),
                event_date,
                notes.strip(),
                event_id,
                DEFAULT_USER_ID,
            ),
        )


def delete_event(event_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "DELETE FROM financial_events WHERE id = ? AND user_id = ?",
            (event_id, DEFAULT_USER_ID),
        )


def upcoming_events(days: int = 45) -> list[dict]:
    today = date.today()
    end = today + timedelta(days=days)
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM financial_events
            WHERE user_id = ? AND date >= ? AND date <= ?
            ORDER BY date ASC
            """,
            (DEFAULT_USER_ID, today.isoformat(), end.isoformat()),
        ).fetchall()
        return _list(rows)


# -------------------------------------------------------------- preferencias
def get_preferences() -> dict:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM preferences WHERE user_id = ?", (DEFAULT_USER_ID,)
        ).fetchone()
        if row is None:
            init_db()
            row = conn.execute(
                "SELECT * FROM preferences WHERE user_id = ?", (DEFAULT_USER_ID,)
            ).fetchone()
        data = dict(row) if row else dict(DEFAULT_THEME)
    data.pop("user_id", None)
    data.pop("updated_at", None)
    return normalize_prefs(data)


def save_preferences(prefs: dict) -> None:
    prefs = normalize_prefs(prefs)
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO preferences
                (user_id, primary_color, secondary_color, background_color,
                 card_color, button_color, highlight_color, mode, palette_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (user_id) DO UPDATE SET
                primary_color = excluded.primary_color,
                secondary_color = excluded.secondary_color,
                background_color = excluded.background_color,
                card_color = excluded.card_color,
                button_color = excluded.button_color,
                highlight_color = excluded.highlight_color,
                mode = excluded.mode,
                palette_name = excluded.palette_name,
                updated_at = datetime('now', 'localtime')
            """,
            (
                DEFAULT_USER_ID,
                prefs["primary_color"],
                prefs["secondary_color"],
                prefs["background_color"],
                prefs["card_color"],
                prefs["button_color"],
                prefs["highlight_color"],
                prefs["mode"],
                prefs["palette_name"],
            ),
        )
