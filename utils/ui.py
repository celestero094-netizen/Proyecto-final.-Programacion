"""Componentes visuales compartidos y tema dinámico de MyFinance."""

from __future__ import annotations

import html as _html
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

from utils import calculos, images, theme
from utils.constants import ACCOUNT_ICONS, EVENT_ICONS

BASE_DIR = Path(__file__).resolve().parent.parent
CSS_PATH = BASE_DIR / "assets" / "styles.css"
GENERATED_DIR = BASE_DIR / "assets" / "generated"


# ---------------------------------------------------------------- utilidades
def esc(value) -> str:
    return _html.escape(str(value or ""), quote=True)


def inject_styles(prefs: dict) -> None:
    try:
        css = CSS_PATH.read_text(encoding="utf-8")
    except OSError:
        css = ""
    st.markdown(
        f"<style>\n{theme.css_variables(prefs)}\n{css}\n</style>",
        unsafe_allow_html=True,
    )


def current_prefs() -> dict:
    prefs = st.session_state.get("mf_prefs")
    if not prefs:
        from database import database as db

        prefs = db.get_preferences()
        st.session_state["mf_prefs"] = prefs
    return theme.normalize_prefs(prefs)


def flash(kind: str, message: str) -> None:
    st.session_state["_mf_flash"] = (kind, message)


def show_flash() -> None:
    item = st.session_state.pop("_mf_flash", None)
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


def link(label: str, url: str, variant: str = "primary", icon: str = "") -> str:
    icon_html = f"<span>{esc(icon)}</span>" if icon else ""
    return (
        f'<a class="mf-btn mf-btn-{esc(variant)}" href="{esc(url)}" target="_self">'
        f"{icon_html}<span>{esc(label)}</span></a>"
    )


def page_header(title: str, subtitle: str = "", emoji: str = "") -> None:
    eyebrow = f"{emoji} MYFINANCE" if emoji else "MYFINANCE"
    st.html(
        '<div class="mf-page-head">'
        f'<div class="mf-eyebrow">{esc(eyebrow)}</div>'
        f"<h1>{esc(title)}</h1>"
        f"<p>{esc(subtitle)}</p>"
        "</div>"
    )


def section(title: str, subtitle: str = "") -> None:
    body = f"<h2>{esc(title)}</h2>"
    if subtitle:
        body += f"<p>{esc(subtitle)}</p>"
    st.html(f'<div class="mf-section">{body}</div>')


def hero(
    eyebrow: str,
    title: str,
    subtitle: str,
    ctas: list[tuple[str, str, str]] | None = None,
    art: str = "💸",
) -> None:
    actions = ""
    if ctas:
        actions = '<div class="mf-hero-actions">' + "".join(
            link(label, url, variant, icon) for label, url, variant, icon in ctas
        ) + "</div>"
    st.html(
        '<div class="mf-hero">'
        '<div class="mf-hero-glow"></div>'
        '<div class="mf-hero-copy">'
        f'<div class="mf-hero-eyebrow">{esc(eyebrow)}</div>'
        f"<h1>{esc(title)}</h1>"
        f"<p>{esc(subtitle)}</p>"
        f"{actions}"
        "</div>"
        f'<div class="mf-hero-art"><div class="mf-hero-coin">{esc(art)}</div></div>'
        "</div>"
    )


# --------------------------------------------------------------------- KPIs
def kpi_card(
    label: str,
    value: str,
    icon: str = "💸",
    sub: str = "",
    trend: dict | None = None,
    tone: str = "",
    accent: bool = False,
) -> str:
    trend_html = ""
    if trend:
        direction = "up" if trend.get("positive") else "down"
        trend_html = (
            f'<span class="mf-trend {direction}">{esc(trend.get("text", ""))}</span>'
        )
    tone_class = f" mf-kpi-{esc(tone)}" if tone else ""
    accent_class = " mf-kpi-accent" if accent else ""
    return (
        f'<div class="mf-kpi{tone_class}{accent_class}">'
        f'<div class="mf-kpi-top"><span class="mf-kpi-icon">{esc(icon)}</span>{trend_html}</div>'
        f'<div class="mf-kpi-label">{esc(label)}</div>'
        f'<div class="mf-kpi-value">{esc(value)}</div>'
        f'<div class="mf-kpi-sub">{esc(sub)}</div>'
        "</div>"
    )


