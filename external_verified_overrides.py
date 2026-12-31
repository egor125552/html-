"""Individually visually inspected photo overrides from trusted external pet-shop catalogs (ZooBazar, Petshop)."""
from __future__ import annotations
import csv
from pathlib import Path
from urllib.parse import urlsplit
from matching_engine import Match, build_product

FILE = "Подтверждённые фотографии из внешних каталогов.csv"

TRUSTED_PAGE_HOSTS = ("zoobazar.by", "www.petshop.ru", "petshop.ru")
TRUSTED_IMAGE_HOSTS = ("zoobazar.by", "www.petshop.ru", "petshop.ru", "ygboxz50f3.a.trbcdn.net", "s3.petcorp.ru")


def load_external_matches(path: str = FILE) -> dict[int, dict[str, str]]:
    if not Path(path).exists():
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        entries = list(csv.DictReader(f, delimiter=";"))
    result = {}
    for row in entries:
        number = int(row["Строка Excel"])
        if number in result:
            raise ValueError("Повтор строки во внешнем каталоге")
        result[number] = row
    return result


def verified_external_match(
    row_number: int,
    original_name: str,
    earlier_manual: dict[str, str] | None,
    cache: dict[int, dict[str, str]],
) -> tuple[Match, str, str, str] | None:
    item = cache.get(row_number)
    if not item or item["Товар из ведомости"] != original_name:
        return None
    image = item["URL фотографии"]
    page = item["URL товара"]
    source_label = item.get("Источник", "").strip() or "Внешний зоомагазин"
    p_url = urlsplit(page)
    i_url = urlsplit(image)
    if p_url.scheme != "https" or p_url.netloc not in TRUSTED_PAGE_HOSTS:
        return None
    if i_url.scheme != "https" or i_url.netloc not in TRUSTED_IMAGE_HOSTS:
        return None
    if earlier_manual and earlier_manual.get("Решение") == "Ошибка":
        if earlier_manual.get("URL фотографии") == image:
            return None
    caption = item["Товар из каталога"]
    comment = item["Основание ручной проверки"]
    if not comment:
        return None
    weight_visible = item.get("Вес на фото", "").strip().lower() in ("да", "yes", "true", "1")
    manual_status = "Совпадает" if weight_visible else "Частично"
    prod = build_product(row_number, caption, image, "", page)
    return (
        Match(
            prod,
            float(item["Оценка"]),
            "Проверить",
            f"Проверенная карточка ({source_label}), фотография просмотрена. " + comment,
        ),
        manual_status,
        comment,
        f"{source_label}: визуальная проверка",
    )
