"""Приложение А (справочное): листинги ключевых модулей, полная оценочная
матрица, результаты тестирования.

Оформление — по ГОСТ 7.32-2017:
    • Заголовок приложения: «ПРИЛОЖЕНИЕ А» прописными полужирным по центру
    • Ниже — статус «(справочное)»
    • Затем — содержательный заголовок с прописной, полужирным, по центру
    • Разделы внутри приложения — А.1, А.2, …, А.6
    • Таблицы — «Таблица А.1», листинги — «Листинг А.1»
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Spacer, Paragraph, Preformatted

from drilling_mcdm import config as C
from drilling_mcdm.report.pdf_kit import (
    styles, register_fonts, p, p_noindent, make_table, on_page,
)


def _code(text: str, caption: str | None = None):
    """Оформление листинга по ГОСТ 7.32-2017: подпись сверху,
    моноширинный шрифт Courier New 10pt, отступ от левого края."""
    S = styles()
    # Подпись листинга — по центру, TNR 11pt (как для таблиц/рисунков)
    caption_style = ParagraphStyle(
        "ListingCap", parent=S["Body"],
        alignment=TA_CENTER, fontSize=11, leading=13,
        spaceBefore=6, spaceAfter=4,
    )
    # Сам код: Courier New 10pt, 1.15 межстрочный интервал
    code_style = ParagraphStyle(
        "AppCode", fontName="CourierNew", fontSize=10, leading=12,
        leftIndent=1.25 * cm, alignment=TA_LEFT,
        spaceBefore=2, spaceAfter=8,
    )
    out = []
    if caption:
        out.append(Paragraph(caption, caption_style))
    out.append(Preformatted(text, code_style))
    return out


# =========================================================================
def _section_config(story):
    story.append(p_noindent("<b>А.1 Конфигурация пакета (фрагмент config.py)</b>"))
    story.append(p(
        "Все физические константы, ставки заработной платы, AHP-матрица и "
        "OSPAR-шкала собраны в едином файле <i>drilling_mcdm/config.py</i>. "
        "Это упрощает актуализацию параметров без правки расчётных модулей."))
    story.extend(_code("""# === Свойства интервала и долота ============================
BIT_DIAMETER_M = 0.3115       # 12¼" → 311.15 мм, [API SPEC 7-1]
BIT_AREA_M2    = math.pi * BIT_DIAMETER_M ** 2 / 4   # ≈ 0.0762 м²
TARGET_DEPTH_FROM_M = 3500.0
TARGET_DEPTH_TO_M   = 3800.0

# === Bourgoyne-Young: коэффициенты ===========================
BY_A2 = 0.00007        # глубинная компакция, [1/м]
BY_A5_PDC     = 0.85   # bit weight exponent (PDC)
BY_A5_TRICONE = 0.50   # шарошечное
BY_A6 = 0.60           # RPM exponent
BY_WDB_T = 0.20        # пороговая нагрузка, кН/мм

# === Teale (для K8) ==========================================
MU_PDC     = 0.4
MU_TRICONE = 0.25

# === Стоимости (для K2) ======================================
C_RIG_RUB_PER_HOUR = 250_000.0
C_BIT_PDC_RUB      = 1_200_000.0
C_BIT_TRICONE_RUB  = 350_000.0