def render_kpis(items: list[dict], columns: int | None = None) -> None:
    if not items:
        return
    count = columns or min(len(items), 5)
    cols = st.columns(min(count, len(items)), gap="medium")
    for index, item in enumerate(items):
        with cols[index % len(cols)]:
            st.html(kpi_card(**item))


# ---------------------------------------------------------------- estados
def empty_state(
    emoji: str,
    title: str,
    text: str,
    cta_label: str | None = None,
    cta_url: str | None = None,
    extra_html: str = "",
) -> None:
    cta = ""
    if cta_label and cta_url:
        cta = f'<div class="mf-empty-cta">{link(cta_label, cta_url, "primary")}</div>'
    st.html(
        '<div class="mf-empty">'
        f'<div class="mf-empty-emoji">{esc(emoji)}</div>'
        f"<h3>{esc(title)}</h3>"
        f"<p>{esc(text)}</p>"
        f"{extra_html}{cta}"
        "</div>"
    )


def chip(text: str, tone: str = "") -> str:
    return f'<span class="mf-chip {("mf-chip-" + tone) if tone else ""}">{esc(text)}</span>'


def progress_bar(percent: float, tone: str = "primary") -> str:
    width = calculos.clamp(percent, 0, 100)
    return (
        f'<div class="mf-progress"><span class="mf-progress-fill mf-tone-{esc(tone)}" '
        f'style="width:{width:.1f}%"></span></div>'
    )


def status_badge(text: str, tone: str) -> str:
    return f'<span class="mf-badge mf-badge-{esc(tone)}">{esc(text)}</span>'


def money_html(value: float, tone: str = "auto", sign: bool = False) -> str:
    value = float(value or 0)
    if tone == "auto":
        css = "mf-negative" if value < 0 else "mf-positive"
    else:
        css = f"mf-{tone}"
    prefix = "+" if sign and value > 0 else ""
    return f'<span class="{css}">{esc(prefix + calculos.format_money(value))}</span>'


# -------------------------------------------------------------- transacciones
def transaction_row(tx: dict) -> str:
    is_transfer = tx.get("type") == "transferencia"
    if is_transfer:
        icon = "🔁"
        title = tx.get("description") or "Transferencia entre cuentas"
        category = "Transferencia"
        amount_class = "mf-neutral"
        amount = calculos.format_money(tx.get("amount") or 0)
        account = f"{tx.get('account_name', '')} → {tx.get('transfer_account_name', '')}"
    else:
        icon = tx.get("category_icon") or ("💰" if tx.get("type") == "ingreso" else "💸")
        title = tx.get("description") or tx.get("category_name") or "Movimiento"
        category = tx.get("category_name") or "Sin categoría"
        is_income = tx.get("type") == "ingreso"
        amount_class = "mf-positive" if is_income else "mf-negative"
        sign = "+" if is_income else "−"
        amount = f"{sign}{calculos.format_money(tx.get('amount') or 0)}"
        account = tx.get("account_name") or ""
    color = tx.get("category_color") or "var(--mf-primary)"
    meta = " · ".join(
        part for part in [category, account, calculos.human_date(tx.get("date"), False)] if part
    )
    return (
        '<div class="mf-tx-row">'
        f'<div class="mf-tx-icon" style="background:{theme.rgba(color, 0.14)};color:{color};">{esc(icon)}</div>'
        '<div class="mf-tx-main">'
        f'<div class="mf-tx-title">{esc(title)}</div>'
        f'<div class="mf-tx-meta">{esc(meta)}</div>'
        "</div>"
        f'<div class="mf-tx-amount {amount_class}">{esc(amount)}</div>'
        "</div>"
    )


