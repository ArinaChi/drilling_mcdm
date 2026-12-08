"""Оркестратор пайплайна многокритериального выбора режима бурения.

Запуск:  python -m drilling_mcdm.pipeline   (или python drilling_mcdm/pipeline.py)

Выходы в drilling_mcdm/out/:
    K_matrix.xlsx           — матрица 15×8 + лист с единицами и направлениями
    K_matrix.csv            — то же, в CSV
    ranking_fuzzy_topsis.xlsx — ранжирование 15 альтернатив + CC
    data_summary.txt        — статистика по CSV + калибровка + sanity
"""
from __future__ import annotations
import io
import sys
from pathlib import Path
import pandas as pd

# UTF-8 stdout — для эмодзи в путях на Windows
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

# Поддержка запуска как `python pipeline.py` (без -m) с корректным импортом пакета
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from drilling_mcdm import config as C
from drilling_mcdm.data.load import load_clean_csv, summarize
from drilling_mcdm.data.well_profile import aggregate
from drilling_mcdm.alternatives.generator import build as build_alts
from drilling_mcdm.criteria import (
    k1_rop, k2_cost, k3_bit_life, k4_risk, k5_stability,
    k6_completion, k7_ecology, k8_energy,
)
from drilling_mcdm.criteria.k1_rop import calibration_factor
from drilling_mcdm.mcdm.fuzzy_topsis import rank as fuzzy_topsis_rank
from drilling_mcdm.mcdm.ahp import rank as ahp_rank
from drilling_mcdm.mcdm.vikor import rank as vikor_rank
from drilling_mcdm.mcdm.electre import rank as electre_rank
from drilling_mcdm.mcdm.weights import ahp_weights, equal_weights
from drilling_mcdm.analysis.rank_compare import compare as rank_compare
from drilling_mcdm.analysis.sensitivity import (
    tornado_weights, monte_carlo, fuzzy_topsis_rank_fn,
)
from drilling_mcdm.analysis import figures as fig_mod
from drilling_mcdm.report.build_tech_pdf import build as build_tech_pdf
from drilling_mcdm.report.build_intro_pdf import build as build_intro_pdf
from drilling_mcdm.report.build_special_pdf import build as build_special_pdf
from drilling_mcdm.report.build_safety_pdf import build as build_safety_pdf
from drilling_mcdm.report.build_conclusion_pdf import build as build_conclusion_pdf
from drilling_mcdm.report.build_abstract_pdf import build as build_abstract_pdf
from drilling_mcdm.report.build_references_pdf import build as build_references_pdf
from drilling_mcdm.report.build_appendix_pdf import build as build_appendix_pdf
from drilling_mcdm.report.build_presentation_pdf import build as build_presentation_pdf
from drilling_mcdm.report.build_speech_pdf import build as build_speech_pdf
from drilling_mcdm.report.build_qa_pdf import build as build_qa_pdf
from drilling_mcdm.report.merge import merge_all


def compute_K_matrix(alts, profile):
    """Заполнить матрицу 15×8 значений критериев."""
    k1 = k1_rop.compute(alts, profile)
    k3 = k3_bit_life.compute(alts, profile, k1)
    k2 = k2_cost.compute(alts, profile, k1, k3)
    k4 = k4_risk.compute(alts, profile, k1)
    k5 = k5_stability.compute(alts, profile)
    k6 = k6_completion.compute(alts, profile)
    k7 = k7_ecology.compute(alts)
    k8 = k8_energy.compute(alts, profile, k1)
    return pd.DataFrame({
        "K1": k1, "K2": k2, "K3": k3, "K4": k4,
        "K5": k5, "K6": k6, "K7": k7, "K8": k8,
    })