# === AHP попарная матрица 8×8 ================================
AHP_MATRIX = np.array([
    # K1     K2     K3     K4     K5     K6     K7     K8
    [1.0,   1/2,   1.0,   1/2,   1.0,   1.0,   3.0,   2.0],   # K1 — ROP
    [2.0,   1.0,   2.0,   1.0,   1.0,   2.0,   4.0,   3.0],   # K2 — стоимость
    [1.0,   1/2,   1.0,   1/2,   1/2,   1.0,   2.0,   1.0],   # K3 — стойкость
    [2.0,   1.0,   2.0,   1.0,   1.0,   2.0,   4.0,   2.0],   # K4 — риск
    [1.0,   1.0,   2.0,   1.0,   1.0,   2.0,   3.0,   2.0],   # K5 — стабильность
    [1.0,   1/2,   1.0,   1/2,   1/2,   1.0,   2.0,   1.0],   # K6 — вскрытие
    [1/3,   1/4,   1/2,   1/4,   1/3,   1/2,   1.0,   1/2],   # K7 — экология
    [1/2,   1/3,   1.0,   1/2,   1/2,   1.0,   2.0,   1.0],   # K8 — энергия
])
SAATY_CR_THRESHOLD = 0.10
""",
        "Листинг А.1 — Ключевые константы и AHP-матрица из config.py"))


def _section_k1(story):
    story.append(p_noindent("<b>А.2 Расчёт критерия K1 — модель Bourgoyne–Young "
                            "с калибровкой</b>"))
    story.append(p(
        "Реализация модели механической скорости бурения с автоматической "
        "калибровкой к фактической медиане ROP из исходного датасета. "
        "Используется в файле <i>criteria/k1_rop.py</i>."))
    story.extend(_code("""def _raw_rop(wob_kN, rpm, bit_type, profile):
    d_b_mm = C.BIT_DIAMETER_M * 1000.0
    w_norm = wob_kN / d_b_mm
    a5 = C.BY_A5_PDC if bit_type == "PDC" else C.BY_A5_TRICONE
    f_depth = math.exp(C.BY_A2 * (10000.0 - profile.depth_mid_m))
    f_wob   = (w_norm / C.BY_WDB_T) ** a5
    f_rpm   = (rpm / 60.0) ** C.BY_A6
    f_vsh   = math.exp(-C.VSH_FADE_COEF * profile.vsh_mean)
    return C.BY_A1 * f_depth * f_wob * f_rpm * f_vsh


def calibration_factor(profile):
    raw = _raw_rop(profile.wob_p50_kN, profile.rpm_p50, "PDC", profile)
    if raw <= 0:
        return 1.0
    return profile.rop_p50_mph / raw


def compute(alts, profile):
    cal = calibration_factor(profile)
    vals = [cal * _raw_rop(row.WOB_kN, row.RPM_rpm, row.BitType, profile)
            for row in alts.itertuples()]
    return pd.Series(vals, index=alts.index, name="K1")
""",
        "Листинг А.2 — Реализация критерия K1 (criteria/k1_rop.py)"))


def _section_fuzzy_topsis(story):
    story.append(p_noindent("<b>А.3 Реализация Fuzzy TOPSIS (Chen 2000)</b>"))
    story.extend(_code("""def rank(K, weights=None, directions=None, kinds=None):
    if directions is None: directions = C.DIRECTIONS
    if kinds is None:      kinds = C.CRITERION_TYPES
    w = {c: float(weights[c]) for c in K.columns} if weights is not None \\
        else {c: 1.0/len(K.columns) for c in K.columns}

    # Шаг 1: значения → TFN
    M = {crit: [value_to_tfn(float(v), kinds.get(crit, "quantitative"))
                for v in K[crit]] for crit in K.columns}

    # Шаг 2: Chen-нормализация
    norm = {}
    for crit, col in M.items():
        if directions[crit] == "+":
            u_star = max(t.u for t in col) or 1e-12
            norm[crit] = [TFN(t.l/u_star, t.m/u_star, t.u/u_star) for t in col]
        else:
            l_star = min(t.l for t in col) or 1e-12
            norm[crit] = [TFN(l_star/t.u, l_star/t.m, l_star/t.l) for t in col]

    # Шаг 3: взвешивание + vertex-distance до FPIS/FNIS
    fpis, fnis = TFN(1,1,1), TFN(0,0,0)
    d_plus, d_minus = [], []
    for i in range(len(K.index)):
        dp, dm = 0.0, 0.0
        for crit in K.columns:
            t = norm[crit][i]
            w_tfn = TFN(w[crit], w[crit], w[crit])
            v = t * w_tfn
            dp += _vertex_distance(v, fpis)
            dm += _vertex_distance(v, fnis)
        d_plus.append(dp); d_minus.append(dm)

    cc = [dm / (dp + dm) for dp, dm in zip(d_plus, d_minus)]
    ranks = pd.Series(cc, index=K.index).rank(ascending=False, method="min").astype(int)
    return pd.DataFrame({"CC": cc, "Rank": ranks.values}, index=K.index)