def render_transaction_list(transactions: list[dict], empty_text: str = "Sin movimientos todavía.") -> None:
    if not transactions:
        st.html(f'<div class="mf-mini-empty">{esc(empty_text)}</div>')
        return
    rows = "".join(transaction_row(tx) for tx in transactions)
    st.html(f'<div class="mf-tx-list">{rows}</div>')


# ------------------------------------------------------------------ tablas
def html_table(
    headers: list[str],
    rows: list[list[str]],
    align: list[str] | None = None,
    empty_text: str = "Sin registros.",
) -> str:
    """Construye una tabla HTML. Las celdas ya deben venir escapadas/formateadas."""
    align = align or ["left"] * len(headers)
    head = "".join(
        f'<th class="mf-align-{align[i] if i < len(align) else "left"}">{esc(header)}</th>'
        for i, header in enumerate(headers)
    )
    if rows:
        body = "".join(
            "<tr>"
            + "".join(
                f'<td class="mf-align-{align[i] if i < len(align) else "left"}">{cell}</td>'
                for i, cell in enumerate(row)
            )
            + "</tr>"
            for row in rows
        )
    else:
        body = (
            f'<tr><td colspan="{len(headers)}" class="mf-table-empty">{esc(empty_text)}</td></tr>'
        )
    return (
        '<div class="mf-table-wrap"><table class="mf-table">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody>"
        "</table></div>"
    )


def render_table(
    headers: list[str],
    rows: list[list[str]],
    align: list[str] | None = None,
    empty_text: str = "Sin registros.",
) -> None:
    st.html(html_table(headers, rows, align, empty_text))


# ------------------------------------------------------------------ tarjetas
def goal_card(goal: dict, prefs: dict | None = None) -> str:
    prefs = prefs or current_prefs()
    d = theme.derive(prefs)
    fin = calculos.goal_financials(goal)
    image_b64 = images.image_to_base64(goal.get("image_path") or "", (720, 440))
    if image_b64:
        cover = (
            f'<div class="mf-goal-cover"><img src="data:image/jpeg;base64,{image_b64}" '
            f'alt="{esc(goal.get("name"))}"></div>'
        )
    else:
        cover = (
            f'<div class="mf-goal-cover mf-goal-cover-fallback" '
            f'style="background:{d["gradient"]};"><span>🎯</span></div>'
        )
    if fin["achieved"]:
        badge = status_badge("Meta lograda", "success")
        req_text = "¡Lo lograste! 🎉"
    elif fin["overdue"]:
        badge = status_badge("Fecha vencida", "danger")
        req_text = f"Te faltan {calculos.format_money(fin['remaining'])} · actualiza la fecha"
    else:
        badge = status_badge(due_text(goal.get("deadline")), "info")
        parts = []
        if fin["weekly_required"] is not None:
            parts.append(f"{calculos.format_money(fin['weekly_required'])}/semana")
        if fin["monthly_required"] is not None:
            parts.append(f"{calculos.format_money(fin['monthly_required'])}/mes")
        req_text = "Ahorra " + " o ".join(parts) if parts else "Añade una fecha límite"
    description = (
        f'<div class="mf-goal-desc">{esc(goal.get("description"))}</div>'
        if goal.get("description")
        else ""
    )
    return (
        '<div class="mf-goal-card">'
        f"{cover}"
        '<div class="mf-goal-body">'
        '<div class="mf-goal-head">'
        f'<div><div class="mf-goal-title">{esc(goal.get("name"))}</div>{description}</div>'
        f"{badge}"
        "</div>"
        f"{progress_bar(fin['progress'], 'success' if fin['achieved'] else ('danger' if fin['overdue'] else 'primary'))}"
        '<div class="mf-goal-amounts">'
        f"<strong>{esc(calculos.format_money(fin['saved']))}</strong>"
        f"<span>de {esc(calculos.format_money(fin['target']))}</span>"
        f'<span class="mf-goal-percent">{fin["progress"]:.0f}%</span>'
        "</div>"
        '<div class="mf-goal-foot">'
        f'<span>📅 {esc(calculos.human_date(goal.get("deadline")))}</span>'
        f'<span class="mf-goal-req">{esc(req_text)}</span>'
        "</div>"
        "</div>"
        "</div>"
    )


