"""Сборка PDF «Аннотация (RU + EN) + Перечень сокращений»
для дипломного проекта.
"""
from __future__ import annotations
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Spacer, Paragraph, PageBreak

from drilling_mcdm.report.pdf_kit import (
    styles, register_fonts, p, p_noindent, make_table, on_page,
)


def _abstract_ru(story):
    S = styles()
    story.append(Paragraph("АННОТАЦИЯ", S["H1"]))
    story.append(p(
        "Работа посвящена применению методов многокритериального "
        "принятия решений (ММПР) к задаче выбора параметров режима "
        "бурения вертикальных скважин. Актуальность темы определяется "
        "потерями 5–10 % от стоимости строительства скважины при "
        "субоптимальном выборе режима в условиях противоречивых "
        "критериев — производительности, стоимости, ресурса "
        "инструмента, риска осложнений и экологичности."))
    story.append(p(
        "Цель работы — совершенствование инженерного процесса выбора "
        "режима бурения вертикальной скважины за счёт внедрения "
        "формальной многокритериальной процедуры принятия решений, "
        "обеспечивающей сокращение непроизводительного времени "
        "бурения и снижение затрат на проходку. Поставленные задачи: "
        "формализация системы критериев на физических моделях; "
        "генерация альтернативных режимов; реализация четырёх методов "
        "ММПР (Fuzzy TOPSIS, AHP, VIKOR, ELECTRE I); анализ устойчивости "
        "результатов; оценка экономической эффективности внедрения."))
    story.append(p(
        "В первом разделе сформирована система из 8 критериев K1–K8 "
        "на физических моделях (Bourgoyne–Young, Teale, Hawkins, "
        "Mohr–Coulomb); на основе данных месторождения Volve "
        "(Equinor) построена оценочная матрица 15 альтернатив × "
        "8 критериев. Во втором разделе реализованы четыре метода "
        "ММПР с весами по AHP (индекс согласованности CR = 0,009); "
        "лидер ранжирования A10 устойчив в 82 % прогонов Monte-Carlo, "
        "согласованность пяти процедур по Кендаллу W = 0,925. В "
        "третьем разделе доказана экономическая целесообразность "
        "внедрения: чистая приведённая стоимость NPV = 671,6 тыс. ₽, "
        "внутренняя норма доходности IRR = 46,3 %, дисконтированный "
        "срок окупаемости DPP = 2,42 года. В четвёртом разделе "
        "проанализированы опасные и вредные производственные факторы, "
        "разработаны инженерные мероприятия по их минимизации, оценено "
        "воздействие проекта на окружающую среду."))
    story.append(p(
        "Полученные результаты рекомендованы к использованию проектными "
        "подразделениями нефтегазодобывающих предприятий для обоснования "
        "выбора режима бурения вертикальных скважин."))
    story.append(p(
        "Работа содержит пояснительную записку объёмом 108 страниц "
        "основного текста, 25 рисунков, 26 таблиц, 20 формул, "
        "79 источников и 1 приложение."))
    story.append(PageBreak())


def _abstract_en(story):
    S = styles()
    story.append(Paragraph("ABSTRACT", S["H1"]))
    story.append(p(
        "The thesis applies multi-criteria decision-making (MCDM) methods "
        "to the selection of drilling regime parameters for vertical wells. "
        "Suboptimal regime selection under conflicting criteria — "
        "productivity, cost, tool life, complication risk, environmental "
        "impact — causes losses of 5–10 % of well construction cost."))
    story.append(p(
        "The aim is a comparative study of four MCDM methods and the "
        "development of a software tool recommending the optimal regime. "
        "Tasks: formalize the criteria system on physical models; generate "
        "alternative regimes; implement Fuzzy TOPSIS, AHP, VIKOR and "
        "ELECTRE I; analyse robustness; evaluate the economic feasibility "
        "of deployment."))
    story.append(p(
        "A system of 8 criteria K1–K8 is built on Bourgoyne–Young, Teale, "
        "Hawkins and Mohr–Coulomb models; using the Volve dataset (Equinor) "
        "a 15×8 decision matrix is formed. AHP weights are obtained "
        "(consistency CR = 0.009); leader A10 is robust in 82 % of "
        "Monte-Carlo runs, with Kendall’s W = 0.925 across five procedures. "
        "Economic evaluation: NPV = 671.6 kRUB, IRR = 46.3 %, "
        "DPP = 2.42 years. Occupational hazards are analysed and "
        "engineering mitigation measures are designed."))
    story.append(p(
        "Results are recommended for design departments of oil and gas "
        "enterprises to support the choice of vertical-well drilling "
        "regimes. The thesis contains 108 pages, 25 figures, 26 tables, "
        "20 formulas, 79 references and 1 appendix."))
    story.append(PageBreak())


