"""Сборка PDF-презентации защиты ВКР (альбомный A4, ~13 слайдов).

Каждый слайд занимает одну страницу формата A4 landscape (29,7 × 21 см).
Стиль соответствует typical defense presentations: один большой заголовок,
ключевые тезисы / таблица / рисунок, минимальный текст.
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Spacer, Paragraph, Table, TableStyle, PageBreak, Image,
)

from drilling_mcdm import config as C
from drilling_mcdm.report.pdf_kit import register_fonts, USABLE_W


# ----------- Стили для слайдов (крупнее обычных) -----------
def _slide_styles():
    return {
        "SlideTitle": ParagraphStyle(
            "SlideTitle", fontName="TNR-B", fontSize=22, leading=28,
            alignment=TA_LEFT, spaceBefore=0, spaceAfter=12,
            textColor=colors.HexColor("#1a4f8b"),
        ),
        "SlideSubtitle": ParagraphStyle(
            "SlideSubtitle", fontName="TNR-I", fontSize=14, leading=18,
            alignment=TA_LEFT, spaceAfter=20,
            textColor=colors.HexColor("#555555"),
        ),
        "SlideBullet": ParagraphStyle(
            "SlideBullet", fontName="TNR", fontSize=16, leading=22,
            alignment=TA_LEFT, leftIndent=0.5 * cm, spaceAfter=8,
        ),
        "SlideText": ParagraphStyle(
            "SlideText", fontName="TNR", fontSize=14, leading=20,
            alignment=TA_LEFT, spaceAfter=6,
        ),
        "SlideKeyNumber": ParagraphStyle(
            "SlideKeyNumber", fontName="TNR-B", fontSize=36, leading=42,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1a4f8b"),
        ),
        "SlideLabel": ParagraphStyle(
            "SlideLabel", fontName="TNR", fontSize=13, leading=16,
            alignment=TA_CENTER, textColor=colors.HexColor("#555555"),
        ),
        "SlideFooter": ParagraphStyle(
            "SlideFooter", fontName="TNR-I", fontSize=10, leading=12,
            alignment=TA_CENTER, textColor=colors.HexColor("#888888"),
        ),
        "TitleHuge": ParagraphStyle(
            "TitleHuge", fontName="TNR-B", fontSize=24, leading=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1a4f8b"),
        ),
        "TitleSub": ParagraphStyle(
            "TitleSub", fontName="TNR", fontSize=16, leading=22,
            alignment=TA_CENTER,
        ),
        "TabCell": ParagraphStyle(
            "TabCell", fontName="TNR", fontSize=12, leading=14,
            alignment=TA_LEFT,
        ),
        "TabHead": ParagraphStyle(
            "TabHead", fontName="TNR-B", fontSize=12, leading=14,
            alignment=TA_CENTER,
        ),
    }


def _slide_header(story, S, number, title, subtitle=None):
    """Заголовок слайда: «Слайд N · Заголовок» сверху."""
    story.append(Paragraph(
        f"<font size='12' color='#888888'>Слайд {number}</font>  &nbsp;&nbsp;{title}",
        S["SlideTitle"]))
    if subtitle:
        story.append(Paragraph(subtitle, S["SlideSubtitle"]))


def _kpi_box(label: str, value: str, S):
    """Большая ячейка с числом и подписью."""
    t = Table(
        [[Paragraph(value, S["SlideKeyNumber"])],
         [Paragraph(label, S["SlideLabel"])]],
        colWidths=[5.5 * cm], rowHeights=[2.5 * cm, 1.2 * cm],
    )
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#1a4f8b")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f4fa")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def _table(header, rows, col_widths, S):
    data = [[Paragraph(c, S["TabHead"]) for c in header]]
    for r in rows:
        data.append([Paragraph(c, S["TabCell"]) for c in r])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d0dceb")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


# =========================================================================
# СЛАЙД 1 — Титульный
# =========================================================================
def slide_1_title(story, S):
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph(
        "САНКТ-ПЕТЕРБУРГСКИЙ ГОРНЫЙ УНИВЕРСИТЕТ<br/>"
        "ИМПЕРАТРИЦЫ ЕКАТЕРИНЫ II",
        S["TitleSub"]))
    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph(
        "ИССЛЕДОВАНИЕ МЕТОДОВ<br/>"
        "МНОГОКРИТЕРИАЛЬНОГО ВЫБОРА<br/>"
        "ПАРАМЕТРОВ БУРЕНИЯ<br/>"
        "ВЕРТИКАЛЬНЫХ СКВАЖИН",
        S["TitleHuge"]))
    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph(
        "Магистерская диссертация<br/>"
        "Направление: Системный анализ (СИСТ-24)",
        S["TitleSub"]))
    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph(
        "Магистрант: ____________________<br/>"
        "Научный руководитель: ____________________<br/><br/>"
        "Санкт-Петербург, 2026",
        S["TitleSub"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 2 — Актуальность
# =========================================================================
def slide_2_relevance(story, S):
    _slide_header(story, S, 2, "Актуальность темы",
                  "Почему задача важна сейчас")
    story.append(Paragraph("• Стоимость одной вертикальной скважины глубиной "
                           "3,5–4 км достигает 200–500 млн ₽; до 60 % — собственно "
                           "процесс бурения", S["SlideBullet"]))
    story.append(Paragraph("• Выбор режима бурения традиционно опирается на "
                           "экспертный опыт без формального учёта 7+ противоречивых "
                           "критериев одновременно", S["SlideBullet"]))
    story.append(Paragraph("• Потери от субоптимальных режимов оцениваются в "
                           "<b>5–10 %</b> от стоимости строительства скважины — "
                           "это десятки миллионов рублей в год для типового "
                           "предприятия", S["SlideBullet"]))
    story.append(Paragraph("• Существующие реализации ММПР в отрасли — обычно "
                           "только один метод, без анализа устойчивости "
                           "рекомендаций к колебаниям весов и шуму данных",
                           S["SlideBullet"]))
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph(
        "<b>Задача:</b> построить методику и инструмент, дающие технологу "
        "обоснованные и устойчивые рекомендации по режиму бурения с учётом "
        "всех ключевых критериев одновременно.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 3 — Цель и задачи
# =========================================================================
def slide_3_goal(story, S):
    _slide_header(story, S, 3, "Цель и задачи работы")
    story.append(Paragraph(
        "<b>Цель.</b> Исследование и сравнительный анализ методов ММПР "
        "(Fuzzy TOPSIS, AHP, VIKOR, ELECTRE I) применительно к задаче "
        "выбора параметров режима бурения вертикальной скважины; разработка "
        "программного инструмента и обоснование его экономической эффективности.",
        S["SlideText"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("<b>Задачи:</b>", S["SlideText"]))
    tasks = [
        "Сформировать систему критериев оценки режимов бурения",
        "Обосновать выбор четырёх методов ММПР различной природы",
        "Разработать программный инструмент drilling_mcdm",
        "Провести вычислительный эксперимент на данных Volve",
        "Оценить робастность рекомендаций (анализ чувствительности + Monte-Carlo)",
        "Рассчитать экономическую эффективность внедрения",
        "Оценить требования к БЖД и экологическому воздействию",
    ]
    for i, t in enumerate(tasks, 1):
        story.append(Paragraph(f"{i}. {t}", S["SlideBullet"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 4 — Объект, предмет, методы
# =========================================================================
def slide_4_object(story, S):
    _slide_header(story, S, 4, "Объект, предмет, методы исследования")
    story.append(Paragraph(
        "<b>Объект исследования:</b> процесс бурения вертикальной скважины "
        "в составе технологии разработки нефтегазовых месторождений.",
        S["SlideText"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>Предмет исследования:</b> методы и средства многокритериального "
        "выбора параметров режима бурения, обеспечивающие компромиссное "
        "согласование технико-экономических, технологических и экологических "
        "требований.",
        S["SlideText"]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("<b>Методы:</b>", S["SlideText"]))
    methods = [
        "Математическое моделирование (Bourgoyne–Young, Teale, "
        "Mohr–Coulomb, Hawkins)",
        "Алгоритмы ММПР: Fuzzy TOPSIS (Chen), AHP (Saaty), VIKOR "
        "(Opricovic & Tzeng), ELECTRE I (Roy)",
        "Статистический анализ: коэффициенты Спирмена, Кендалла τ и W",
        "Численный анализ чувствительности и метод Монте-Карло",
        "Программно-инженерные: модульное проектирование, "
        "автоматизированное тестирование",
    ]
    for m in methods:
        story.append(Paragraph(f"• {m}", S["SlideBullet"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 5 — Система критериев
# =========================================================================
def slide_5_criteria(story, S):
    _slide_header(story, S, 5, "Система из 8 критериев",
                  "Объединяет 3 группы — эффективность, безопасность, экология")
    rows = [
        ["K1", "Механическая скорость бурения (ROP)", "Quant.", "max", "м/ч"],
        ["K2", "Стоимость метра проходки",            "Quant.", "min", "₽/м"],
        ["K3", "Стойкость долота",                    "Quant.", "max", "м"],
        ["K4", "Вероятность осложнений",              "Score",  "min", "балл 1–5"],
        ["K5", "Устойчивость ствола скважины",        "Score",  "max", "балл 1–5"],
        ["K6", "Качество вскрытия пласта",            "Score",  "max", "балл 1–5"],
        ["K7", "Экологичность бурового раствора",     "Score",  "max", "балл 1–5"],
        ["K8", "Энергоёмкость процесса",              "Quant.", "min", "кВт·ч/м"],
    ]
    story.append(_table(
        ["Код", "Критерий", "Тип", "Направ.", "Единица"],
        rows,
        col_widths=[1.5 * cm, 10.0 * cm, 2.5 * cm, 2.5 * cm, 3.0 * cm],
        S=S))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "Группы: <b>технико-экономическая эффективность</b> (K1–K3, K8), "
        "<b>технологическая безопасность</b> (K4–K6), "
        "<b>экологичность</b> (K7). Все критерии формализованы — "
        "количественные через физические модели, балльные — через "
        "нормативные шкалы (OSPAR, Mohr–Coulomb, Hawkins).",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 6 — Источник данных и альтернативы
# =========================================================================
def slide_6_data(story, S):
    _slide_header(story, S, 6, "Источник данных и альтернативы",
                  "Volve Field (Equinor) — публичный эталонный датасет")
    story.append(Paragraph(
        "<b>Данные:</b> 151 запись параметров бурения по интервалу "
        "глубины 3 305–4 085 м из публичной выборки Volve (Equinor, "
        "CC BY-NC-SA 4.0). Целевой интервал расчётов — 3 500–3 800 м "
        "(12¼″ долото, песчаники с включениями глин).",
        S["SlideText"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>15 альтернативных режимов</b> по факторному плану 3×3×2×2 "
        "с исключением нерациональных комбинаций:",
        S["SlideText"]))
    rows = [
        ["WOB (осевая нагрузка)",   "60 / 120 / 180 кН"],
        ["RPM (частота вращения)",  "90 / 120 / 150 об/мин"],
        ["Тип долота",              "PDC / шарошечное"],
        ["Тип раствора",            "WBM / OBM / OBM+LCM"],
    ]
    story.append(_table(
        ["Фактор", "Уровни"],
        rows,
        col_widths=[6.0 * cm, 12.0 * cm],
        S=S))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "Модель ROP <b>откалибрована к фактической медиане</b> ROP "
        "Volve в целевом интервале (множитель ≈ 22,55) — это превращает "
        "B–Y из абсолютной модели в относительную и обеспечивает "
        "физическую достоверность критерия K1.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 7 — Веса критериев AHP
# =========================================================================
def slide_7_ahp(story, S):
    _slide_header(story, S, 7, "Веса критериев (метод AHP)",
                  "Главный собственный вектор парной матрицы 8×8")
    rows = [
        ["K2 — стоимость метра",          "20,0 %"],
        ["K4 — вероятность осложнений",   "19,0 %"],
        ["K5 — устойчивость ствола",      "16,9 %"],
        ["K1 — скорость бурения (ROP)",   "12,1 %"],
        ["K3 — стойкость долота",          "9,5 %"],
        ["K6 — качество вскрытия пласта",  "9,5 %"],
        ["K8 — энергоёмкость",             "8,3 %"],
        ["K7 — экологичность раствора",    "4,7 %"],
    ]
    story.append(_table(
        ["Критерий", "Вес"],
        rows,
        col_widths=[12.0 * cm, 4.0 * cm],
        S=S))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        f"<b>Проверка согласованности матрицы (Saaty, 1980):</b> "
        f"λ<sub>max</sub> = 8,086;  CI = 0,012;  RI(8) = 1,41;  "
        f"<b>CR = 0,0087</b> &nbsp;«&nbsp;0,10 — экспертные оценки "
        "согласованы.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 8 — Результаты ранжирования
# =========================================================================
def slide_8_rankings(story, S):
    _slide_header(story, S, 8, "Результаты пяти ранжирующих процедур",
                  "Топ-5 альтернатив по каждому методу")
    rows = [
        ["1", "<b>A10</b> (PDC/OBM, 180 кН, 150 об/мин)", "2", "1",  "1",  "2",  "3"],
        ["2", "<b>A15</b> (PDC/OBM+LCM, 120/120)",        "3", "2",  "2",  "1",  "1"],
        ["3", "A09 (PDC/OBM, 180 кН, 120 об/мин)",        "6", "3",  "3",  "3",  "4"],
        ["4", "A07 (PDC/OBM, 120 кН, 150 об/мин)",        "5", "4",  "4",  "4",  "2"],
        ["5", "A05 (PDC/WBM, 120 кН, 120 об/мин)",        "1", "5",  "5",  "6",  "7"],
    ]
    story.append(_table(
        ["Σ", "Альтернатива", "FT-eq", "FT-AHP", "AHP", "VIKOR", "ELECTRE"],
        rows,
        col_widths=[1.0 * cm, 11.0 * cm, 1.6 * cm, 1.6 * cm,
                    1.3 * cm, 1.6 * cm, 1.9 * cm],
        S=S))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "Компенсаторные методы (Fuzzy TOPSIS, AHP) выбирают <b>A10</b> — "
        "режим с максимальной средней эффективностью; outranking-методы "
        "(VIKOR, ELECTRE I) выбирают <b>A15</b> — режим без слабых "
        "сторон (минимальный максимум регрета). Различие имеет "
        "методологическую, а не вычислительную природу.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 9 — Согласованность методов
# =========================================================================
def slide_9_agreement(story, S, root):
    _slide_header(story, S, 9, "Согласованность методов ММПР",
                  "Коэффициент Кендалла W = 0,925 (p &lt; 10⁻⁸)")
    # Метрики слева, картинка справа
    kpi_table = Table(
        [[_kpi_box("Kendall W", "0,925", S),
          _kpi_box("p-value", "&lt; 10⁻⁸", S),
          _kpi_box("avg ρ Spearman", "0,91", S)]],
        colWidths=[6.0 * cm, 6.0 * cm, 6.0 * cm],
    )
    kpi_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.4 * cm))
    fig = root / "drilling_mcdm" / "out" / "fig_spearman.png"
    if fig.exists():
        story.append(Image(str(fig), width=10 * cm, height=8 * cm,
                           hAlign='CENTER'))
    story.append(Paragraph(
        "Пять процедур дают близкие ранжирования; различие в топ-1 "
        "связано с философией метода (компенсаторная vs outranking).",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 10 — Анализ чувствительности
# =========================================================================
def slide_10_sensitivity(story, S, root):
    _slide_header(story, S, 10, "Анализ чувствительности",
                  "Tornado по весам ±20 % + Monte-Carlo по шуму 5 %")
    kpi_table = Table(
        [[_kpi_box("Смен лидера", "1 / 16", S),
          _kpi_box("P(A10 — топ-1)", "82,2 %", S),
          _kpi_box("P(топ-3 для A10)", "99,7 %", S)]],
        colWidths=[6.0 * cm, 6.0 * cm, 6.0 * cm],
    )
    kpi_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.3 * cm))
    fig = root / "drilling_mcdm" / "out" / "fig_mc.png"
    if fig.exists():
        story.append(Image(str(fig), width=14 * cm, height=8 * cm,
                           hAlign='CENTER'))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        "Из 16 пертурбаций весов (8 критериев × 2 направления) лидер "
        "сменился 1 раз — только при +20 % к весу K5 (устойчивость ствола). "
        "Monte-Carlo на 1 000 прогонов подтверждает: A10 — лидер в 82 % "
        "случаев, а топ-3 (A10, A15, A09) сохраняется в 97 % и более.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 11 — Экономика
# =========================================================================
def slide_11_economics(story, S):
    _slide_header(story, S, 11, "Экономическая эффективность",
                  "При ставке дисконтирования 17,5 % (ЦБ РФ + 3 п.п. премии)")
    # 4 ключевых KPI в строку
    kpi_row = Table(
        [[
            _kpi_box("NPV", "+672 тыс ₽", S),
            _kpi_box("PI", "1,72", S),
            _kpi_box("IRR", "46 %", S),
            _kpi_box("DPP", "2,42 года", S),
        ]],
        colWidths=[5.0 * cm, 5.0 * cm, 5.0 * cm, 5.0 * cm],
    )
    kpi_row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_row)
    story.append(Spacer(1, 0.6 * cm))
    rows = [
        ["Капитальные вложения K",        "930,8 тыс ₽"],
        ["Эксплуатационные расходы Эз",   "424,5 тыс ₽/год"],
        ["Годовая экономия Эк",            "1 100 тыс ₽/год"],
        ["Чистая прибыль (после налога)",  "506,6 тыс ₽/год"],
        ["Срок окупаемости (статика)",     "1,84 года"],
    ]
    story.append(_table(
        ["Показатель", "Значение"],
        rows,
        col_widths=[9.0 * cm, 6.0 * cm],
        S=S))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Проект <b>экономически эффективен</b>: положительный NPV, "
        "PI > 1, IRR существенно выше принятой ставки дисконтирования, "
        "окупаемость менее 3 лет.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 12 — Программный инструмент
# =========================================================================
def slide_12_software(story, S):
    _slide_header(story, S, 12, "Программный инструмент drilling_mcdm",
                  "Python 3.13, авторская реализация всех 4 методов ММПР")
    kpi_row = Table(
        [[
            _kpi_box("Строк кода", "~3 000", S),
            _kpi_box("Модулей", "27", S),
            _kpi_box("Тестов", "41 / 41", S),
            _kpi_box("Запуск", "10 сек", S),
        ]],
        colWidths=[5.0 * cm, 5.0 * cm, 5.0 * cm, 5.0 * cm],
    )
    kpi_row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_row)
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("<b>Архитектура — модульная, ациклическая:</b>",
                           S["SlideText"]))
    bullets = [
        "<b>data/</b> — загрузка CSV, конверсия единиц, профиль интервала",
        "<b>criteria/</b> — 8 модулей расчёта критериев (K1–K8)",
        "<b>mcdm/</b> — 5 модулей: Fuzzy TOPSIS, AHP, VIKOR, ELECTRE I, веса",
        "<b>analysis/</b> — корреляции рангов, Monte-Carlo, графики",
        "<b>report/</b> — 9 PDF-сборщиков разделов диссертации",
        "<b>tests/</b> — sanity + эталоны Saaty 1980, Chen 2000",
    ]
    for b in bullets:
        story.append(Paragraph(f"• {b}", S["SlideBullet"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>Одна команда:</b> <font name='Courier'>python drilling_mcdm/"
        "pipeline.py</font> &nbsp;→ полный комплект артефактов + единый PDF "
        "диссертации 88 стр.",
        S["SlideText"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 13 — Выводы
# =========================================================================
def slide_13_conclusions(story, S):
    _slide_header(story, S, 13, "Выводы и положения на защиту")
    points = [
        "Сформирована <b>система из 8 критериев</b> оценки режимов "
        "бурения, охватывающая 3 группы — эффективность, безопасность, "
        "экологию.",
        "К матрице 15×8 применены <b>4 метода ММПР</b> (5 ранжирующих "
        "процедур); согласованность результатов — Kendall W = 0,925 (p &lt; 10⁻⁸).",
        "Различие между компенсаторными методами (выбор A10) и "
        "outranking-методами (выбор A15) имеет <b>методологическую, "
        "а не вычислительную</b> природу.",
        "Робастность рекомендаций подтверждена: <b>1 смена лидера</b> "
        "из 16 при ±20 % весов; <b>82 % устойчивости</b> в Monte-Carlo "
        "при шуме 5 %.",
        "Экономическая эффективность подтверждена: NPV = +672 тыс ₽, "
        "PI = 1,72, IRR ≈ 46 % при r = 17,5 %.",
        "Внедрение инструмента способствует <b>снижению экологического "
        "воздействия</b>: −4…9 т NO_x/год за счёт сокращения времени "
        "бурения на 10–15 %.",
        "Разработан программный пакет <b>drilling_mcdm</b> "
        "(~3 000 строк, 41 тест), <b>воспроизводимый одной командой</b>.",
    ]
    for i, t in enumerate(points, 1):
        story.append(Paragraph(f"{i}. {t}", S["SlideBullet"]))
    story.append(PageBreak())


# =========================================================================
# СЛАЙД 14 — Благодарности
# =========================================================================
def slide_14_thanks(story, S):
    story.append(Spacer(1, 5 * cm))
    story.append(Paragraph("Спасибо за внимание!", S["TitleHuge"]))
    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph("Готов ответить на ваши вопросы.", S["TitleSub"]))
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph(
        "drilling_mcdm — программный инструмент многокритериального<br/>"
        "выбора параметров бурения вертикальных скважин<br/>"
        "Санкт-Петербург, 2026",
        S["SlideFooter"]))


# =========================================================================
# Сборка
# =========================================================================
def build(out_path: Path | str) -> Path:
    register_fonts()
    S = _slide_styles()
    story = []

    slide_1_title(story, S)
    slide_2_relevance(story, S)
    slide_3_goal(story, S)
    slide_4_object(story, S)
    slide_5_criteria(story, S)
    slide_6_data(story, S)
    slide_7_ahp(story, S)
    slide_8_rankings(story, S)
    slide_9_agreement(story, S, C.ROOT)
    slide_10_sensitivity(story, S, C.ROOT)
    slide_11_economics(story, S)
    slide_12_software(story, S)
    slide_13_conclusions(story, S)
    slide_14_thanks(story, S)

    doc = SimpleDocTemplate(
        str(out_path), pagesize=landscape(A4),
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.0 * cm, bottomMargin=1.0 * cm,
        title="Презентация защиты ВКР",
        author="ВКР: многокритериальный выбор параметров бурения")
    doc.build(story)
    return Path(out_path)