def budget_card(budget: dict) -> str:
    percent = float(budget.get("percent") or 0)
    if percent >= 100:
        tone = "danger"
        status = f"Excedido por {calculos.format_money(abs(budget['remaining']))}"
    elif percent >= 80:
        tone = "warning"
        status = f"Quedan {calculos.format_money(budget['remaining'])}"
    else:
        tone = "primary"
        status = f"Quedan {calculos.format_money(budget['remaining'])}"
    return (
        '<div class="mf-budget-card">'
        '<div class="mf-budget-head">'
        f'<div class="mf-budget-icon" style="background:{theme.rgba(budget.get("color") or "#64748B", 0.14)};color:{budget.get("color") or "#64748B"};">{esc(budget.get("icon") or "📊")}</div>'
        '<div class="mf-budget-title-wrap">'
        f'<div class="mf-budget-title">{esc(budget.get("name"))}</div>'
        f'<div class="mf-budget-meta">{esc(status)}</div>'
        "</div>"
        f'<div class="mf-budget-pct mf-tone-text-{tone}">{percent:.0f}%</div>'
        "</div>"
        f"{progress_bar(percent, tone)}"
        '<div class="mf-budget-foot">'
        f"<span>{esc(calculos.format_money(budget.get('spent') or 0))} gastado</span>"
        f"<span>de {esc(calculos.format_money(budget.get('amount') or 0))}</span>"
        "</div>"
        "</div>"
    )


def debt_card(debt: dict) -> str:
    initial = float(debt.get("initial_amount") or 0)
    remaining = float(debt.get("remaining_amount") or 0)
    paid = max(0.0, initial - remaining)
    percent = calculos.percentage(paid, initial) if initial else 0
    days = calculos.days_until(debt.get("due_date"))
    if remaining <= 0:
        tone = "success"
        badge = status_badge("Pagada", "success")
    elif days is not None and days < 0:
        tone = "danger"
        badge = status_badge("Vencida", "danger")
    elif days is not None and days <= 7:
        tone = "warning"
        badge = status_badge(calculos.due_text(debt.get("due_date")), "warning")
    else:
        tone = "primary"
        badge = status_badge(calculos.due_text(debt.get("due_date")), "info")
    extras = []
    if float(debt.get("interest_rate") or 0) > 0:
        extras.append(f"Interés {debt['interest_rate']:.2f}%")
    if float(debt.get("minimum_payment") or 0) > 0:
        extras.append(f"Pago mínimo {calculos.format_money(debt['minimum_payment'])}")
    extras_text = " · ".join(extras) if extras else "Sin intereses registrados"
    return (
        '<div class="mf-debt-card">'
        '<div class="mf-debt-head">'
        f'<div class="mf-debt-icon">🧾</div>'
        '<div class="mf-debt-title-wrap">'
        f'<div class="mf-debt-title">{esc(debt.get("name"))}</div>'
        f'<div class="mf-debt-creditor">{esc(debt.get("creditor"))}</div>'
        "</div>"
        f"{badge}"
        "</div>"
        f"{progress_bar(percent, tone)}"
        '<div class="mf-debt-amounts">'
        f'<div><span>Pendiente</span><strong>{esc(calculos.format_money(remaining))}</strong></div>'
        f'<div><span>Pagado</span><strong>{esc(calculos.format_money(paid))}</strong></div>'
        f'<div><span>Total</span><strong>{esc(calculos.format_money(initial))}</strong></div>'
        "</div>"
        f'<div class="mf-debt-meta">{esc(extras_text)}</div>'
        "</div>"
    )


def account_card(account: dict) -> str:
    color = account.get("color") or "var(--mf-primary)"
    icon = ACCOUNT_ICONS.get(account.get("type"), "🏦")
    balance = float(account.get("balance") or 0)
    balance_class = "mf-negative" if balance < 0 else "mf-positive"
    return (
        '<div class="mf-account-card">'
        f'<div class="mf-account-accent" style="background:{theme.normalize_hex(color, "#0E9F6E")};"></div>'
        '<div class="mf-account-body">'
        f'<div class="mf-account-icon">{esc(icon)}</div>'
        f'<div class="mf-account-name">{esc(account.get("name"))}</div>'
        f'<div class="mf-account-type">{esc(account.get("type"))}</div>'
        f'<div class="mf-account-balance {balance_class}">{esc(calculos.format_money(balance))}</div>'
        f'<div class="mf-account-meta">{int(account.get("movement_count") or 0)} movimiento(s)</div>'
        "</div>"
        "</div>"
    )