def _abbreviations(story):
    S = styles()
    story.append(Paragraph("ПЕРЕЧЕНЬ СОКРАЩЕНИЙ", S["H1"]))
    rows = [
        ["AHP", "Analytic Hierarchy Process (метод аналитических иерархий Саати)"],
        ["BHA", "Bottom Hole Assembly (компоновка низа бурильной колонны)"],
        ["B-Y", "модель Bourgoyne–Young расчёта скорости проходки"],
        ["CC", "Closeness Coefficient (коэффициент близости в TOPSIS)"],
        ["CI", "Consistency Index (индекс согласованности AHP)"],
        ["CR", "Consistency Ratio (коэффициент согласованности AHP)"],
        ["DCF", "Discounted Cash Flow (дисконтированный денежный поток)"],
        ["DPP", "Discounted Payback Period (дисконтированный срок окупаемости)"],
        ["ELECTRE", "ELimination Et Choix Traduisant la REalité (метод outranking)"],
        ["FNIS", "Fuzzy Negative-Ideal Solution"],
        ["FPIS", "Fuzzy Positive-Ideal Solution"],
        ["IRR", "Internal Rate of Return (внутренняя норма доходности)"],
        ["KLOGH", "Permeability (log-derived horizontal) — проницаемость"],
        ["KNBK / КНБК", "компоновка низа бурильной колонны"],
        ["LCM", "Loss Circulation Material (кольматирующие добавки)"],
        ["LWD", "Logging While Drilling (каротаж в процессе бурения)"],
        ["ММПР", "методы многокритериального принятия решений"],
        ["MSE", "Mechanical Specific Energy (удельная механическая энергия)"],
        ["NCF", "Net Cash Flow (чистый денежный поток)"],
        ["NPV", "Net Present Value (чистая приведённая стоимость)"],
        ["OBM", "Oil-Based Mud (буровой раствор на углеводородной основе)"],
        ["OSPAR",
         "Convention for the Protection of the Marine Environment of "
         "the North-East Atlantic"],
        ["PDC", "Polycrystalline Diamond Compact (поликристаллический алмазный)"],
        ["PHIF", "Effective Porosity (эффективная пористость)"],
        ["PI", "Profitability Index (индекс доходности)"],
        ["PLONOR",
         "Poses Little Or No Risk (категория экологической безопасности "
         "буровых растворов по OSPAR)"],
        ["PVT",
         "Pressure-Volume-Temperature (изучение фазового поведения "
         "пластовой системы)"],
        ["RI", "Random Index (случайный индекс согласованности AHP, Saaty 1980)"],
        ["ROP", "Rate of Penetration (механическая скорость бурения)"],
        ["RPM", "Revolutions Per Minute (частота вращения долота, об/мин)"],
        ["SAW", "Simple Additive Weighting (метод взвешенной суммы)"],
        ["SW", "Water Saturation (водонасыщенность)"],
        ["TFN", "Triangular Fuzzy Number (треугольное нечёткое число)"],
        ["TOPSIS",
         "Technique for Order of Preference by Similarity to Ideal Solution"],
        ["UCS", "Unconfined Compressive Strength (предел прочности на сжатие)"],
        ["VIKOR",
         "VIseKriterijumska Optimizacija i Kompromisno Resenje "
         "(многокритериальная оптимизация и компромисс)"],
        ["VSH", "Shale Volume (объёмная доля глинистых минералов)"],
        ["WBM", "Water-Based Mud (буровой раствор на водной основе)"],
        ["WITSML", "Wellsite Information Transfer Standard Markup Language"],
        ["WOB", "Weight On Bit (осевая нагрузка на долото)"],
        ["БСВ", "буровые сточные воды"],
        ["БУ", "буровая установка"],
        ["ВКР", "выпускная квалификационная работа"],
        ["ВНД", "внутренняя норма доходности (см. IRR)"],
        ["ГИС", "геофизические исследования скважин"],
        ["ГНВП", "газонефтеводопроявление"],
        ["ИД", "индекс доходности (см. PI)"],
        ["МСБ", "механическая скорость бурения (см. ROP)"],
        ["ОБР", "отработанный буровой раствор"],
        ["ООС", "охрана окружающей среды"],
        ["ПЭВМ", "персональная электронно-вычислительная машина"],
        ["СПО", "спуско-подъёмные операции"],
        ["ЧДД", "чистый дисконтированный доход (см. NPV)"],
        ["ЧС", "чрезвычайная ситуация"],
    ]
    story.append(make_table(
        "",
        ["Сокращение", "Расшифровка"],
        rows,
        col_widths=[3.0 * cm, 14.0 * cm]))


def build(out_path: Path | str) -> Path:
    register_fonts()
    S = styles()
    story = []

    _abstract_ru(story)
    _abstract_en(story)
    _abbreviations(story)

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=2.5 * cm, rightMargin=1.5 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="Аннотация и перечень сокращений",
        author="ВКР: многокритериальный выбор параметров бурения")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return Path(out_path)
