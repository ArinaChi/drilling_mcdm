"""Сборка PDF «Содержание» с реальными номерами страниц.

Используется двухпроходный подход:
    1. Сначала собираются все остальные разделы и подсчитываются их страницы.
    2. Заранее (или предположительно) фиксируется длина самого TOC.
    3. Вычисляются стартовые страницы каждой секции в финальном PDF
       (с учётом размера TOC).
    4. Собирается TOC с фактическими номерами.
    5. После сборки финального PDF проверяется, что длина TOC совпадает
       с принятой; при необходимости делается ещё один проход.
"""
from __future__ import annotations
from pathlib import Path
from typing import Sequence
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Spacer, Paragraph, Table, TableStyle, KeepTogether,
)
from reportlab.lib import colors

from drilling_mcdm.report.pdf_kit import (
    styles, register_fonts, p_noindent, on_page, USABLE_W,
)


def _toc_row(title: str, page: int, indent: int = 0) -> Table:
    """Одна строка содержания: заголовок слева, страница справа,
    с точечной заливкой между ними."""
    S = styles()
    title_style = ParagraphStyle(
        "TocTitle", fontName="TNR", fontSize=12, leading=18,
        alignment=TA_LEFT, leftIndent=indent * 1.0 * cm,
    )
    title_style_bold = ParagraphStyle(
        "TocTitleBold", fontName="TNR-B", fontSize=12, leading=18,
        alignment=TA_LEFT, leftIndent=indent * 1.0 * cm,
    )
    page_style = ParagraphStyle(
        "TocPage", fontName="TNR", fontSize=12, leading=18,
        alignment=TA_RIGHT,
    )
    style = title_style_bold if indent == 0 else title_style
    left = Paragraph(title, style)
    right = Paragraph(str(page), page_style)

    t = Table([[left, right]],
              colWidths=[USABLE_W - 1.5 * cm, 1.5 * cm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("LINEBELOW", (0, 0), (-1, 0), 0.3, colors.lightgrey),
    ]))
    return t


def build(out_path: Path | str,
          entries: Sequence[tuple[str, int, int]]) -> Path:
    """Собрать содержание.

    entries — список кортежей (title, start_page, indent_level), где
    indent_level: 0 для разделов верхнего уровня (жирный шрифт),
                  1 — для подзаголовков.
    """
    register_fonts()
    S = styles()
    story = []
    story.append(Paragraph("ОГЛАВЛЕНИЕ", S["H1"]))
    story.append(Spacer(1, 4))

    for title, page, indent in entries:
        story.append(_toc_row(title, page, indent))

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=2.5 * cm, rightMargin=1.5 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="Оглавление",
        author="ВКР: многокритериальный выбор параметров бурения")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return Path(out_path)
