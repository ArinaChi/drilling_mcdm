# drilling_mcdm

**Программный инструмент многокритериального выбора параметров бурения вертикальных скважин.**

Часть магистерской диссертации направления «Системный анализ» (Санкт-Петербургский горный университет, 2026).

[![Tests](https://img.shields.io/badge/tests-41%2F41-brightgreen)]() [![Python](https://img.shields.io/badge/python-3.13+-blue)]() [![License](https://img.shields.io/badge/license-Academic-yellow)]()

## Кратко

Пакет реализует комплекс из четырёх методов многокритериального принятия решений (**Fuzzy TOPSIS, AHP, VIKOR, ELECTRE I**), применяемых к задаче выбора оптимального режима бурения вертикальной скважины по 8 критериям (производительность, стоимость, стойкость долота, риски осложнений, устойчивость ствола, качество вскрытия, экологичность раствора, энергоёмкость).

Данные — публичная выборка из месторождения Volve компании Equinor (Северное море). Модель ROP откалибрована к фактической медиане проходки в целевом интервале глубины 3,5–3,8 км.

**Ключевые цифры на эталонных входах:**
- Kendall W = **0,925** (p < 10⁻⁸) — очень сильная согласованность пяти ранжирующих процедур
- AHP CR = **0,0087** (порог 0,10) — экспертная матрица согласована
- Лидер A10 устойчив в 82 % Monte-Carlo прогонов при шуме данных 5 %
- NPV проекта = **+672 тыс ₽**, IRR ≈ **46 %**, окупаемость 1,84 / 2,42 года (static/dynamic)

## Требования

| Компонент | Версия |
|---|---|
| Python | 3.13+ |
| numpy | 2.2+ |
| pandas | 2.3+ |
| scipy | 1.17+ |
| matplotlib | 3.10+ |
| reportlab | 4.4+ |
| openpyxl | 3.1+ |
| pypdf | 5.0+ |
| python-docx | для извлечения текста (опц.) |

ОС: тестировалось на Windows 11; пути к шрифтам Times New Roman в `report/pdf_kit.py` адаптированы под Windows (`C:\Windows\Fonts`). Для других ОС требуется указать путь к TTF-файлам.

## Установка

```bash
pip install numpy pandas scipy matplotlib reportlab openpyxl pypdf
```

## Запуск

Один прогон собирает весь комплект артефактов:

```bash
python drilling_mcdm/pipeline.py
```

Выполняется за 8–12 секунд. Результаты — в `drilling_mcdm/out/` и корневом каталоге.

### Что генерируется

- **9 PDF-разделов** диссертации + единый файл `Магистерская_диссертация.pdf` (88 стр.)
- **Excel-таблицы** в `out/`: K-матрица 15×8, веса AHP+equal, 5 ранжирований, сводный ранг, Spearman/Kendall, чувствительность, Monte-Carlo
- **4 PNG-графика**: ранги по методам, тепловая карта Spearman, tornado-анализ, Monte-Carlo boxplot
- **Текстовые сводки** (`data_summary.txt`, `analysis_summary.txt`, `ahp_meta.txt`, `vikor_electre_diag.txt`)

## Структура пакета

```
drilling_mcdm/
├── config.py                       Все константы (B-Y, Teale, цены, AHP-матрица, OSPAR)
├── pipeline.py                     Оркестратор всех шагов
│
├── data/
│   ├── load.py                     Загрузка CSV, юнит-конверсия, очистка
│   └── well_profile.py             Агрегация целевого интервала пласта
│
├── alternatives/
│   └── generator.py                15 режимов бурения (факторный план 3×3×2)
│
├── criteria/                       Расчёт 8 критериев (один файл на критерий)
│   ├── k1_rop.py                   ROP по Bourgoyne-Young с калибровкой
│   ├── k2_cost.py                  Стоимость метра проходки
│   ├── k3_bit_life.py              Стойкость долота (IADC wear)
│   ├── k4_risk.py                  Композитный риск-скор
│   ├── k5_stability.py             Устойчивость ствола (Mohr-Coulomb)
│   ├── k6_completion.py            Качество вскрытия (Hawkins skin)
│   ├── k7_ecology.py               Экологичность раствора (OSPAR)
│   └── k8_energy.py                Удельная энергия (Teale MSE)
│
├── mcdm/
│   ├── normalize.py                Базовая нормализация
│   ├── weights.py                  AHP-веса (eigenvector + CR)
│   ├── fuzzy_topsis.py             Fuzzy TOPSIS (Chen 2000)
│   ├── ahp.py                      AHP-ранкинг (numeric-AHP)
│   ├── vikor.py                    VIKOR (Opricovic & Tzeng 2004)
│   └── electre.py                  ELECTRE I (Roy 1968)
│
├── analysis/
│   ├── rank_compare.py             Spearman, Kendall τ, Kendall W
│   ├── sensitivity.py              Tornado + Monte-Carlo
│   └── figures.py                  Графики matplotlib
│
├── report/                         Сборщики PDF-разделов диссертации
│   ├── pdf_kit.py                  Общая инфраструктура (стили, шрифты, хелперы)
│   ├── build_intro_pdf.py          Введение
│   ├── build_tech_pdf.py           Глава 1
│   ├── build_special_pdf.py        Глава 2
│   ├── build_safety_pdf.py         Глава 4
│   ├── build_conclusion_pdf.py     Заключение
│   ├── build_abstract_pdf.py       Аннотация (RU+EN) + сокращения
│   ├── build_references_pdf.py     Список литературы
│   ├── build_appendix_pdf.py       Приложение 1
│   ├── build_toc_pdf.py            Содержание (TOC с реальными страницами)
│   └── merge.py                    Финальная сборка единого PDF
│
├── tests/                          41 автоматизированный тест
│   ├── test_sanity_k.py            Физические диапазоны (8 тестов)
│   ├── test_fuzzy_topsis.py        Свойства алгоритма (6 тестов)
│   ├── test_ahp.py                 AHP + эталон Saaty 1980 (9 тестов)
│   ├── test_vikor_electre.py       VIKOR + ELECTRE (8 тестов)
│   └── test_analysis.py            Spearman, Kendall, MC (10 тестов)
│
└── out/                            Артефакты после запуска
```

## Тестирование

```bash
# Запуск всех тестов
for t in test_sanity_k test_fuzzy_topsis test_ahp test_vikor_electre test_analysis; do
    python "drilling_mcdm/tests/$t.py"
done
```

**Эталонные тесты:**
- Воспроизведение примера выбора автомобиля из Saaty 1980 (4 критерия, 4 альтернативы) с допуском ±3 %
- Проверка ключевых свойств Fuzzy TOPSIS, VIKOR и ELECTRE I на доминирующих альтернативах
- Sanity-проверка физических диапазонов K1–K8 (ROP в м/ч, стоимость в ₽/м, MSE в МПа, и т.д.)

## Использованные модели и источники

**Расчёт критериев:**
- Bourgoyne & Young (1974) — модель ROP
- Teale (1965) — удельная механическая энергия (MSE)
- Hawkins (1956) — скин-фактор формационного повреждения
- Mohr–Coulomb — критерий устойчивости ствола

**Методы ММПР:**
- Saaty T.L. (1980) — Analytic Hierarchy Process
- Chen C.-T. (2000) — Fuzzy TOPSIS
- Opricovic S., Tzeng G.-H. (2004) — VIKOR
- Roy B. (1968) — ELECTRE I

**Данные:** Volve Field Dataset (Equinor, лицензия CC BY-NC-SA 4.0).

## Архитектурные принципы

1. **Чистые функции** в `criteria/*` и `mcdm/*` — numpy/pandas in → out, без I/O.
2. **Единая конфигурация** — все физические константы и параметры в `config.py`.
3. **Авторская реализация** методов ММПР без зависимости от готовых библиотек (для прозрачности и защитимости).
4. **Воспроизводимость** — фиксированные seeds для Monte-Carlo, чистая логика без побочных эффектов.
5. **Двухуровневое тестирование** — sanity-проверки физики + эталоны из учебников.

## Лицензия

Код исследовательский, для академического использования в рамках магистерской диссертации. При коммерческом применении или цитировании просьба ссылаться на работу:

> Магистерская диссертация «Исследование методов многокритериального выбора параметров бурения вертикальных скважин», 2026.

Данные Volve используются в соответствии с лицензией [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) от Equinor.

## Контакты

— автор магистерской диссертации, направление «Системный анализ»,
Санкт-Петербургский горный университет императрицы Екатерины II.
