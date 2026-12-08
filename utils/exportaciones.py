"""Exportación de datos a CSV y reportes PDF con ReportLab."""

from __future__ import annotations

import csv
import io
from datetime import date
from xml.sax.saxutils import escape as xml_escape

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from utils import calculos, theme
from utils.constants import TRANSACTION_TYPES

DATE_TODAY = date.today().isoformat()


def _csv_bytes(headers: list[str], rows: list[list]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8-sig")


def transactions_csv(transactions: list[dict]) -> bytes:
    headers = [
        "Fecha",
        "Tipo",
        "Categoría",
        "Descripción",
        "Cuenta",
        "Método de pago",
        "Monto",
    ]
    rows = []
    for tx in transactions:
        if tx.get("type") == "transferencia":
            category = "Transferencia"
            account = f"{tx.get('account_name', '')} → {tx.get('transfer_account_name', '')}"
        else:
            category = tx.get("category_name") or ""
            account = tx.get("account_name") or ""
        rows.append(
            [
                tx.get("date", ""),
                TRANSACTION_TYPES.get(tx.get("type"), tx.get("type", "")),
                category,
                tx.get("description") or "",
                account,
                tx.get("payment_method") or "",
                f"{float(tx.get('amount') or 0):.2f}",
            ]
        )
    return _csv_bytes(headers, rows)


def budgets_csv(budgets: list[dict], month_text: str) -> bytes:
    headers = [
        "Mes",
        "Categoría",
        "Presupuesto",
        "Gastado",
        "Disponible",
        "% usado",
    ]
    rows = [
        [
            month_text,
            budget["name"],
            f"{budget['amount']:.2f}",
            f"{budget['spent']:.2f}",
            f"{budget['remaining']:.2f}",
            f"{budget['percent']:.1f}",
        ]
        for budget in budgets
    ]
    return _csv_bytes(headers, rows)


def goals_csv(goals: list[dict]) -> bytes:
    headers = [
        "Meta",
        "Objetivo",
        "Ahorrado",
        "Restante",
        "Progreso %",
        "Fecha límite",
        "Descripción",
    ]
    rows = []
    for goal in goals:
        fin = calculos.goal_financials(goal)
        rows.append(
            [
                goal.get("name", ""),
                f"{fin['target']:.2f}",
                f"{fin['saved']:.2f}",
                f"{fin['remaining']:.2f}",
                f"{fin['progress']:.1f}",
                goal.get("deadline") or "",
                goal.get("description") or "",
            ]
        )
    return _csv_bytes(headers, rows)


def debts_csv(debts: list[dict]) -> bytes:
    headers = [
        "Deuda",
        "Acreedor",
        "Cantidad inicial",
        "Saldo pendiente",
        "Pagado",
        "Tasa de interés %",
        "Pago mínimo",
        "Vencimiento",
    ]
    rows = [
        [
            debt.get("name", ""),
            debt.get("creditor", ""),
            f"{float(debt.get('initial_amount') or 0):.2f}",
            f"{float(debt.get('remaining_amount') or 0):.2f}",
            f"{float(debt.get('paid_amount') or 0):.2f}",
            f"{float(debt.get('interest_rate') or 0):.2f}",
            f"{float(debt.get('minimum_payment') or 0):.2f}",
            debt.get("due_date") or "",
        ]
        for debt in debts
    ]
    return _csv_bytes(headers, rows)


def monthly_summary_csv(monthly_rows: list[dict]) -> bytes:
    headers = ["Mes", "Ingresos", "Gastos", "Balance", "Tasa de ahorro %"]
    rows = []
    for row in monthly_rows:
        income = float(row.get("income") or 0)
        expenses = float(row.get("expenses") or 0)
        rows.append(
            [
                row.get("month", ""),
                f"{income:.2f}",
                f"{expenses:.2f}",
                f"{income - expenses:.2f}",
                f"{calculos.savings_rate(income, expenses):.1f}",
            ]
        )
    return _csv_bytes(headers, rows)


# ------------------------------------------------------------------- PDF
def _safe_color(value: str, fallback: str = "#0E9F6E") -> HexColor:
    return HexColor(theme.normalize_hex(value, fallback))


def _pdf_accent(prefs: dict) -> HexColor:
    d = theme.derive(prefs)
    primary = d["primary"]
    if theme.contrast_ratio(primary, "#FFFFFF") < 3.0:
        primary = theme.mix(primary, "#111827", 0.55)
    return _safe_color(primary)


def _category_chart(category_rows: list[dict], prefs: dict) -> Drawing:
    palette = theme.chart_colors(prefs)
    data = category_rows[:6]
    width, height = 480, 145
    drawing = Drawing(width, height)
    if not data:
        drawing.add(String(8, height / 2, "Sin gastos registrados en el mes.", fontSize=9))
        return drawing
    maximum = max(float(row.get("total") or 0) for row in data) or 1
    label_width = 105
    bar_width = 300
    for index, row in enumerate(data):
        y = height - 24 - index * 21
        name = str(row.get("name") or "")
        if len(name) > 20:
            name = name[:19] + "…"
        drawing.add(
            String(
                0,
                y + 2,
                name,
                fontName="Helvetica",
                fontSize=8,
                fillColor=colors.HexColor("#334155"),
            )
        )
        value = float(row.get("total") or 0)
        drawing.add(
            Rect(
                label_width,
                y,
                max(2, bar_width * value / maximum),
                12,
                fillColor=palette[index % len(palette)],
                strokeColor=None,
            )
        )
        drawing.add(
            String(
                label_width + bar_width + 8,
                y + 2,
                f"${value:,.0f}",
                fontName="Helvetica",
                fontSize=8,
                fillColor=colors.HexColor("#334155"),
            )
        )
    return drawing


def _pdf_text(value) -> str:
    return xml_escape(str(value or ""))


def monthly_pdf(
    month: str,
    totals: dict,
    category_rows: list[dict],
    transactions: list[dict],
    goals: list[dict],
    prefs: dict,
    user_name: str = "Mi espacio",
) -> bytes:
    """Genera un reporte mensual con resumen, gráfico de barras y tablas."""
    buffer = io.BytesIO()
    accent = _pdf_accent(prefs)
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"MyFinance · Reporte {month}",
        author="MyFinance",
    )
    styles = getSampleStyleSheet()
    brand_style = ParagraphStyle(
        "Brand",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=accent,
        spaceAfter=2,
    )
    title_style = ParagraphStyle(
        "TitleMF",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=colors.HexColor("#0F172A"),
        alignment=0,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "SubMF",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "HeadingMF",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyMF",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#334155"),
    )
    small_style = ParagraphStyle(
        "SmallMF",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#475569"),
    )

    month_text = calculos.month_label(month, capitalize=True)
    story = [
        Paragraph("MyFinance", brand_style),
        Paragraph(f"Reporte mensual · {month_text}", title_style),
        Paragraph(
            f"Preparado para {_pdf_text(user_name)} · Generado el {calculos.human_date(DATE_TODAY)}",
            subtitle_style,
        ),
    ]

    income = float(totals.get("income") or 0)
    expenses = float(totals.get("expenses") or 0)
    balance = income - expenses
    rate = calculos.savings_rate(income, expenses)
    summary_data = [
        [
            Paragraph("<b>Ingresos</b>", small_style),
            Paragraph("<b>Gastos</b>", small_style),
            Paragraph("<b>Balance</b>", small_style),
            Paragraph("<b>Tasa de ahorro</b>", small_style),
        ],
        [
            Paragraph(f"${income:,.2f}", body_style),
            Paragraph(f"${expenses:,.2f}", body_style),
            Paragraph(f"${balance:,.2f}", body_style),
            Paragraph(f"{rate:.1f}%", body_style),
        ],
    ]
    summary_table = Table(summary_data, colWidths=[42 * mm] * 4, rowHeights=[8 * mm, 11 * mm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TEXTCOLOR", (0, 0), (-1, 0), accent),
            ]
        )
    )
    story.append(summary_table)

    story.append(Paragraph("Gastos por categoría", heading_style))
    story.append(_category_chart(category_rows, prefs))
    story.append(Spacer(1, 6))

    if category_rows:
        total_expenses = sum(float(row.get("total") or 0) for row in category_rows) or 1
        category_data = [
            [
                Paragraph("<b>Categoría</b>", small_style),
                Paragraph("<b>Gastado</b>", small_style),
                Paragraph("<b>% del gasto</b>", small_style),
            ]
        ]
        for row in category_rows:
            category_data.append(
                [
                    Paragraph(_pdf_text(row.get("name")), small_style),
                    Paragraph(f"${float(row.get('total') or 0):,.2f}", small_style),
                    Paragraph(
                        f"{float(row.get('total') or 0) / total_expenses * 100:.1f}%",
                        small_style,
                    ),
                ]
            )
        category_table = Table(category_data, colWidths=[80 * mm, 45 * mm, 45 * mm])
        category_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(category_table)

    story.append(Paragraph("Movimientos del mes", heading_style))
    if transactions:
        tx_data = [
            [
                Paragraph("<b>Fecha</b>", small_style),
                Paragraph("<b>Tipo</b>", small_style),
                Paragraph("<b>Descripción</b>", small_style),
                Paragraph("<b>Categoría</b>", small_style),
                Paragraph("<b>Monto</b>", small_style),
            ]
        ]
        shown = transactions[:60]
        for tx in shown:
            tx_type = TRANSACTION_TYPES.get(tx.get("type"), "")
            description = tx.get("description") or tx.get("category_name") or "Movimiento"
            if tx.get("type") == "transferencia":
                description = f"{description} ({tx.get('account_name', '')} → {tx.get('transfer_account_name', '')})"
            tx_data.append(
                [
                    Paragraph(_pdf_text(tx.get("date", "")), small_style),
                    Paragraph(_pdf_text(tx_type), small_style),
                    Paragraph(_pdf_text(description)[:90], small_style),
                    Paragraph(_pdf_text(tx.get("category_name") or "—"), small_style),
                    Paragraph(f"${float(tx.get('amount') or 0):,.2f}", small_style),
                ]
            )
        tx_table = Table(
            tx_data,
            colWidths=[20 * mm, 22 * mm, 64 * mm, 34 * mm, 30 * mm],
            repeatRows=1,
        )
        tx_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(tx_table)
        if len(transactions) > len(shown):
            story.append(
                Paragraph(
                    f"Se muestran los primeros {len(shown)} movimientos de {len(transactions)}. "
                    "Descarga el CSV para ver el historial completo.",
                    small_style,
                )
            )
    else:
        story.append(Paragraph("No hay movimientos registrados en este mes.", body_style))

    if goals:
        story.append(Paragraph("Metas de ahorro", heading_style))
        goal_data = [
            [
                Paragraph("<b>Meta</b>", small_style),
                Paragraph("<b>Ahorrado</b>", small_style),
                Paragraph("<b>Objetivo</b>", small_style),
                Paragraph("<b>Progreso</b>", small_style),
            ]
        ]
        for goal in goals:
            fin = calculos.goal_financials(goal)
            goal_data.append(
                [
                    Paragraph(_pdf_text(goal.get("name")), small_style),
                    Paragraph(f"${fin['saved']:,.2f}", small_style),
                    Paragraph(f"${fin['target']:,.2f}", small_style),
                    Paragraph(f"{fin['progress']:.0f}%", small_style),
                ]
            )
        goal_table = Table(goal_data, colWidths=[70 * mm, 35 * mm, 35 * mm, 30 * mm])
        goal_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(goal_table)

    story.append(Spacer(1, 18))
    story.append(
        Paragraph(
            "Reporte generado automáticamente por MyFinance con base en los datos "
            "registrados por el usuario. Las cifras corresponden al periodo seleccionado.",
            small_style,
        )
    )

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#94A3B8"))
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(16 * mm, 9 * mm, "MyFinance · Tus finanzas, tus reglas")
        canvas.drawRightString(
            A4[0] - 16 * mm, 9 * mm, f"Página {doc.page}"
        )
        canvas.restoreState()

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
