"""Streamlit GUI для программного инструмента drilling_mcdm.

Запуск:
    streamlit run drilling_mcdm/app.py

Возможности интерфейса:
  • Загрузка собственного CSV или использование данных Volve;
  • Настройка весов критериев (равные / AHP-конфиг / ручной режим);
  • Генерация альтернативных режимов и расчёт критериев K1–K8;
  • Применение четырёх методов ММПР (Fuzzy TOPSIS, AHP, VIKOR, ELECTRE I);
  • Анализ устойчивости (Tornado по весам + Monte-Carlo по данным);
  • Сравнение методов (Kendall W, Spearman);
  • Скачивание матрицы и ранжирований в XLSX.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go

# Поддержка запуска отдельно от пайплайна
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


# =============================================================================
# Конфигурация страницы
# =============================================================================
st.set_page_config(
    page_title="drilling_mcdm — выбор режима бурения",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Лёгкая косметика
st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 1.6rem; }
    .small-note { color: #666; font-size: 0.85rem; }
    .header-block {
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
        color: white; padding: 1rem 1.5rem; border-radius: 8px; margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# Заголовок
# =============================================================================
st.markdown("""
<div class="header-block">
    <h1 style="margin:0">⛏️ drilling_mcdm</h1>
    <p style="margin:0.3rem 0 0 0; opacity:0.9">
    Многокритериальный выбор параметров бурения вертикальных скважин<br>
    <small>Магистерская диссертация · СПбГИ · 2026 · СИСТ-24</small>
    </p>
