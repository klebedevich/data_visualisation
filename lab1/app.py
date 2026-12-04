"""Лабораторная работа 1. Карточки SOC."""

import argparse
from datetime import date
from pathlib import Path

import pandas as pd
import pyarrow as pa
from taipy.gui import Gui

from analysis import compute
from data_model import ALL, FULL_FILE, MISSING, SAMPLE_FILE, demo_cards, prepare_cards, read_cards

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def on_apply(state):
    try:
        start = pd.Timestamp(date.fromisoformat(state.date_from), tz="UTC")
        end = pd.Timestamp(date.fromisoformat(state.date_to), tz="UTC")
    except (ValueError, TypeError, OverflowError):
        state.message = "Укажите обе даты в формате ГГГГ-ММ-ДД. На графиках показан предыдущий срез."
        return
    if not earliest <= start <= end <= latest:
        state.message = (
            f"Выберите период между {earliest:%d.%m.%Y} и {latest:%d.%m.%Y}. "
            "Дата начала должна быть не позже даты конца. На графиках показан предыдущий срез."
        )
        return

    result = compute(cards, start, end, state.severity)
    with state as batch:
        for name, value in result.items():
            batch.assign(name, value)
        batch.message = ""
        batch.selection = selection_label(start, end, state.severity)


def selection_label(start, end, severity):
    return f"{start:%d.%m.%Y} – {end:%d.%m.%Y} · {severity}"


def main():
    parser = argparse.ArgumentParser(description="Дашборд карточек SOC")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--data", type=Path, help="Путь к файлу карточек Parquet")
    mode.add_argument("--demo", action="store_true", help="Использовать демонстрационные карточки")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=3000, type=int)
    args = parser.parse_args()

    if args.demo:
        raw = demo_cards()
        source = "Демонстрационные данные · синтетические карточки"
    else:
        path = args.data
        if path is None:
            path = next((DATA / name for name in (FULL_FILE, SAMPLE_FILE) if (DATA / name).is_file()), None)
        if path is None:
            parser.error(f"В {DATA} нужны {FULL_FILE} или {SAMPLE_FILE}. Для демонстрации используйте --demo.")
        try:
            raw = read_cards(path)
        except (OSError, ValueError, pa.ArrowException) as exc:
            parser.error(f"Ошибка чтения данных: {exc}")
        source = {
            FULL_FILE: "Полный набор курса",
            SAMPLE_FILE: "Учебная выборка из 1000 карточек",
        }.get(path.name, "Указанный набор")
        source = f"{source} · {path.name}"

    global cards, earliest, latest, quality_text, source_text, severity_options
    global date_from, date_to, severity, message, selection
    cards, quality = prepare_cards(raw)
    days = cards["day"].dropna()
    if days.empty:
        parser.error(f"Нет карточек с пригодными ID и датой. {quality.describe()}")
    earliest, latest = days.min(), days.max()
    quality_text = quality.describe()
    source_text = source
    severity_options = [ALL, *sorted(cards.loc[days.index, "severity"].fillna(MISSING).unique())]
    date_from, date_to = earliest.date().isoformat(), latest.date().isoformat()
    severity = ALL
    message = ""
    selection = selection_label(earliest, latest, severity)
    globals().update(compute(cards, earliest, latest, severity))

    return args


if __name__ == "__main__":
    args = main()
    gui = Gui(page=str(ROOT / "dashboard.md"), css_file="app.css")
    gui.run(
        title="Карточки SOC — лабораторная работа 1",
        host=args.host,
        port=args.port,
        use_reloader=False,
        dark_mode=False,
        server_config={"socketio": {"manage_session": False}},
    )
