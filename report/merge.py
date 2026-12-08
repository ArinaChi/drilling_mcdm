"""Сборка единого PDF магистерской диссертации.

Порядок секций:
    1. Аннотация (RU + EN) + Перечень сокращений
    2. Содержание (TOC, с реальными номерами страниц)
    3. Введение
    4. Глава 1 — Технологическая часть
    5. Глава 2 — Научно-исследовательская часть
    6. Глава 3 — Экономическая часть
    7. Глава 4 — Безопасность жизнедеятельности и охрана окружающей среды
    8. Заключение
    9. Список использованных источников
    10. Приложение А

Содержание собирается двухпроходным алгоритмом:
    - Подсчитываются страницы каждого раздела (фиксированы).
    - Заранее предполагается длина TOC (по умолчанию 2 страницы).
    - Вычисляются стартовые страницы каждой секции.
    - Собирается TOC; если его реальная длина отличается от предположения,
      пересчитывается и пересобирается.
"""
from __future__ import annotations
from pathlib import Path
from pypdf import PdfWriter, PdfReader

from drilling_mcdm.report.build_toc_pdf import build as build_toc


# Порядок секций (без TOC; TOC вставляется отдельно)
SECTIONS = [
    ("Аннотация.pdf",                "Аннотация и перечень сокращений"),
    ("Введение.pdf",                 "Введение"),
    ("Технологический_раздел.pdf",   "Глава 1. Технологическая часть"),
    ("Специальный_раздел.pdf",       "Глава 2. Научно-исследовательская часть"),
    ("Экономический_раздел.pdf",     "Глава 3. Экономическая часть"),
    ("Безопасность_и_экология.pdf",
     "Глава 4. Безопасность жизнедеятельности и охрана окружающей среды"),
    ("Заключение.pdf",               "Заключение"),
    ("Список_литературы.pdf",        "Список использованных источников"),
    ("Приложение_1.pdf",             "Приложение А"),
]
TOC_INSERT_INDEX = 1   # TOC вставляется ПЕРЕД элементом по этому индексу (после Аннотации)


def _count_pages(path: Path) -> int:
    return len(PdfReader(str(path)).pages)


def _compute_starts(page_counts: list[int], toc_pages: int) -> dict[str, int]:
    """Вычислить стартовые страницы каждой секции с учётом TOC."""
    starts = {}
    current = 1
    for i, (filename, label) in enumerate(SECTIONS):
        if i == TOC_INSERT_INDEX:
            starts["__TOC__"] = current
            current += toc_pages
        starts[label] = current
        current += page_counts[i]
    return starts


def _build_toc_entries(starts: dict[str, int]):
    """Сформировать список (title, page, indent) для TOC в порядке документа."""
    entries = []
    for i, (_, label) in enumerate(SECTIONS):
        if i == TOC_INSERT_INDEX:
            entries.append(("Оглавление", starts["__TOC__"], 0))
        entries.append((label, starts[label], 0))
    return entries


def merge_all(root: Path, out_path: Path | str) -> Path:
    """Двухпроходная сборка финального PDF с корректным TOC."""
    # Шаг 1: проверка наличия всех файлов и подсчёт страниц
    paths = [root / fn for fn, _ in SECTIONS]
    for fp in paths:
        if not fp.exists():
            raise FileNotFoundError(f"Отсутствует PDF-раздел: {fp}")
    page_counts = [_count_pages(fp) for fp in paths]

    # Шаг 2: первая итерация TOC — предположение 2 страницы
    toc_path = root / "Оглавление.pdf"
    toc_pages_guess = 2
    starts = _compute_starts(page_counts, toc_pages_guess)
    entries = _build_toc_entries(starts)
    build_toc(toc_path, entries)

    # Шаг 3: проверка фактической длины TOC; при расхождении — пересборка
    actual_toc_pages = _count_pages(toc_path)
    if actual_toc_pages != toc_pages_guess:
        starts = _compute_starts(page_counts, actual_toc_pages)
        entries = _build_toc_entries(starts)
        build_toc(toc_path, entries)
        # Ещё раз проверяем (на случай выхода на новую длину при изменении)
        new_actual = _count_pages(toc_path)
        if new_actual != actual_toc_pages:
            starts = _compute_starts(page_counts, new_actual)
            entries = _build_toc_entries(starts)
            build_toc(toc_path, entries)

    # Шаг 4: финальное слияние с TOC после Аннотации
    writer = PdfWriter()
    current_page = 0
    for i, (filename, label) in enumerate(SECTIONS):
        if i == TOC_INSERT_INDEX:
            toc_reader = PdfReader(str(toc_path))
            for page in toc_reader.pages:
                writer.add_page(page)
            writer.add_outline_item("Оглавление", current_page)
            current_page += len(toc_reader.pages)
        reader = PdfReader(str(paths[i]))
        for page in reader.pages:
            writer.add_page(page)
        writer.add_outline_item(label, current_page)
        current_page += page_counts[i]

    writer.add_metadata({
        "/Title": "Магистерская диссертация: многокритериальный выбор "
                  "параметров бурения вертикальных скважин",
        "/Author": "Магистрант группы СИСТ",
        "/Subject": "Multi-criteria decision making for drilling parameters",
        "/Creator": "drilling_mcdm pipeline",
    })

    with open(out_path, "wb") as f:
        writer.write(f)
    writer.close()
    return Path(out_path)
