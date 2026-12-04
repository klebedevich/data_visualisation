"""Метрики, графики и выводы для выбранного среза карточек."""

from dataclasses import dataclass

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from data_model import ALL, MISSING

BLUE = "#1960a6"
ORANGE = "#b94b24"


@dataclass(frozen=True)
class Chart:
    figure: go.Figure
    conclusion: str


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def percent(part: int, total: int) -> str:
    return f"{100 * part / total:.1f}%".replace(".", ",") if total else "—"


def horizontal(table, x, y, color, hover_data=None):
    fig = px.bar(table, x=x, y=y, orientation="h", hover_data=hover_data)
    fig.update_traces(marker_color=color)
    fig.update_yaxes(autorange="reversed", automargin=True, title=None)
    fig.update_xaxes(rangemode="tozero", tickformat=",d")
    return fig


def format_figure(figure: go.Figure, height: int = 310) -> go.Figure:
    figure.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=12, r=24, t=22, b=34),
        font=dict(family="Inter, Arial, sans-serif", color="#17324a", size=13),
        separators=", ",
        showlegend=False,
    )
    return figure


def empty_chart(message: str) -> Chart:
    figure = format_figure(go.Figure())
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    figure.add_annotation(text=message, x=0.5, y=0.5, showarrow=False)
    return Chart(figure, message)


def verdict_chart(cards: pd.DataFrame) -> Chart:
    counts = cards["verdict_label"].value_counts().rename_axis("Вердикт").reset_index(name="Карточек")
    fig = horizontal(counts, "Карточек", "Вердикт", BLUE)
    fig.update_traces(
        marker_color=[ORANGE if label == "Ложная тревога" else BLUE for label in counts["Вердикт"]]
    )
    maximum = int(counts["Карточек"].max())
    leaders = counts.loc[counts["Карточек"].eq(maximum), "Вердикт"]
    missing = int(cards["verdict"].isna().sum())
    if len(leaders) == 1:
        conclusion = f"Самая частая категория — «{leaders.iloc[0]}» ({number(maximum)} карточек). "
    else:
        conclusion = f"Самые частые категории — {', '.join(leaders)} ({number(maximum)} в каждой). "
    conclusion += f"Без вердикта — {number(missing)}."
    return Chart(format_figure(fig), conclusion)


def daily_chart(cards: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> Chart:
    days = pd.date_range(start, end, freq="D")
    counts = cards.groupby("day").size().reindex(days, fill_value=0)
    fig = go.Figure(go.Scatter(
        x=days.strftime("%Y-%m-%d"),
        y=counts.tolist(),
        mode="lines+markers" if len(days) <= 62 else "lines",
        line=dict(color=BLUE, width=2),
        hovertemplate="%{x|%d.%m.%Y} · %{y} карточек<extra></extra>",
    ))
    fig.update_xaxes(type="date", title="Дата создания (UTC)", tickformat="%d.%m.%Y")
    fig.update_yaxes(title="Карточек", rangemode="tozero", tickformat=",d")
    maximum = int(counts.max())
    peak_days = counts.index[counts.eq(maximum)]
    zero_days = int(counts.eq(0).sum())
    conclusion = f"Максимум — {number(maximum)} карточек за сутки. "
    if len(peak_days) == 1:
        conclusion += f"Пик пришёлся на {peak_days[0]:%d.%m.%Y}. "
    else:
        conclusion += f"Такой объём наблюдается в {number(len(peak_days))} сутках. "
    conclusion += f"Дней без карточек в выбранном срезе — {number(zero_days)}."
    return Chart(format_figure(fig), conclusion)


def hourly_chart(cards: pd.DataFrame) -> Chart:
    counts = cards["created"].dt.hour.value_counts().reindex(range(24), fill_value=0)
    fig = go.Figure(go.Bar(
        x=counts.index.tolist(),
        y=counts.tolist(),
        marker_color=BLUE,
        hovertemplate="Час %{x}:00 UTC · %{y} карточек<extra></extra>",
    ))
    fig.update_xaxes(title="Час создания (UTC)", dtick=1, range=[-0.5, 23.5])
    fig.update_yaxes(title="Карточек", tickformat=",d")
    maximum = int(counts.max())
    peaks = ", ".join(f"{hour:02d}:00" for hour in counts.index[counts.eq(maximum)])
    conclusion = f"Наибольший объём — {number(maximum)} карточек за час. Пик: {peaks} UTC."
    return Chart(format_figure(fig), conclusion)


def fp_chart(cards: pd.DataFrame) -> Chart:
    named = cards.dropna(subset=["rule"])
    table = named.groupby("rule").agg(Всего=("fp", "size"), FP=("fp", "sum")).reset_index()
    excluded = int((cards["fp"] & cards["rule"].isna()).sum())
    top = (
        table.loc[table["FP"].gt(0)]
        .sort_values(["FP", "Всего", "rule"], ascending=[False, False, True])
        .head(10)
        .rename(columns={"rule": "Правило", "FP": "Ложных тревог"})
    )
    if top.empty:
        return empty_chart(f"Ложных тревог с указанным правилом нет. Без правила — {number(excluded)}.")

    top["Доля по правилу"] = [
        percent(fp, total) for fp, total in zip(top["Ложных тревог"], top["Всего"])
    ]
    # Сокращаем ось, сохраняя полные имена и знаменатели во всплывающей подсказке.
    top.insert(0, "Метка", [
        f"{rank}. {name[:44]}{'…' if len(name) > 44 else ''}"
        for rank, name in enumerate(top["Правило"], 1)
    ])
    fig = horizontal(top, "Ложных тревог", "Метка", ORANGE, ["Правило", "Всего", "Доля по правилу"])
    maximum = int(top.iloc[0]["Ложных тревог"])
    tied = int(table["FP"].eq(maximum).sum())
    leader = top.iloc[0]
    if tied == 1:
        result = (
            f"Лидер по числу ложных тревог — «{leader['Правило']}». "
            f"{number(maximum)} из {number(int(leader['Всего']))} карточек "
            f"({leader['Доля по правилу']})."
        )
    else:
        result = f"Максимум — {number(maximum)} ложных тревог. Такой результат у {number(tied)} правил."
    result += f" Ложных тревог без названия правила — {number(excluded)}."
    return Chart(format_figure(fig, max(310, 36 * len(top) + 80)), result)


def compute(cards: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp, severity: str) -> dict:
    subset = cards.loc[cards["day"].between(start, end)]
    if severity != ALL:
        subset = subset.loc[subset["severity"].fillna(MISSING).eq(severity)]
    total = len(subset)
    fp = int(subset["fp"].sum())
    if total:
        charts = {
            "verdicts": verdict_chart(subset),
            "daily": daily_chart(subset, start, end),
            "hourly": hourly_chart(subset),
            "rules": fp_chart(subset),
        }
    else:
        charts = dict.fromkeys(
            ("verdicts", "daily", "hourly", "rules"),
            empty_chart("За выбранный период и уровень критичности карточек нет."),
        )

    values = {"total": number(total), "false_positives": number(fp), "fp_share": percent(fp, total)}
    for key, chart in charts.items():
        values[f"{key}_fig"] = chart.figure
        values[f"{key}_conclusion"] = chart.conclusion
    return values