</div>
""", unsafe_allow_html=True)


# =============================================================================
# Вспомогательные функции
# =============================================================================
def compute_K_matrix(alts: pd.DataFrame, profile) -> pd.DataFrame:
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


def compute_drill_time(K: pd.DataFrame, profile) -> pd.DataFrame:
    """Расчёт производных временны́х метрик для каждой альтернативы.

    Возвращает DataFrame со столбцами:
        t_mech_h    — чистое механическое бурение интервала, ч
        t_СПО_h     — спуско-подъёмные операции (формула из config), ч
        t_total_h   — суммарное время с учётом СПО (без учёта смены долота),
                       ч
        t_total_d   — то же в сутках
    """
    L = float(C.SECTION_LENGTH_M)
    # Среднее глубинa точки интервала для расчёта СПО
    depth_mid = float(profile.depth_mid_m)
    t_spo_per_trip = 8.0 + 2.0 * depth_mid / 1000.0  # ч, из config-логики K2
    t_mech = L / K["K1"]
    # Количество смен долота = max(1, ceil(L / bit_life))
    bit_changes = np.maximum(1, np.ceil(L / K["K3"].clip(lower=1.0)))
    t_total = t_mech + bit_changes * t_spo_per_trip
    return pd.DataFrame({
        "t_mech_h": t_mech,
        "t_СПО_h": bit_changes * t_spo_per_trip,
        "t_total_h": t_total,
        "t_total_d": t_total / 24.0,
        "bit_changes": bit_changes.astype(int),
    }, index=K.index)


def compute_factual_K(profile) -> tuple[pd.Series, pd.Series, dict]:
    """Расчёт K1–K8 для «фактического» режима Volve.

    Фактический режим = медианные WOB и RPM из CSV + PDC + WBM
    (типовое сочетание базового бурения вертикальной секции).

    Возвращает (alt_row, K_row, meta), где alt_row и K_row — Series
    с параметрами и значениями критериев соответственно, meta — словарь
    с дополнительными данными (время бурения, и т. п.).
    """
    factual_alt = pd.DataFrame({
        "BitType": ["PDC"],
        "MudType": ["WBM"],
        "WOB_kN": [float(profile.wob_p50_kN)],
        "RPM_rpm": [float(profile.rpm_p50)],
    }, index=["FACT"])

    k1 = k1_rop.compute(factual_alt, profile)
    k3 = k3_bit_life.compute(factual_alt, profile, k1)
    k2 = k2_cost.compute(factual_alt, profile, k1, k3)
    k4 = k4_risk.compute(factual_alt, profile, k1)
    k5 = k5_stability.compute(factual_alt, profile)
    k6 = k6_completion.compute(factual_alt, profile)
    k7 = k7_ecology.compute(factual_alt)
    k8 = k8_energy.compute(factual_alt, profile, k1)

    K_fact = pd.Series({
        "K1": float(k1.iloc[0]), "K2": float(k2.iloc[0]),
        "K3": float(k3.iloc[0]), "K4": float(k4.iloc[0]),
        "K5": float(k5.iloc[0]), "K6": float(k6.iloc[0]),
        "K7": float(k7.iloc[0]), "K8": float(k8.iloc[0]),
    })
    t_mech = C.SECTION_LENGTH_M / K_fact["K1"]
    meta = {"t_mech_h": float(t_mech),
            "t_mech_d": float(t_mech / 24.0)}
    return factual_alt.iloc[0], K_fact, meta


def to_excel_bytes(df: pd.DataFrame, sheet: str = "Sheet1") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, sheet_name=sheet)
    return buf.getvalue()


def to_excel_multi(sheets: dict[str, pd.DataFrame]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name[:30])
    return buf.getvalue()


# =============================================================================
# Sidebar — конфигурация
# =============================================================================
with st.sidebar:
    st.header("⚙️ Настройки")

    # --- Источник данных ---
    st.subheader("1. Источник данных")
    data_source = st.radio(
        "Откуда брать промысловые данные:",
        ["Volve (по умолчанию)", "Загрузить свой CSV"],
        key="data_source",
    )

    uploaded_csv = None
    if data_source == "Загрузить свой CSV":
        uploaded_csv = st.file_uploader(
            "CSV с параметрами бурения",
            type=["csv"],
            help="Требуемые столбцы: WOB, SURF_RPM, ROP_AVG, PHIF, VSH, SW, KLOGH, MD",
        )

    st.markdown("---")

    # --- Целевой интервал ---
    st.subheader("2. Целевой интервал")
    depth_from = st.number_input(
        "Глубина от, м",
        value=float(C.TARGET_DEPTH_FROM_M),
        min_value=100.0, max_value=10000.0, step=100.0,
    )
    depth_to = st.number_input(
        "Глубина до, м",
        value=float(C.TARGET_DEPTH_TO_M),
        min_value=200.0, max_value=10000.0, step=100.0,
    )

    st.markdown("---")

    # --- Веса критериев ---
    st.subheader("3. Веса критериев")
    weight_mode = st.radio(
        "Метод получения весов:",
        ["AHP (из config.py)", "Равные", "Ручной (слайдеры)"],
        key="weight_mode",
    )

    custom_weights = None
    if weight_mode == "Ручной (слайдеры)":
        st.markdown("Доли весов (автоматически нормируются на сумму 1):")
        crit_labels = {
            "K1": "K1 — ROP (механ. скорость)",
            "K2": "K2 — CPM (стоимость м)",
            "K3": "K3 — Стойкость долота",
            "K4": "K4 — Риск осложнений",
            "K5": "K5 — Устойчивость ствола",
            "K6": "K6 — Качество вскрытия",
            "K7": "K7 — Экологичность",
            "K8": "K8 — Энергоёмкость",
        }
        custom_weights = []
        defaults = [0.21, 0.14, 0.08, 0.15, 0.10, 0.07, 0.15, 0.10]
        for k, default in zip(crit_labels, defaults):
            w = st.slider(crit_labels[k], 0.0, 1.0, default, step=0.01,
                          key=f"w_{k}")
            custom_weights.append(w)
        s = sum(custom_weights)
        if s > 0:
            custom_weights = [w / s for w in custom_weights]
        st.caption(f"Сумма до нормирования: {s:.3f}")

    st.markdown("---")

    # --- Анализ устойчивости ---
    st.subheader("4. Анализ устойчивости")
    do_sensitivity = st.checkbox("Tornado по весам (±20%)", value=True)
    do_monte_carlo = st.checkbox("Monte-Carlo по данным (σ=5%)", value=True)
    mc_iters = st.number_input("Итераций Monte-Carlo", value=1000, min_value=100,
                                max_value=10_000, step=100,
                                disabled=not do_monte_carlo)

    st.markdown("---")
    run_button = st.button("🚀 Запустить расчёт", type="primary",
                            use_container_width=True)


# =============================================================================
# Основная зона: вкладки
# =============================================================================
if not run_button and "ran_once" not in st.session_state:
    # Стартовая страница
    st.info(
        "👈 Настройте параметры слева и нажмите **«Запустить расчёт»**. "
        "По умолчанию используются данные месторождения Volve (Equinor, "
        "Северное море) с интервалом 3 500–3 800 м."
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Альтернатив", "15")
        st.caption("PDC + Tricone × WOB 60/120/180 × RPM 90/120/150")
    with col2:
        st.metric("Критериев", "8")
        st.caption("K1…K8: ROP, CPM, ресурс, риск, устойчивость, …")
    with col3:
        st.metric("Методов ММПР", "4")
        st.caption("Fuzzy TOPSIS · AHP · VIKOR · ELECTRE I")

    st.markdown("---")
    st.markdown("""
    **Что делает программа:**

    1. Загружает CSV с фактическими параметрами бурения (по умолчанию — Volve).
    2. Калибрует физическую модель Bourgoyne–Young по медиане ROP на интервале.
    3. Генерирует 15 альтернативных режимов (комбинации WOB, RPM, тип долота, тип раствора).
    4. Считает 8 критериев K1–K8 для каждой альтернативы:
       - K1 — механическая скорость бурения (B-Y);
       - K2 — стоимость метра проходки (CPM);
       - K3 — стойкость долота (IADC);
       - K4 — вероятность осложнений (балльно-композитный);
       - K5 — устойчивость ствола (Мор–Кулон);
       - K6 — качество вскрытия пласта (скин Хокинса);
       - K7 — экологичность бурового раствора (OSPAR);
       - K8 — энергоёмкость процесса (Teale MSE).
    5. Применяет 4 метода ММПР с весами AHP / равными / пользовательскими.
    6. Оценивает устойчивость рекомендации (Tornado, Monte-Carlo).
    7. Выдаёт ранжирования и единого лидера.
    """)
    st.stop()

# Помечаем, что расчёт уже был запущен (чтобы при повторных нажатиях UI не сбрасывался)
st.session_state["ran_once"] = True

# =============================================================================
# 1) Загрузка и обработка данных
# =============================================================================
with st.spinner("Загрузка данных..."):
    if uploaded_csv is not None:
        df = load_clean_csv(uploaded_csv)
    else:
        df = load_clean_csv(C.CSV_PATH)
    profile = aggregate(df, depth_from=depth_from, depth_to=depth_to)
    profile_summary = summarize(df)
    cal = calibration_factor(profile)

# =============================================================================
# 2) Альтернативы + матрица K
# =============================================================================
with st.spinner("Генерация альтернатив и расчёт критериев..."):
    alts = build_alts()
    K = compute_K_matrix(alts, profile)
    T = compute_drill_time(K, profile)              # время бурения
    fact_alt, fact_K, fact_meta = compute_factual_K(profile)  # фактический режим

# =============================================================================
# 3) Веса
# =============================================================================
if weight_mode == "AHP (из config.py)":
    ahp_res = ahp_weights(C.AHP_MATRIX, crits=C.CRITERION_ORDER)
    w_used = ahp_res.weights
    ahp_meta = ahp_res
elif weight_mode == "Равные":
    w_used = equal_weights(K.columns)
    ahp_meta = None
else:
    w_used = pd.Series(custom_weights, index=K.columns)
    ahp_meta = None

# =============================================================================
# 4) Ранжирование
# =============================================================================
with st.spinner("Применение методов ММПР..."):
    rk_ft_eq = fuzzy_topsis_rank(K, weights=equal_weights(K.columns))
    rk_ft_ahp = fuzzy_topsis_rank(K, weights=w_used)
    rk_ahp = ahp_rank(K, weights=w_used)
    rk_vikor, vikor_meta = vikor_rank(K, weights=w_used)
    rk_electre, electre_diag = electre_rank(K, weights=w_used)

# =============================================================================
# Tabs — результаты
# =============================================================================
tab_data, tab_K, tab_rank, tab_sens, tab_compare, tab_reco, tab_download = st.tabs([
    "📊 Данные", "🧮 Матрица K", "🏆 Ранжирования",
    "📈 Устойчивость", "🔬 Факт vs Рекомендация",
    "✅ Рекомендация", "💾 Скачать",
])


# ─────────── Вкладка: Данные ───────────
with tab_data:
    st.subheader("Исходные данные")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Всего записей", f"{len(df)}")
    col2.metric("ROP медиана", f"{profile_summary['rop_mph_median']:.1f} м/ч")
    col3.metric("WOB медиана", f"{profile_summary['wob_kN_median']:.1f} кН")
    col4.metric("RPM медиана", f"{int(profile_summary['rpm_median'])} об/мин")

    st.markdown("**Калибровочный коэффициент B–Y:** "
                f"`k_cal = {cal:.4f}`")

    st.markdown("---")
    st.markdown("**Профиль целевого интервала**")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("VSH", f"{profile.vsh_mean:.2f}")
    col2.metric("PHIF", f"{profile.phif_mean:.2f}")
    col3.metric("SW", f"{profile.sw_mean:.2f}")
    col4.metric("KLOGH", f"{profile.klogh_mean_mD:.3f} мД")

    with st.expander("📋 Превью CSV (первые 20 строк)"):
        st.dataframe(df.head(20), use_container_width=True)

    # График распределения ROP
    st.markdown("---")
    st.markdown("**Распределение ROP в исходных данных**")
    fig_rop = px.histogram(df, x="ROP_AVG", nbins=40,
                            labels={"ROP_AVG": "ROP, м/с (исходные данные)"},
                            title=None)
    fig_rop.update_layout(height=350, showlegend=False)
    st.plotly_chart(fig_rop, use_container_width=True)


# ─────────── Вкладка: Матрица K ───────────
with tab_K:
    st.subheader("Оценочная матрица K (15 альтернатив × 8 критериев)")

    # Объединяем альтернативы и критерии + добавляем производное время
    K_with_alts = alts.join(K).join(T[["t_mech_h", "t_total_h"]])
    K_with_alts = K_with_alts.rename(columns={
        "t_mech_h": "Время бурения, ч",
        "t_total_h": "Полное время, ч",
    })

    st.dataframe(K_with_alts.style.format({
        "K1": "{:.1f}", "K2": "{:.0f}", "K3": "{:.0f}", "K4": "{:.2f}",
        "K5": "{:.2f}", "K6": "{:.2f}", "K7": "{:.2f}", "K8": "{:.0f}",
        "Время бурения, ч": "{:.1f}", "Полное время, ч": "{:.1f}",
    }).background_gradient(subset=["K1", "K3", "K5", "K6", "K7"],
                            cmap="Greens")
       .background_gradient(subset=["K2", "K4", "K8",
                                     "Время бурения, ч", "Полное время, ч"],
                             cmap="Reds_r"),
       use_container_width=True, height=600)

    with st.expander("ℹ️ Что означают цвета"):
        st.markdown(
            "- 🟢 **Зелёный** — критерии max (K1, K3, K5, K6, K7): чем больше, тем лучше.  \n"
            "- 🔴 **Красный** — критерии min (K2, K4, K8): чем меньше, тем лучше."
        )

    st.markdown("---")
    st.markdown("**Веса критериев (текущая конфигурация)**")
    w_df = pd.DataFrame({
        "Критерий": [f"K{i+1}" for i in range(8)],
        "Описание": ["ROP", "CPM", "Стойкость долота", "Риск осложнений",
                      "Устойчивость", "Качество вскрытия",
                      "Экологичность", "Энергоёмкость"],
        "Вес": w_used,
        "Направление": list(C.DIRECTIONS.values()),
    })
    col1, col2 = st.columns([2, 3])
    with col1:
        st.dataframe(w_df.style.format({"Вес": "{:.3f}"}),
                      use_container_width=True, hide_index=True)
    with col2:
        fig_w = px.bar(w_df, x="Критерий", y="Вес", color="Вес",
                        color_continuous_scale="Blues")
        fig_w.update_layout(height=400)
        st.plotly_chart(fig_w, use_container_width=True)

    if ahp_meta is not None:
        col1, col2, col3 = st.columns(3)
        col1.metric("CR (AHP)", f"{ahp_meta.CR:.4f}",
                     delta="≤ 0,10" if ahp_meta.CR <= 0.10 else "> 0,10")
        col2.metric("CI", f"{ahp_meta.CI:.4f}")
        col3.metric("λ_max", f"{ahp_meta.lambda_max:.4f}")


# ─────────── Вкладка: Ранжирования ───────────
with tab_rank:
    st.subheader("Ранжирования по 4 методам ММПР")

    def top_n(df: pd.DataFrame, n=5):
        return df.sort_values("Rank").head(n)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Fuzzy TOPSIS (AHP-веса)**")
        st.dataframe(top_n(rk_ft_ahp), use_container_width=True,
                     hide_index=False)
    with col2:
        st.markdown("**AHP**")
        st.dataframe(top_n(rk_ahp), use_container_width=True, hide_index=False)

    col3, col4 = st.columns(2)
    with col3:
        st.markdown("**VIKOR** (компромиссный)")
        st.dataframe(top_n(rk_vikor), use_container_width=True, hide_index=False)
        if vikor_meta is not None and hasattr(vikor_meta, "compromise_set"):
            st.caption(f"Компромиссное множество: {list(vikor_meta.compromise_set)}")
    with col4:
        st.markdown("**ELECTRE I** (outranking)")
        st.dataframe(top_n(rk_electre), use_container_width=True, hide_index=False)
        if electre_diag and "kernel" in electre_diag:
            st.caption(f"Ядро outranking: {list(electre_diag['kernel'])}")

    # Сводное сравнение
    st.markdown("---")
    st.subheader("Сравнение ранжирований")

    rankings_dict = {
        "FT (равные)":  rk_ft_eq,
        "FT (AHP)":     rk_ft_ahp,
        "AHP":          rk_ahp,
        "VIKOR":        rk_vikor,
        "ELECTRE I":    rk_electre,
    }
    cmp_df = pd.DataFrame({n: r["Rank"] for n, r in rankings_dict.items()})
    cmp = rank_compare(rankings_dict)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Сводная таблица рангов**")
        st.dataframe(cmp_df.sort_values("FT (AHP)"),
                     use_container_width=True, height=500)
    with col2:
        st.metric("Kendall W", f"{cmp.kendall_w:.4f}",
                  delta="высокая согласованность"
                        if cmp.kendall_w >= 0.7 else "недостаточная")
        st.metric("p-value", f"{cmp.p_value_w:.2e}")
        # Среднее по off-diagonal Spearman
        sp_off = cmp.spearman.where(~np.eye(len(cmp.spearman), dtype=bool))
        mean_sp = float(np.nanmean(sp_off.values))
        st.metric("Средний Spearman ρ", f"{mean_sp:.4f}")

        fig_sp = px.imshow(cmp.spearman.values, text_auto=".2f", aspect="auto",
                            color_continuous_scale="RdYlGn",
                            range_color=[-1, 1],
                            x=cmp.spearman.columns,
                            y=cmp.spearman.index)
        fig_sp.update_layout(height=350, title="Spearman ρ попарно")
        st.plotly_chart(fig_sp, use_container_width=True)


# ─────────── Вкладка: Устойчивость ───────────
with tab_sens:
    st.subheader("Анализ устойчивости результата")

    if do_sensitivity:
        st.markdown("**Tornado-анализ: чувствительность к весам (±20%)**")
        torn = tornado_weights(K, w_used, fuzzy_topsis_rank_fn, delta=0.20)
        torn_changes = int(torn["leader_changes_at_minus"].sum()
                            + torn["leader_changes_at_plus"].sum())
        col1, col2 = st.columns([1, 3])
        with col1:
            st.metric("Смен лидера", f"{torn_changes} / {2 * len(torn)}",
                      delta="устойчиво" if torn_changes <= 2 else "чувствительно")
        with col2:
            st.dataframe(torn, use_container_width=True, height=400)
    else:
        st.info("Tornado-анализ отключён в настройках.")

    st.markdown("---")
    if do_monte_carlo:
        st.markdown(f"**Monte-Carlo: робастность при шуме данных σ=5% "
                    f"({mc_iters} итераций)**")
        mc_stats = monte_carlo(K, weights=w_used, rank_fn=fuzzy_topsis_rank_fn,
                                n_iter=int(mc_iters), sigma=0.05, seed=42)

        col1, col2 = st.columns([1, 2])
        with col1:
            base_leader = rk_ft_ahp["Rank"].idxmin()
            p_top1 = mc_stats.loc[base_leader, "p_top1"]
            st.metric("Базовый лидер", base_leader)
            st.metric("Вероятность top-1", f"{p_top1:.1%}",
                      delta="устойчивый" if p_top1 >= 0.7 else "уязвимый")

        with col2:
            mc_top = mc_stats.head(8)
            fig_mc = go.Figure()
            fig_mc.add_trace(go.Bar(name="P(top-1)", x=mc_top.index,
                                     y=mc_top["p_top1"], marker_color="#3b82f6"))
            fig_mc.add_trace(go.Bar(name="P(top-3)", x=mc_top.index,
                                     y=mc_top["p_top3"], marker_color="#93c5fd"))
            fig_mc.update_layout(barmode="group", height=350,
                                  yaxis_title="Вероятность",
                                  title="Распределение лидерства по Monte-Carlo")
            st.plotly_chart(fig_mc, use_container_width=True)

        st.dataframe(mc_stats.head(10), use_container_width=True)
    else:
        st.info("Monte-Carlo отключён в настройках.")


# ─────────── Вкладка: Факт vs Рекомендация ───────────
with tab_compare:
    st.subheader("🔬 Сравнение фактического режима Volve и рекомендованного")

    base_leader = rk_ft_ahp["Rank"].idxmin()
    reco_alt = alts.loc[base_leader]
    reco_K = K.loc[base_leader]
    reco_T = T.loc[base_leader]

    # Шапка: режимные параметры
    st.markdown("**Параметры режима**")
    params_df = pd.DataFrame({
        "Параметр": ["Тип долота", "Тип раствора", "WOB, кН", "RPM, об/мин"],
        "Фактический (медиана Volve)": [
            fact_alt["BitType"], fact_alt["MudType"],
            f"{fact_alt['WOB_kN']:.1f}", f"{fact_alt['RPM_rpm']:.0f}",
        ],
        f"Рекомендованный ({base_leader})": [
            reco_alt["BitType"], reco_alt["MudType"],
            f"{reco_alt['WOB_kN']:.0f}", f"{reco_alt['RPM_rpm']:.0f}",
        ],
    })
    st.dataframe(params_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("**Сравнение критериев K1–K8 и времени бурения**")

    # Признак направления критериев: max → улучшение положительное; min → улучшение отрицательное
    direction = C.DIRECTIONS
    units = C.UNITS
    rows = []
    for k in ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]:
        fact_v = float(fact_K[k])
        reco_v = float(reco_K[k])
        delta = reco_v - fact_v
        pct = (delta / abs(fact_v) * 100) if fact_v != 0 else 0
        # Положительный эффект:
        if direction[k] == "max":
            improved = delta > 0
        else:
            improved = delta < 0
        verdict = "✅ улучшение" if improved else ("⚠ ухудшение" if delta != 0 else "—")
        rows.append({
            "Критерий": k,
            "Ед.": units[k],
            "Напр.": direction[k],
            "Факт.": fact_v,
            "Реком.": reco_v,
            "Δ": delta,
            "Δ, %": pct,
            "Эффект": verdict,
        })

    # Добавляем строку «Время бурения интервала»
    fact_t = fact_meta["t_mech_h"]
    reco_t = float(reco_T["t_mech_h"])
    dt = reco_t - fact_t
    dt_pct = (dt / fact_t * 100) if fact_t else 0
    rows.append({
        "Критерий": "t_burning",
        "Ед.": "ч",
        "Напр.": "min",
        "Факт.": fact_t,
        "Реком.": reco_t,
        "Δ": dt,
        "Δ, %": dt_pct,
        "Эффект": "✅ улучшение" if dt < 0 else ("⚠ ухудшение" if dt > 0 else "—"),
    })

    cmp_table = pd.DataFrame(rows)
    st.dataframe(
        cmp_table.style.format({
            "Факт.": "{:.2f}", "Реком.": "{:.2f}",
            "Δ": "{:+.2f}", "Δ, %": "{:+.1f}",
        }),
        use_container_width=True, hide_index=True, height=380,
    )

    # Сводка с ключевыми цифрами
    st.markdown("---")
    st.markdown("**Сводка — основной экономический эффект**")
    col1, col2, col3, col4 = st.columns(4)
    cpm_delta = reco_K["K2"] - fact_K["K2"]
    cpm_delta_pct = cpm_delta / fact_K["K2"] * 100 if fact_K["K2"] else 0
    col1.metric("ROP",
                 f"{reco_K['K1']:.1f} м/ч",
                 delta=f"{reco_K['K1'] - fact_K['K1']:+.1f} м/ч")
    col2.metric("CPM",
                 f"{reco_K['K2']:.0f} ₽/м",
                 delta=f"{cpm_delta_pct:+.1f}%",
                 delta_color="inverse")
    col3.metric("Время бурения",
                 f"{reco_t:.1f} ч",
                 delta=f"{dt:+.1f} ч",
                 delta_color="inverse")
    col4.metric("Стойкость долота",
                 f"{reco_K['K3']:.0f} м",
                 delta=f"{reco_K['K3'] - fact_K['K3']:+.0f} м")

    # Экономия на интервал
    st.markdown("---")
    saved_time_h = fact_t - reco_t
    rig_cost_per_h = float(C.C_RIG_RUB_PER_HOUR)
    saved_money = saved_time_h * rig_cost_per_h
    cpm_savings = -cpm_delta * float(C.SECTION_LENGTH_M)
    total_savings = saved_money + cpm_savings

    st.markdown(f"""
    **Экономия на одном целевом интервале**
    ({int(C.TARGET_DEPTH_FROM_M)}–{int(C.TARGET_DEPTH_TO_M)} м, длина
    {int(C.SECTION_LENGTH_M)} м):

    - Сокращение времени бурения: **{saved_time_h:+.1f} ч**
      → при ставке станка {rig_cost_per_h:,.0f} ₽/ч это
      **{saved_money:+,.0f} ₽** на одну скважину.
    - Снижение CPM: **{-cpm_delta:+,.0f} ₽/м**
      × {int(C.SECTION_LENGTH_M)} м = **{cpm_savings:+,.0f} ₽**.
    - **Совокупная оценка экономии — {total_savings:+,.0f} ₽** на скважину.

    *(значения с «+» — экономия в пользу рекомендованного режима;
    с «−» — наоборот, фактический режим оказывается лучше).*
    """.replace(",", " "))


# ─────────── Вкладка: Рекомендация ───────────
with tab_reco:
    st.subheader("✅ Рекомендуемый режим бурения")

    base_leader = rk_ft_ahp["Rank"].idxmin()
    leader_row = alts.loc[base_leader]
    leader_K = K.loc[base_leader]

    st.markdown(f"### Альтернатива: **{base_leader}**")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Тип долота", leader_row["BitType"])
    col2.metric("Тип раствора", leader_row["MudType"])
    col3.metric("WOB", f"{int(leader_row['WOB_kN'])} кН")
    col4.metric("RPM", f"{int(leader_row['RPM_rpm'])} об/мин")

    st.markdown("---")
    st.markdown("**Прогнозные показатели режима:**")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("ROP (K1)", f"{leader_K['K1']:.1f} м/ч")
    col2.metric("CPM (K2)", f"{leader_K['K2']:.0f} ₽/м")
    col3.metric("Стойкость (K3)", f"{leader_K['K3']:.0f} м")
    col4.metric("Энерго (K8)", f"{leader_K['K8']:.0f} МДж/м")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Риск (K4)", f"{leader_K['K4']:.2f} / 5")
    col2.metric("Устойчивость (K5)", f"{leader_K['K5']:.2f} / 5")
    col3.metric("Вскрытие (K6)", f"{leader_K['K6']:.2f} / 5")
    col4.metric("Экология (K7)", f"{leader_K['K7']:.2f} / 5")

    # Производные временны́е метрики
    leader_T = T.loc[base_leader]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Время бурения, ч", f"{leader_T['t_mech_h']:.1f}")
    col2.metric("Время бурения, сут.", f"{leader_T['t_total_d']:.2f}")
    col3.metric("СПО, ч", f"{leader_T['t_СПО_h']:.1f}")
    col4.metric("Смен долота", f"{int(leader_T['bit_changes'])}")

    st.markdown("---")
    st.markdown("**Согласованность рекомендации между методами:**")
    leader_ranks = cmp_df.loc[base_leader]
    st.dataframe(leader_ranks.to_frame("Ранг"), use_container_width=False)


# ─────────── Вкладка: Скачать ───────────
with tab_download:
    st.subheader("💾 Скачивание артефактов")

    # 1. Матрица K
    st.download_button(
        "📊 Скачать K-матрицу (XLSX)",
        data=to_excel_bytes(alts.join(K), sheet="Decision_matrix"),
        file_name="K_matrix.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    # 2. Сводное ранжирование
    sheets = {
        "Fuzzy_TOPSIS_eq": rk_ft_eq,
        "Fuzzy_TOPSIS_AHP": rk_ft_ahp,
        "AHP": rk_ahp,
        "VIKOR": rk_vikor,
        "ELECTRE_I": rk_electre,
        "Сравнение": cmp_df,
    }
    st.download_button(
        "🏆 Скачать все ранжирования (XLSX)",
        data=to_excel_multi(sheets),
        file_name="rankings.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    # 3. CSV-выгрузка
    K_csv = (alts.join(K)).to_csv(index=True).encode("utf-8-sig")
    st.download_button("📄 Матрица K в CSV", data=K_csv, file_name="K_matrix.csv",
                       mime="text/csv")


# Подвал
st.markdown("---")
st.markdown(
    "<div class='small-note'>"
    "drilling_mcdm · разработано в рамках магистерской диссертации СПбГИ · 2026"
    "</div>",
    unsafe_allow_html=True,
)