""",
        "Листинг А.3 — Алгоритм Fuzzy TOPSIS (mcdm/fuzzy_topsis.py)"))


def _section_ahp(story):
    story.append(p_noindent("<b>А.4 Расчёт весов критериев методом AHP</b>"))
    story.extend(_code("""def ahp_weights(matrix, crits=None):
    n = matrix.shape[0]
    assert matrix.shape == (n, n)

    # Главное собственное значение и вектор
    eigvals, eigvecs = np.linalg.eig(matrix)
    idx = int(np.argmax(eigvals.real))
    lam_max = float(eigvals[idx].real)
    v = np.abs(eigvecs[:, idx].real)
    weights_arr = v / v.sum()

    # Индекс согласованности по Saaty
    CI = (lam_max - n) / (n - 1) if n > 1 else 0.0
    RI = C.SAATY_RI.get(n, 1.5)
    CR = CI / RI if RI > 0 else 0.0

    if crits is None:
        crits = [f"K{i + 1}" for i in range(n)]
    return AHPResult(
        weights=pd.Series(weights_arr, index=crits, name="weights_ahp"),
        lambda_max=lam_max, CI=float(CI), CR=float(CR),
        is_consistent=bool(CR <= C.SAATY_CR_THRESHOLD),
    )
""",
        "Листинг А.4 — Расчёт AHP-весов и CR (mcdm/weights.py)"))


def _section_k_matrix(story):
    """Полная оценочная матрица 15×8 + альтернативы (PDC/Tricone/MudType)."""
    story.append(p_noindent("<b>А.5 Полная оценочная матрица K</b>"))
    story.append(p(
        "Таблица содержит вычисленные значения восьми критериев для каждой "
        "из 15 альтернатив. Воспроизводится одной командой "
        "<i>python drilling_mcdm/pipeline.py</i>."))

    # Загружаем данные и считаем матрицу
    from drilling_mcdm.data.load import load_clean_csv
    from drilling_mcdm.data.well_profile import aggregate
    from drilling_mcdm.alternatives.generator import build as build_alts
    from drilling_mcdm.criteria import (
        k1_rop, k2_cost, k3_bit_life, k4_risk, k5_stability,
        k6_completion, k7_ecology, k8_energy,
    )

    df = load_clean_csv()
    profile = aggregate(df)
    alts = build_alts()
    k1 = k1_rop.compute(alts, profile)
    k3 = k3_bit_life.compute(alts, profile, k1)
    k2 = k2_cost.compute(alts, profile, k1, k3)
    k4 = k4_risk.compute(alts, profile, k1)
    k5 = k5_stability.compute(alts, profile)
    k6 = k6_completion.compute(alts, profile)
    k7 = k7_ecology.compute(alts)
    k8 = k8_energy.compute(alts, profile, k1)

    rows = []
    for code, row in alts.iterrows():
        rows.append([
            code,
            f"{row.BitType}/{row.MudType}",
            str(int(row.WOB_kN)), str(int(row.RPM_rpm)),
            f"{k1.loc[code]:.1f}",
            f"{int(round(k2.loc[code])):,}".replace(",", " "),
            f"{int(round(k3.loc[code])):,}".replace(",", " "),
            str(int(k4.loc[code])), str(int(k5.loc[code])),
            str(int(k6.loc[code])), str(int(k7.loc[code])),
            f"{k8.loc[code]:.2f}",
        ])
    story.append(make_table(
        "Таблица А.1 — Полная оценочная матрица 15 × 8",
        ["Код", "Конфиг.", "WOB", "RPM", "K1, м/ч", "K2, ₽/м",
         "K3, м", "K4", "K5", "K6", "K7", "K8"],
        rows,
        col_widths=[1.0 * cm, 2.0 * cm, 0.9 * cm, 0.9 * cm, 1.2 * cm,
                    1.7 * cm, 1.4 * cm, 0.7 * cm, 0.7 * cm,
                    0.7 * cm, 0.7 * cm, 1.4 * cm]))


def _section_tests(story):
    story.append(p_noindent("<b>А.6 Состав и результаты автоматизированных "
                            "тестов</b>"))
    story.append(p(
        "Программный инструмент покрыт 41 автоматизированным тестом, "
        "сгруппированным по функциональным областям. Все тесты проходят со "
        "100 %-м успехом в финальной версии."))
    rows = [
        ["test_sanity_k.py", "test_csv_median_rop",
         "Медиана ROP в CSV после конверсии единиц в диапазоне 20–40 м/ч"],
        ["", "test_k1_range",
         "Значения K1 для всех 15 альтернатив в диапазоне 5–50 м/ч"],
        ["", "test_k2_range",
         "Значения K2 в диапазоне 5 000–200 000 ₽/м"],
        ["", "test_k3_range_pdc",
         "Стойкость PDC в диапазоне 500–3 000 м"],
        ["", "test_k4_k5_k6_k7_scores_1_to_5",
         "Балльные критерии в диапазоне 1..5"],
        ["", "test_k8_mse_at_pdc_typical",
         "MSE для типового PDC-режима в диапазоне 80–800 МПа"],
        ["", "test_calibration_factor_positive",
         "Калибровочный множитель B-Y > 0"],
        ["", "test_ranking_uniqueness",
         "Каждый ранг в [1..15] встречается ровно один раз"],
        ["test_fuzzy_topsis.py", "test_vertex_distance_self_zero",
         "d(TFN, TFN) = 0"],
        ["", "test_vertex_distance_to_fpis",
         "d((1,1,1), (1,1,1)) = 0"],
        ["", "test_value_to_tfn_quantitative",
         "10.0 → (9.0, 10.0, 11.0)"],
        ["", "test_value_to_tfn_score_extremes",
         "Балл 1 → VL=(1,1,3); балл 5 → VH=(7,9,9)"],
        ["", "test_chen_dominance",
         "Доминирующая альтернатива — ранг 1"],
        ["", "test_reproducibility",
         "Повторный запуск даёт идентичный результат"],
        ["test_ahp.py", "test_main_ahp_matrix_consistent",
         "CR главной 8×8 матрицы ≤ 0,10"],
        ["", "test_main_ahp_weights_sum_to_one",
         "Сумма AHP-весов = 1"],
        ["", "test_main_ahp_priority_order",
         "Топ-3 веса — K2, K4, K5"],
        ["", "test_perfect_consistency_from_weights",
         "Матрица из w_i/w_j → CR ≈ 0"],
        ["", "test_saaty_book_example",
         "Эталон Saaty 1980 (выбор автомобиля) — приоритеты с допуском ±3%"],
        ["", "test_pairwise_from_values_benefit",
         "Для benefit-критериев a_ij = K_i/K_j"],
        ["", "test_pairwise_from_values_cost",
         "Для cost-критериев a_ij = K_j/K_i"],
        ["", "test_pairwise_cap_to_saaty_scale",
         "Отношения клипуются в [1/9, 9]"],
        ["", "test_equal_weights",
         "Равные веса w_i = 1/n"],
        ["test_vikor_electre.py", "test_vikor_dominance",
         "Доминирующая альтернатива — Q = 0, ранг 1"],
        ["", "test_vikor_q_in_unit_range",
         "Q ∈ [0, 1] для всех альтернатив"],
        ["", "test_vikor_reproducibility",
         "Воспроизводимость VIKOR"],
        ["", "test_vikor_perfect_dominance_compromise_set",
         "C1 + C2 выполнены для доминирующей альтернативы"],
        ["", "test_electre_dominance",
         "Доминирующая альтернатива — максимум NetScore"],
        ["", "test_electre_concordance_complement",
         "c(A1, A2) = 1 при полном доминировании A1"],
        ["", "test_electre_discordance_no_self",
         "d(A1, A2) = 0 при доминировании"],
        ["", "test_electre_concordance_in_unit_range",
         "Все значения c ∈ [0, 1]"],
        ["test_analysis.py", "test_spearman_identity",
         "ρ(rk, rk) = 1"],
        ["", "test_spearman_reversed",
         "ρ(rk, rev(rk)) = −1"],
        ["", "test_kendall_w_perfect_agreement",
         "W = 1 для идентичных ранжирований"],
        ["", "test_kendall_w_in_unit_range",
         "W ∈ [0, 1] для случайных ранжирований"],
        ["", "test_top_k_agreement_self",
         "Top-K соответствие метода с собой = 1"],
        ["", "test_top_k_agreement_disjoint",
         "Top-K соответствие непересекающихся — 0"],
        ["", "test_renormalize_preserves_sum",
         "Ренормировка весов сохраняет сумму = 1"],
        ["", "test_renormalize_increases_target_weight",
         "Перетурбация веса даёт ожидаемый знак изменения"],
        ["", "test_monte_carlo_reproducible_with_seed",
         "Идентичный seed → идентичный результат MC"],
        ["", "test_monte_carlo_top1_prob_in_unit_range",
         "P(top-1) ∈ [0, 1]"],
    ]
    story.append(make_table(
        "Таблица А.2 — Полный состав автоматизированных тестов (41 тест)",
        ["Файл тестов", "Имя теста", "Назначение"],
        rows,
        col_widths=[3.5 * cm, 5.5 * cm, 8.0 * cm]))


def build(out_path: Path | str) -> Path:
    register_fonts()
    S = styles()
    story = []

    # Заголовок приложения по ГОСТ 7.32-2017 п. 6.17:
    # три центрированные строки без точки в конце — «ПРИЛОЖЕНИЕ А»,
    # статус «(справочное)», содержательный заголовок.
    title_style = ParagraphStyle(
        "AppTitleGost", parent=S["H1"],
        alignment=TA_CENTER, fontSize=14, leading=18,
        spaceBefore=0, spaceAfter=6,
    )
    status_style = ParagraphStyle(
        "AppStatus", parent=S["Body"],
        alignment=TA_CENTER, fontSize=12, leading=15,
        spaceBefore=0, spaceAfter=12,
    )
    subject_style = ParagraphStyle(
        "AppSubject", parent=S["H2"],
        alignment=TA_CENTER, fontSize=13, leading=17,
        spaceBefore=0, spaceAfter=14,
    )

    story.append(Paragraph("<b>ПРИЛОЖЕНИЕ А</b>", title_style))
    story.append(Paragraph("(справочное)", status_style))
    story.append(Paragraph(
        "<b>Листинги ключевых модулей, полная оценочная матрица "
        "и результаты тестирования</b>", subject_style))
    story.append(p(
        "В приложении приведены наиболее важные фрагменты исходного кода "
        "разрабатываемого программного инструмента drilling_mcdm, полная "
        "оценочная матрица 15 альтернатив × 8 критериев, использованная в "
        "вычислительном эксперименте, и сводный перечень автоматизированных "
        "тестов с указанием их назначения. Полный исходный код доступен в "
        "репозитории проекта."))

    _section_config(story)
    _section_k1(story)
    _section_fuzzy_topsis(story)
    _section_ahp(story)
    _section_k_matrix(story)
    _section_tests(story)

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=3.0 * cm, rightMargin=1.5 * cm,
        topMargin=2.0 * cm, bottomMargin=2.5 * cm,
        title="Приложение А",
        author="ВКР: многокритериальный выбор параметров бурения")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return Path(out_path)
