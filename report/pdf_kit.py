"""Переиспользуемая инфраструктура для сборки PDF разделов диссертации.

Стили и хелперы заимствованы из существующего `_build_pdf.py` (экономический
раздел уже использует ту же кодовую базу). Использовать так:

    from drilling_mcdm.report.pdf_kit import (
        H1, H2, H3, Body, FormulaP, EqNum, TabCap, FigCap,
        TabCell, TabCellC, TabHead, RefBody,
        register_fonts, formula, make_table, on_page, USABLE_W,
    )

`register_fonts()` нужно вызвать один раз до первого использования стилей.
"""
from __future__ import annotations
import os
from pathlib import Path
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import Paragraph, Table, TableStyle, KeepTogether
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily


WINDOWS_FONTS_DIR = r"C:\Windows\Fonts"
USABLE_W = 21 * cm - 2.5 * cm - 1.5 * cm   # ширина текста на A4 при полях 2.5/1.5


# --- Шрифты ---------------------------------------------------------------
_FONTS_REGISTERED = False


def register_fonts(fonts_dir: str = WINDOWS_FONTS_DIR) -> None:
    """Зарегистрировать Times New Roman (regular/bold/italic/bold-italic).
    Идемпотентно — повторные вызовы безопасны."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    pdfmetrics.registerFont(TTFont("TNR",    os.path.join(fonts_dir, "times.ttf")))
    pdfmetrics.registerFont(TTFont("TNR-B",  os.path.join(fonts_dir, "timesbd.ttf")))
    pdfmetrics.registerFont(TTFont("TNR-I",  os.path.join(fonts_dir, "timesi.ttf")))
    pdfmetrics.registerFont(TTFont("TNR-BI", os.path.join(fonts_dir, "timesbi.ttf")))
    registerFontFamily("TNR", normal="TNR", bold="TNR-B",
                       italic="TNR-I", boldItalic="TNR-BI")
    # Courier New с поддержкой кириллицы — для листингов кода
    pdfmetrics.registerFont(TTFont("CourierNew",   os.path.join(fonts_dir, "cour.ttf")))
    pdfmetrics.registerFont(TTFont("CourierNew-B", os.path.join(fonts_dir, "courbd.ttf")))
    registerFontFamily("CourierNew", normal="CourierNew", bold="CourierNew-B")
    _FONTS_REGISTERED = True


# --- Стили (создаются после регистрации шрифтов) ---------------------------
def _build_styles():
    """Создать стили после регистрации шрифтов. Вынесено в функцию,
    чтобы импорт модуля не падал, если TNR ещё не зарегистрирован."""
    return {
        "H1": ParagraphStyle("H1", fontName="TNR-B", fontSize=14, leading=18,
                             alignment=TA_LEFT, spaceBefore=12, spaceAfter=10),
        "H2": ParagraphStyle("H2", fontName="TNR-B", fontSize=13, leading=16,
                             alignment=TA_LEFT, spaceBefore=14, spaceAfter=8),
        "H3": ParagraphStyle("H3", fontName="TNR-B", fontSize=12, leading=15,
                             alignment=TA_LEFT, spaceBefore=10, spaceAfter=6),
        "Body": ParagraphStyle("Body", fontName="TNR", fontSize=14, leading=21,
                               alignment=TA_JUSTIFY, firstLineIndent=1.25 * cm,
                               spaceAfter=4),
        "NoIndent": ParagraphStyle("NoIndent", fontName="TNR", fontSize=14,
                                   leading=21, alignment=TA_JUSTIFY, spaceAfter=4),
        "FormulaP": ParagraphStyle("FormulaP", fontName="TNR", fontSize=14,
                                   leading=22, alignment=TA_CENTER,
                                   spaceBefore=4, spaceAfter=4),
        "EqNum": ParagraphStyle("EqNum", fontName="TNR", fontSize=14,
                                leading=22, alignment=TA_RIGHT),
        "TabCap": ParagraphStyle("TabCap", fontName="TNR", fontSize=14,
                                 leading=18, alignment=TA_LEFT,
                                 spaceBefore=8, spaceAfter=4),
        "FigCap": ParagraphStyle("FigCap", fontName="TNR", fontSize=14,
                                 leading=18, alignment=TA_CENTER,
                                 spaceBefore=4, spaceAfter=8),
        "TabCell": ParagraphStyle("TabCell", fontName="TNR", fontSize=10,
                                  leading=13, alignment=TA_LEFT),
        "TabCellC": ParagraphStyle("TabCellC", fontName="TNR", fontSize=10,
                                   leading=13, alignment=TA_CENTER),
        "TabHead": ParagraphStyle("TabHead", fontName="TNR-B", fontSize=10,
                                  leading=13, alignment=TA_CENTER),
        "RefBody": ParagraphStyle("RefBody", fontName="TNR", fontSize=12,
                                  leading=16, alignment=TA_JUSTIFY,
                                  leftIndent=0.7 * cm, firstLineIndent=-0.7 * cm,
                                  spaceAfter=2),
    }


_STYLES = None


def styles() -> dict[str, ParagraphStyle]:
    """Получить словарь стилей (ленивая инициализация)."""
    global _STYLES
    if _STYLES is None:
        register_fonts()
        _STYLES = _build_styles()
    return _STYLES


# --- Хелперы для контента --------------------------------------------------
def formula(expr_html: str, number: str):
    """Формула с номером справа (двухколоночная таблица)."""
    S = styles()
    left = Paragraph(expr_html, S["FormulaP"])
    right = Paragraph(f"({number})", S["EqNum"])
    t = Table([[left, right]], colWidths=[USABLE_W - 2.5 * cm, 2.5 * cm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return KeepTogether([t])


def make_table(caption: str, header: list[str], rows: list[list[str]],
               col_widths=None, cell_style=None, head_style=None):
    """Таблица с подписью сверху, серой шапкой и сеткой."""
    S = styles()
    cs = cell_style or S["TabCell"]
    hs = head_style or S["TabHead"]
    out = []
    if caption:
        out.append(Paragraph(caption, S["TabCap"]))
    data = [[Paragraph(c, hs) for c in header]]
    for r in rows:
        data.append([Paragraph(c, cs) for c in r])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    out.append(t)
    return KeepTogether(out)


def p(text: str):
    """Параграф основного стиля (отступ первой строки)."""
    return Paragraph(text, styles()["Body"])


def p_noindent(text: str):
    """Параграф без отступа первой строки."""
    return Paragraph(text, styles()["NoIndent"])


def fig_caption(text: str):
    """Подпись к рисунку."""
    return Paragraph(text, styles()["FigCap"])


def on_page(canvas, doc):
    """Нумерация страниц в нижнем правом углу."""
    canvas.setFont("TNR", 11)
    canvas.drawRightString(20 * cm, 1.2 * cm, str(doc.page))