def insight_card(insight: dict) -> str:
    amount_html = ""
    if insight.get("amount"):
        amount_html = (
            f'<div class="mf-insight-amount">Potencial: '
            f'{esc(calculos.format_money(insight["amount"]))} al mes</div>'
        )
    return (
        f'<div class="mf-insight mf-insight-{esc(insight.get("severity", "info"))}">'
        f'<div class="mf-insight-icon">{esc(insight.get("icon", "💡"))}</div>'
        '<div class="mf-insight-body">'
        f'<div class="mf-insight-title">{esc(insight.get("title"))}</div>'
        f'<div class="mf-insight-text">{esc(insight.get("message"))}</div>'
        f"{amount_html}"
        "</div>"
        "</div>"
    )


# ------------------------------------------------------------------ gráficas
def style_figure(
    fig: go.Figure,
    prefs: dict | None = None,
    height: int = 340,
    showlegend: bool = False,
) -> go.Figure:
    d = theme.derive(prefs or current_prefs())
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=d["text"], size=12),
        margin=dict(l=58, r=18, t=26, b=42),
        height=height,
        showlegend=showlegend,
        colorway=d["chart_colors"],
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            font=dict(color=d["muted"], size=11),
        ),
        hoverlabel=dict(
            bgcolor=d["card"],
            bordercolor=d["border"],
            font=dict(color=d["card_text"], family="Inter"),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=d["border"],
        tickfont=dict(color=d["muted"]),
        zeroline=False,
        title_font=dict(color=d["muted"]),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor=d["grid"],
        tickfont=dict(color=d["muted"]),
        zeroline=False,
        title_font=dict(color=d["muted"]),
        automargin=True,
    )
    return fig


def chart(
    fig: go.Figure,
    prefs: dict | None = None,
    height: int = 340,
    showlegend: bool = False,
) -> None:
    st.plotly_chart(
        style_figure(fig, prefs, height, showlegend),
        width="stretch",
        theme=None,
        config={"displayModeBar": False, "responsive": True},
    )


# ------------------------------------------------------------------ sidebar
def sidebar_logo(prefs: dict) -> str | None:
    try:
        d = theme.derive(prefs)
        GENERATED_DIR.mkdir(parents=True, exist_ok=True)
        filename = GENERATED_DIR / f"logo_{theme.signature(prefs)}.png"
        if filename.exists():
            return str(filename)
        width, height = 780, 190
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        mark = Image.new("RGBA", (116, 116), (0, 0, 0, 0))
        mark_draw = ImageDraw.Draw(mark)
        primary, secondary = d["primary"], d["secondary"]
        for x in range(116):
            color = theme.mix(primary, secondary, x / 115)
            mark_draw.line([(x, 0), (x, 116)], fill=color)
        mask = Image.new("L", (116, 116), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 115, 115), radius=32, fill=255)
        canvas.paste(mark, (10, 37), mask)
        bold = _load_font(62, bold=True)
        small = _load_font(26, bold=False)
        draw = ImageDraw.Draw(canvas)
        mark_text = "M"
        bbox = draw.textbbox((0, 0), mark_text, font=bold)
        draw.text(
            ((116 - (bbox[2] - bbox[0])) / 2 + 10, (116 - (bbox[3] - bbox[1])) / 2 + 28),
            mark_text,
            font=bold,
            fill=theme.best_text(theme.mix(primary, secondary, 0.5)),
        )
        draw.text((148, 32), "MyFinance", font=bold, fill=d["sidebar_text"])
        draw.text((150, 112), "Tus finanzas, tus reglas", font=small, fill=d["sidebar_muted"])
        canvas.save(filename, "PNG")
        return str(filename)
    except Exception:
        return None