def save_K_matrix(K: pd.DataFrame, alts: pd.DataFrame, out_dir: Path) -> None:
    """Сохранить матрицу решений в xlsx + csv."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # CSV — для git
    K_with_alts = alts.join(K)
    K_with_alts.to_csv(out_dir / "K_matrix.csv", encoding="utf-8-sig")

    # XLSX с двумя листами
    xlsx_path = out_dir / "K_matrix.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        K_with_alts.to_excel(writer, sheet_name="Decision matrix")
        meta = pd.DataFrame({
            "Direction": pd.Series(C.DIRECTIONS),
            "Unit":      pd.Series(C.UNITS),
            "Type":      pd.Series(C.CRITERION_TYPES),
        })
        meta.to_excel(writer, sheet_name="Criteria meta")


def save_rankings(
    rankings: dict[str, pd.DataFrame],
    alts: pd.DataFrame,
    out_dir: Path,
) -> None:
    """Сохранить все ранжирования: каждое — в отдельном файле + сводный xlsx."""
    out_dir.mkdir(parents=True, exist_ok=True)

    summary_cols: dict[str, pd.Series] = {}
    for name, rk in rankings.items():
        view = alts.join(rk.round(5)).sort_values("Rank")
        view.to_csv(out_dir / f"ranking_{name}.csv", encoding="utf-8-sig")
        view.to_excel(out_dir / f"ranking_{name}.xlsx")
        summary_cols[name] = rk["Rank"]

    # Сводный лист со всеми рангами
    summary = pd.DataFrame(summary_cols)
    summary["RankSum"] = summary.sum(axis=1)
    summary = alts[["BitType", "MudType", "WOB_kN", "RPM_rpm"]].join(summary)
    summary.to_excel(out_dir / "ranking_summary.xlsx")
    summary.to_csv(out_dir / "ranking_summary.csv", encoding="utf-8-sig")


def save_analysis_summary(cmp, torn, mc_stats, base_leader, out_dir: Path) -> None:
    """Текстовая сводка результатов анализа iter 4."""
    lines = []
    lines.append("=== АНАЛИЗ СОГЛАСОВАННОСТИ МЕТОДОВ ===\n")
    lines.append(f"Kendall W = {cmp.kendall_w:.4f}\n")
    lines.append(f"χ² = {cmp.chi2_w:.2f}, p-value = {cmp.p_value_w:.4g}\n")
    lines.append(f"Интерпретация: ")
    if cmp.kendall_w > 0.9:
        lines.append("очень сильная согласованность (W > 0.9).\n")
    elif cmp.kendall_w > 0.7:
        lines.append("сильная согласованность (W > 0.7).\n")
    elif cmp.kendall_w > 0.5:
        lines.append("умеренная согласованность.\n")
    else:
        lines.append("слабая согласованность — методы дают существенно разные ранги.\n")

    lines.append("\nПопарные коэффициенты Спирмена ρ:\n")
    methods = cmp.spearman.index.tolist()
    pairs = []
    for i, a in enumerate(methods):
        for j, b in enumerate(methods):
            if i < j:
                pairs.append((a, b, cmp.spearman.loc[a, b]))
    pairs.sort(key=lambda x: -x[2])
    for a, b, r in pairs:
        lines.append(f"  {a:8s} ↔ {b:8s}: ρ = {r:.3f}\n")

    lines.append("\n=== АНАЛИЗ ЧУВСТВИТЕЛЬНОСТИ ===\n")
    lines.append(f"Базовый метод: Fuzzy TOPSIS (AHP-веса)\n")
    lines.append(f"Базовый лидер: {base_leader}\n\n")
    lines.append("Tornado по весам (±20 %):\n")
    leader_changes = int(torn["leader_changes_at_minus"].sum()
                          + torn["leader_changes_at_plus"].sum())
    lines.append(f"  Всего смен лидера за 16 пертурбаций: {leader_changes}\n")
    if leader_changes == 0:
        lines.append(f"  Лидер {base_leader} устойчив к ±20 % изменениям любого веса.\n")
    else:
        critical = torn[torn[["leader_changes_at_minus", "leader_changes_at_plus"]]
                        .sum(axis=1) > 0]
        lines.append(f"  Критичные веса: {critical.index.tolist()}\n")

    lines.append("\nMonte-Carlo (1000 прогонов, σ = 5 %):\n")
    top5 = mc_stats.head(5)
    for code, row in top5.iterrows():
        lines.append(
            f"  {code}: rank_mean = {row['rank_mean']:.2f}, "
            f"p_top1 = {row['p_top1']:.3f}, p_top3 = {row['p_top3']:.3f}\n"
        )
    (out_dir / "analysis_summary.txt").write_text("".join(lines), encoding="utf-8")


def save_vikor_electre_diag(vikor_meta, electre_diag, out_dir: Path) -> None:
    """Сохранить диагностику VIKOR и ELECTRE: компромисс, ядро, c/d-матрицы."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = []
    lines.append("=== VIKOR — компромиссное ранжирование ===\n")
    lines.append(f"v = {vikor_meta.v} (стратегия большинства критериев)\n")
    lines.append(f"DQ = 1/(m-1) = {vikor_meta.DQ:.4f}\n")
    lines.append(f"C1 (acceptable advantage): "
                 f"{'ДА' if vikor_meta.acceptable_advantage else 'НЕТ'}\n")
    lines.append(f"C2 (acceptable stability): "
                 f"{'ДА' if vikor_meta.acceptable_stability else 'НЕТ'}\n")
    lines.append(f"Компромиссное множество: {vikor_meta.compromise_set}\n\n")

    lines.append("=== ELECTRE I — outranking ===\n")
    lines.append(f"c* = {electre_diag['c_star']}, "
                 f"d* = {electre_diag['d_star']}\n")
    lines.append(f"Размер ядра при заданных порогах: {electre_diag['kernel_size']}\n")
    lines.append(f"Ядро: {electre_diag['kernel']}\n")
    (out_dir / "vikor_electre_diag.txt").write_text("".join(lines), encoding="utf-8")

    # Матрицы согласия и несогласия — в xlsx
    with pd.ExcelWriter(out_dir / "electre_matrices.xlsx", engine="openpyxl") as w:
        electre_diag["concordance_matrix"].round(3).to_excel(w, sheet_name="Concordance")
        electre_diag["discordance_matrix"].round(3).to_excel(w, sheet_name="Discordance")


