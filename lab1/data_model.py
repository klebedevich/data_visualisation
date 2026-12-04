"""Чтение Parquet и подготовка карточек для анализа."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

FULL_FILE = "iavd_incidents_raw_target.parquet"
SAMPLE_FILE = "iavd_1000_incidents_raw_target.parquet"

FIELDS = {
    "EntityId": "card_id",
    "Создан": "created",
    "Критичность": "severity",
    "Вердикт": "verdict",
    "Наименование": "rule",
}
MISSING = "Не указано"
ALL = "Все уровни"
VERDICT_LABELS = {
    "false positive": "Ложная тревога",
    "true positive": "Истинное срабатывание",
}


@dataclass(frozen=True)
class Quality:
    rows: int
    missing_id: int
    duplicates: int
    conflicting_rows: int
    invalid_created: int
    missing_verdict: int
    missing_rule: int
    missing_severity: int

    def describe(self) -> str:
        return (
            f"Строк в источнике — {self.rows:,}. Исключено при подготовке "
            f"{self.missing_id:,} строк без ID, {self.duplicates:,} повторов "
            f"по аналитическим полям и {self.conflicting_rows:,} строк с конфликтом по ID. "
            f"После этой проверки у {self.invalid_created:,} карточек нет читаемой даты, "
            f"у {self.missing_verdict:,} — вердикта, у {self.missing_rule:,} — правила, "
            f"у {self.missing_severity:,} — критичности."
        ).replace(",", " ")


def clean_text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().replace("", pd.NA)


def read_cards(path: Path) -> pd.DataFrame:
    schema = pq.read_schema(path)
    missing = [field for field in FIELDS if field not in schema.names]
    if missing:
        raise ValueError(f"{path.name}: отсутствуют поля {', '.join(missing)}.")
    for field in FIELDS:
        if pa.types.is_nested(schema.field(field).type):
            raise ValueError(f"{path.name}: поле «{field}» должно содержать скалярные значения.")
    raw = pd.read_parquet(path, columns=list(FIELDS))
    if pd.api.types.is_numeric_dtype(raw["Создан"]):
        raise ValueError(f"{path.name}: числовые даты требуют подтверждённой единицы времени.")
    return raw


def prepare_cards(raw: pd.DataFrame) -> tuple[pd.DataFrame, Quality]:
    cards = raw.rename(columns=FIELDS).copy()
    for field in ("card_id", "severity", "verdict", "rule"):
        cards[field] = clean_text(cards[field])
    cards["verdict"] = cards["verdict"].mask(cards["verdict"].str.casefold().eq("не указан").fillna(False))
    missing_id = int(cards["card_id"].isna().sum())
    cards = cards.dropna(subset=["card_id"])

    # Сначала сравниваем исходные значения дат, чтобы не скрыть конфликт
    # между двумя различными неразбираемыми датами одной карточки.
    distinct = cards.drop_duplicates()
    duplicates = len(cards) - len(distinct)
    conflicts = distinct["card_id"].duplicated(keep=False)
    cards = distinct.loc[~conflicts].copy()

    cards["created"] = pd.to_datetime(cards["created"], format="mixed", utc=True, errors="coerce")
    quality = Quality(
        rows=len(raw),
        missing_id=missing_id,
        duplicates=duplicates,
        conflicting_rows=int(conflicts.sum()),
        invalid_created=int(cards["created"].isna().sum()),
        missing_verdict=int(cards["verdict"].isna().sum()),
        missing_rule=int(cards["rule"].isna().sum()),
        missing_severity=int(cards["severity"].isna().sum()),
    )
    verdict_key = cards["verdict"].str.casefold()
    cards["fp"] = verdict_key.eq("false positive").fillna(False)
    cards["verdict_label"] = verdict_key.map(VERDICT_LABELS).fillna(cards["verdict"]).fillna(MISSING)
    cards["day"] = cards["created"].dt.floor("D")
    return cards, quality


def demo_cards() -> pd.DataFrame:
    """Детерминированные учебные примеры, явно отделённые от данных курса."""
    patterns = [
        ("2025-10-01 08:00", "Высокая", "True Positive", "Изменение привилегий", 7),
        ("2025-10-01 09:15", "Средняя", "False Positive", "Серия неудачных входов", 24),
        ("2025-10-02 09:45", "Средняя", "False Positive", "Серия неудачных входов", 16),
        ("2025-10-02 14:15", "Средняя", "True Positive", "Серия неудачных входов", 8),
        ("2025-10-04 10:00", "Низкая", "False Positive", "Исходящее соединение", 12),
        ("2025-10-04 14:30", "Низкая", "True Positive", "Исходящее соединение", 5),
        ("2025-10-04 18:05", "Низкая", None, "Исходящее соединение", 3),
        ("2025-10-05 09:00", "Высокая", "False Positive", "Изменение привилегий", 2),
        ("2025-10-05 18:00", None, "False Positive", None, 1),
        (None, "Высокая", "True Positive", "Изменение привилегий", 1),
    ]
    records = []
    for created, severity, verdict, rule, count in patterns:
        for _ in range(count):
            records.append((f"DEMO-{len(records) + 1:03}", created, severity, verdict, rule))
    return pd.DataFrame(records, columns=list(FIELDS))