def _load_font(size: int, bold: bool = True):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def sidebar_balance(balance: float, account_count: int) -> None:
    st.html(
        '<div class="mf-side-card">'
        '<div class="mf-side-label">Saldo total</div>'
        f'<div class="mf-side-value">{esc(calculos.format_money(balance))}</div>'
        f'<div class="mf-side-meta">{account_count} cuenta(s) conectada(s)</div>'
        '<a class="mf-side-link" href="/movimientos" target="_self">＋ Nuevo movimiento</a>'
        "</div>"
    )


# ------------------------------------------------------------------ preview
def theme_preview(prefs: dict) -> None:
    d = theme.derive(prefs)
    st.html(
        '<div class="mf-preview-window">'
        f'<div class="mf-preview-side" style="background:{d["sidebar"]};color:{d["sidebar_text"]};">'
        f'<div class="mf-preview-logo" style="color:{d["primary"]};">MyFinance</div>'
        f'<div class="mf-preview-nav active" style="background:{d["nav_active"]};color:{d["nav_active_text"]};">🏠 Dashboard</div>'
        f'<div class="mf-preview-nav" style="color:{d["sidebar_muted"]};">💸 Movimientos</div>'
        f'<div class="mf-preview-nav" style="color:{d["sidebar_muted"]};">🎯 Metas</div>'
        f'<div class="mf-preview-nav" style="color:{d["sidebar_muted"]};">📊 Estadísticas</div>'
        "</div>"
        f'<div class="mf-preview-body" style="background:{d["bg"]};color:{d["text"]};">'
        '<div class="mf-preview-top">'
        '<div>'
        f'<div class="mf-preview-title">Tu espacio financiero</div>'
        f'<div class="mf-preview-sub" style="color:{d["muted"]};">Así se verá MyFinance con tus colores.</div>'
        "</div>"
        f'<span class="mf-preview-pill" style="background:{d["primary_soft"]};color:{d["primary"]};">Vista previa</span>'
        "</div>"
        '<div class="mf-preview-kpis">'
        f'<div class="mf-preview-kpi" style="background:{d["card"]};border-color:{d["border"]};color:{d["card_text"]};">'
        f'<span style="color:{d["card_muted"]};">Saldo disponible</span>'
        f'<strong>{esc(calculos.format_money(0))}</strong>'
        f'<span class="mf-preview-delta" style="color:{d["success"]};">Tu punto de partida</span>'
        "</div>"
        f'<div class="mf-preview-kpi" style="background:{d["card"]};border-color:{d["border"]};color:{d["card_text"]};">'
        f'<span style="color:{d["card_muted"]};">Meta de ahorro</span>'
        '<div class="mf-preview-progress" style="background:'
        f'{d["secondary_soft"]};"><span style="width:68%;background:{d["gradient"]};"></span></div>'
        f'<span class="mf-preview-delta" style="color:{d["card_muted"]};">68% completado</span>'
        "</div>"
        "</div>"
        f'<div class="mf-preview-chart" style="background:{d["card"]};border-color:{d["border"]};">'
        '<div class="mf-preview-chart-head" style="color:'
        f'{d["card_muted"]};">Ingresos vs. gastos</div>'
        '<div class="mf-preview-bars">'
        f'<span style="height:38%;background:{d["primary"]};"></span>'
        f'<span style="height:62%;background:{d["secondary"]};"></span>'
        f'<span style="height:48%;background:{d["primary"]};"></span>'
        f'<span style="height:78%;background:{d["highlight"]};"></span>'
        f'<span style="height:56%;background:{d["primary"]};"></span>'
        f'<span style="height:88%;background:{d["secondary"]};"></span>'
        "</div>"
        f'<span class="mf-preview-btn" style="background:{d["button"]};color:{d["btn_text"]};">Registrar movimiento</span>'
        "</div>"
        "</div>"
        "</div>"
    )


def due_text(value) -> str:
    return calculos.due_text(value)


def event_icon(event_type: str) -> str:
    return EVENT_ICONS.get(event_type, "📌")