def save_weights(weights_dict: dict[str, pd.Series], ahp_meta: dict, out_dir: Path) -> None:
    """Сохранить веса всех вариантов + AHP-метаданные."""
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(weights_dict)
    df.to_excel(out_dir / "weights.xlsx")

    meta_path = out_dir / "ahp_meta.txt"
    with meta_path.open("w", encoding="utf-8") as f:
        f.write("=== AHP-ВЕСА И ПРОВЕРКА СОГЛАСОВАННОСТИ ===\n\n")
        f.write(f"λ_max = {ahp_meta['lambda_max']:.4f}\n")
        f.write(f"n      = 8\n")
        f.write(f"CI     = {ahp_meta['CI']:.4f}  (= (λ_max - n) / (n - 1))\n")
        f.write(f"RI(8)  = {ahp_meta['RI']:.4f}  (Saaty 1980)\n")
        f.write(f"CR     = {ahp_meta['CR']:.4f}  (= CI / RI)\n")
        f.write(f"Порог  = {C.SAATY_CR_THRESHOLD}\n")
        f.write(f"Согласовано: {'ДА' if ahp_meta['is_consistent'] else 'НЕТ'}\n")


def write_summary(summary, cal, K, rk, out_dir, w_ahp=None, ahp_res=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = []
    lines.append("=== СВОДКА ПО ЗАПУСКУ ПАЙПЛАЙНА ===\n")
    lines.append("Источник данных: ROP data .csv (выборка из Volve Field)\n")
    lines.append(f"\nСтатистика CSV после конверсии единиц:\n")
    for k, v in summary.items():
        lines.append(f"  {k}: {v}\n")
    lines.append(f"\nКалибровочный множитель B-Y для K1: {cal:.2f}\n")
    lines.append("  (модель калибрована к фактической медиане ROP в целевом интервале)\n")
    lines.append(f"\nДиапазоны рассчитанных критериев:\n")
    for col in K.columns:
        lines.append(
            f"  {col} ({C.UNITS[col]}, {C.DIRECTIONS[col]}): "
            f"min={K[col].min():.2f}, median={K[col].median():.2f}, max={K[col].max():.2f}\n"
        )
    if ahp_res is not None and w_ahp is not None:
        lines.append(f"\nAHP — проверка согласованности матрицы 8×8:\n")
        lines.append(f"  λ_max = {ahp_res.lambda_max:.4f}, CI = {ahp_res.CI:.4f}, "
                     f"CR = {ahp_res.CR:.4f} (порог {C.SAATY_CR_THRESHOLD})\n")
        lines.append(f"  Согласовано: {'ДА' if ahp_res.is_consistent else 'НЕТ'}\n")
        lines.append(f"\nAHP-веса критериев:\n")
        for k, v in w_ahp.items():
            lines.append(f"  {k}: {v:.4f}  ({v*100:.1f} %)\n")
    top3 = rk.sort_values("Rank").head(3)
    lines.append(f"\nТоп-3 альтернативы по Fuzzy TOPSIS (с AHP-весами):\n")
    for code, row in top3.iterrows():
        lines.append(f"  №{int(row['Rank'])} = {code}: CC = {row['CC']:.4f}\n")
    (out_dir / "data_summary.txt").write_text("".join(lines), encoding="utf-8")


def main():
    out_dir = C.OUT_DIR

    # 1. Данные
    df = load_clean_csv()
    profile = aggregate(df)
    summary = summarize(df)
    alts = build_alts()
    K = compute_K_matrix(alts, profile)

    # 2. Веса
    w_equal = equal_weights(K.columns)
    ahp_res = ahp_weights(C.AHP_MATRIX, crits=C.CRITERION_ORDER)
    w_ahp = ahp_res.weights

    # 3. Пять ранкингов
    rk_ft_eq  = fuzzy_topsis_rank(K, weights=w_equal)
    rk_ft_ahp = fuzzy_topsis_rank(K, weights=w_ahp)
    rk_ahp    = ahp_rank(K, weights=w_ahp)
    rk_vikor, vikor_meta   = vikor_rank(K, weights=w_ahp)
    rk_electre, electre_diag = electre_rank(K, weights=w_ahp)

    # 4. Сохранение
    save_K_matrix(K, alts, out_dir)
    save_rankings({
        "fuzzy_topsis_equal":   rk_ft_eq,
        "fuzzy_topsis_ahp":     rk_ft_ahp,
        "ahp":                  rk_ahp,
        "vikor":                rk_vikor,
        "electre_i":            rk_electre,
    }, alts, out_dir)
    save_vikor_electre_diag(vikor_meta, electre_diag, out_dir)

    # 5. Анализ согласованности методов
    rankings_dict = {
        "FT-eq": rk_ft_eq, "FT-AHP": rk_ft_ahp, "AHP": rk_ahp,
        "VIKOR": rk_vikor, "ELECTRE": rk_electre,
    }
    cmp = rank_compare(rankings_dict)
    cmp_path = out_dir / "rank_compare.xlsx"
    with pd.ExcelWriter(cmp_path, engine="openpyxl") as w:
        cmp.spearman.round(4).to_excel(w, sheet_name="Spearman")
        cmp.kendall_tau.round(4).to_excel(w, sheet_name="Kendall_tau")
        cmp.top3_agreement.round(3).to_excel(w, sheet_name="Top3_agreement")
        cmp.top5_agreement.round(3).to_excel(w, sheet_name="Top5_agreement")
        pd.DataFrame({
            "Kendall_W":  [cmp.kendall_w],
            "Chi2":       [cmp.chi2_w],
            "p_value":    [cmp.p_value_w],
        }).to_excel(w, sheet_name="Kendall_W", index=False)

    # 6. Анализ чувствительности (Fuzzy TOPSIS с AHP-весами как основной метод)
    torn = tornado_weights(K, w_ahp, fuzzy_topsis_rank_fn, delta=0.20)
    torn.to_excel(out_dir / "sensitivity_tornado.xlsx")
    mc_stats = monte_carlo(K, w_ahp, fuzzy_topsis_rank_fn,
                           n_iter=1000, sigma=0.05, seed=42)
    mc_stats.to_excel(out_dir / "sensitivity_monte_carlo.xlsx")

    # 7. Графики
    fig_mod.fig_ranks_bars(rankings_dict, alts, top_k=8,
                           out_path=out_dir / "fig_ranks_bars.png")
    fig_mod.fig_spearman_heatmap(cmp.spearman,
                                 out_path=out_dir / "fig_spearman.png")
    base_leader = rk_ft_ahp["Rank"].idxmin()
    fig_mod.fig_weight_tornado(torn, base_leader=base_leader,
                                out_path=out_dir / "fig_tornado.png")
    fig_mod.fig_mc_boxplot(mc_stats, top_k=8,
                            out_path=out_dir / "fig_mc.png")

    # Сохраняем сводку анализа
    save_analysis_summary(cmp, torn, mc_stats, base_leader, out_dir)

    # 8. PDF технологической главы
    tech_pdf_path = (
        C.ROOT / "Технологический_раздел.pdf"
    )
    build_tech_pdf(
        tech_pdf_path,
        profile=profile,
        profile_summary=summary,
        alts=alts,
        K=K,
        w_eq=w_equal,
        w_ahp=w_ahp,
        ahp_meta={
            "lambda_max": ahp_res.lambda_max,
            "CI": ahp_res.CI,
            "CR": ahp_res.CR,
        },
        rk_ft_eq=rk_ft_eq,
        rk_ft_ahp=rk_ft_ahp,
        rk_ahp=rk_ahp,
        rk_vikor=rk_vikor,
        rk_electre=rk_electre,
        vikor_meta=vikor_meta,
        electre_diag=electre_diag,
        cmp=cmp,
        torn=torn,
        mc_stats=mc_stats,
        base_leader=base_leader,
        figures_dir=out_dir,
    )
    print(f"\nPDF технологической главы: {tech_pdf_path}")

    # Введение и Специальный раздел (не зависят от прогона анализа)
    intro_pdf_path = C.ROOT / "Введение.pdf"
    build_intro_pdf(intro_pdf_path)
    print(f"PDF введения: {intro_pdf_path}")

    special_pdf_path = C.ROOT / "Специальный_раздел.pdf"
    build_special_pdf(special_pdf_path)
    print(f"PDF специального раздела: {special_pdf_path}")

    safety_pdf_path = C.ROOT / "Безопасность_и_экология.pdf"
    build_safety_pdf(safety_pdf_path)
    print(f"PDF БЖД и ООС: {safety_pdf_path}")

    conclusion_pdf_path = C.ROOT / "Заключение.pdf"
    build_conclusion_pdf(conclusion_pdf_path)
    print(f"PDF заключения: {conclusion_pdf_path}")

    abstract_pdf_path = C.ROOT / "Аннотация.pdf"
    build_abstract_pdf(abstract_pdf_path)
    print(f"PDF аннотации: {abstract_pdf_path}")

    references_pdf_path = C.ROOT / "Список_литературы.pdf"
    build_references_pdf(references_pdf_path)
    print(f"PDF списка литературы: {references_pdf_path}")

    appendix_pdf_path = C.ROOT / "Приложение_1.pdf"
    build_appendix_pdf(appendix_pdf_path)
    print(f"PDF приложения 1: {appendix_pdf_path}")

    # Сборка единого PDF диссертации
    final_pdf_path = C.ROOT / "Магистерская_диссертация.pdf"
    merge_all(C.ROOT, final_pdf_path)
    print(f"\n=== Единый PDF диссертации: {final_pdf_path} ===")

    # Комплект защиты (презентация, доклад, Q&A)
    build_presentation_pdf(C.ROOT / "Презентация_защиты.pdf")
    build_speech_pdf(C.ROOT / "Доклад_защиты.pdf")
    build_qa_pdf(C.ROOT / "Защита_QA.pdf")
    print(f"=== Комплект защиты: Презентация_защиты.pdf, "
          f"Доклад_защиты.pdf, Защита_QA.pdf ===")

    save_weights(
        {"equal": w_equal, "ahp": w_ahp},
        {
            "lambda_max": ahp_res.lambda_max,
            "CI": ahp_res.CI,
            "CR": ahp_res.CR,
            "RI": C.SAATY_RI[8],
            "is_consistent": ahp_res.is_consistent,
        },
        out_dir,
    )
    cal = calibration_factor(profile)
    write_summary(summary, cal, K, rk_ft_ahp, out_dir, w_ahp=w_ahp, ahp_res=ahp_res)

    # 5. Сводка в stdout
    print("=== Pipeline completed ===")
    print(f"Output directory: {out_dir}")
    print(f"\nAHP CR = {ahp_res.CR:.4f} (порог {C.SAATY_CR_THRESHOLD}) — "
          f"{'ОК' if ahp_res.is_consistent else 'ОШИБКА'}")
    print(f"AHP веса: " + ", ".join(f"{k}={v:.3f}" for k, v in w_ahp.items()))

    def show_top(name, rk, score_col):
        top = rk.sort_values("Rank").head(5)
        view = alts.loc[top.index].join(top)
        view["Rank"] = view["Rank"].astype(int)
        print(f"\nTop-5 — {name}:")
        print(view[["BitType", "MudType", "WOB_kN", "RPM_rpm", score_col, "Rank"]].to_string())

    show_top("Fuzzy TOPSIS (equal weights)", rk_ft_eq, "CC")
    show_top("Fuzzy TOPSIS (AHP weights)",   rk_ft_ahp, "CC")
    show_top("AHP (with AHP weights)",       rk_ahp, "Score")
    show_top("VIKOR (AHP weights, v=0.5)",   rk_vikor, "Q")
    show_top("ELECTRE I (AHP weights)",      rk_electre, "NetScore")
    print(f"\nVIKOR compromise set: {vikor_meta.compromise_set}")
    print(f"ELECTRE I kernel: {electre_diag['kernel']}")
    print(f"\n=== Анализ согласованности ===")
    print(f"Kendall W = {cmp.kendall_w:.4f} (p-value = {cmp.p_value_w:.2e})")
    print(f"Ср. попарный Spearman ρ = "
          f"{(cmp.spearman.sum().sum() - len(cmp.spearman)) / (len(cmp.spearman)**2 - len(cmp.spearman)):.3f}")
    print(f"\n=== Чувствительность (FT-AHP, базовый лидер {base_leader}) ===")
    print(f"Tornado: {int(torn['leader_changes_at_minus'].sum() + torn['leader_changes_at_plus'].sum())} смен лидера из 16 пертурбаций")
    print(f"Monte-Carlo top-1 устойчивость: "
          f"{mc_stats.head(3)[['p_top1','p_top3']].round(3).to_string()}")


if __name__ == "__main__":
    main()
