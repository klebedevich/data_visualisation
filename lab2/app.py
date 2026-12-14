from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from taipy.gui import Gui

data = pd.read_parquet(Path(__file__).with_name('scores.parquet'))
levels = ['Все'] + sorted(data.level.unique())
months = ['Все'] + sorted(data.month.unique())
level = month = 'Все'
threshold = 0.18


def percent(a, b):
    return f'{100*a/b:.1f}%' if b else 'нет данных'


def calculate(level, month, threshold):
    d = data
    if level != 'Все':
        d = d[d.level == level]
    if month != 'Все':
        d = d[d.month == month]
    v = d[d.valid.eq(1) & d.y.isin([0,1]) & d.p.notna()].copy()
    v['alert'] = v.p >= threshold
    pos = v.y.eq(1)
    tp, fn = (pos & v.alert).sum(), (pos & ~v.alert).sum()
    fp, tn = (~pos & v.alert).sum(), (~pos & ~v.alert).sum()
    flow_kpi = f"{len(d):,}".replace(",", " ")
    labeled_kpi = f"{len(v):,}".replace(",", " ")
    unlabeled_kpi = f"{len(d) - len(v):,}".replace(",", " ")
    missed_kpi = f"{fn} из {tp + fn} · {percent(fn, tp + fn)}"

    accuracy_kpi = percent(tp + tn, len(v))
    precision_kpi = percent(tp, tp + fp)
    recall_kpi = percent(tp, tp + fn)
    f1_kpi = percent(2 * tp, 2 * tp + fp + fn)
    matrix = go.Figure(go.Heatmap(z=[[fn,tp],[tn,fp]],x=['Нет тревоги','Тревога'],
        y=['Инцидент','Норма'],text=[['FN','TP'],['TN','FP']],texttemplate='%{text}  %{z:.0f}',
        colorscale=['#eaf5fa','#147590'],showscale=False))
    matrix.update_yaxes(autorange='reversed')
    risk = go.Figure()
    for flag, label, color in [(False,'Пропуски','#ca5539'),(True,'Обнаружены','#168579')]:
        counts = v[pos & v.alert.eq(flag)].groupby('level').size().reindex(levels[1:],fill_value=0)
        risk.add_bar(x=counts.index.tolist(),y=counts.tolist(),name=label,marker_color=color)
    risk.update_layout(barmode='stack')
    trend = go.Figure()
    for flag,label,color in [(1,'Пропуски','#ca5539'),(0,'Ложные тревоги','#255d9b')]:
        sub = v[v.y.eq(flag)]
        if len(sub):
            trend.add_scatter(x=[i/100 for i in range(101)],y=[100*((sub.p>=i/100)!=bool(flag)).mean() for i in range(101)],name=label,line_color=color)
    trend.add_vline(
        x=threshold,
        line_dash="dot",
        annotation_text=f"Порог {threshold:.2f}",
        annotation_position="top right" if threshold < 0.7 else "top left",
    )
    trend.update_xaxes(title='Порог')
    trend.update_yaxes(title='Доля внутри класса, %',range=[0,101])
    for fig in (matrix,risk,trend):
        fig.update_layout(template='plotly_white',height=315,margin=dict(t=25,b=65,l=100,r=25),legend=dict(orientation='h',y=1.2))
        if not len(v):
            fig.add_annotation(text='Нет размеченных данных',showarrow=False,xref='paper',yref='paper',x=.5,y=.5)
    return (
    flow_kpi, labeled_kpi, unlabeled_kpi, missed_kpi,
    accuracy_kpi, precision_kpi, recall_kpi, f1_kpi,
    matrix, risk, trend,
)


(
    flow_kpi, labeled_kpi, unlabeled_kpi, missed_kpi,
    accuracy_kpi, precision_kpi, recall_kpi, f1_kpi,
    matrix, risk, trend,
) = calculate(level, month, threshold)


def refresh(state):
    with state as s:
        (
            s.flow_kpi, s.labeled_kpi, s.unlabeled_kpi, s.missed_kpi,
            s.accuracy_kpi, s.precision_kpi, s.recall_kpi, s.f1_kpi,
            s.matrix, s.risk, s.trend,
        ) = calculate(s.level, s.month, s.threshold)


page = """
SOC   /   02     •     Сентябрь — ноябрь 2025
# Можно ли доверять модели?
<|layout|columns=1 1 1|
<|
<|{month}|selector|lov={months}|dropdown|label=Месяц|on_change=refresh|>
|>
<|
<|{level}|selector|lov={levels}|dropdown|label=Критичность|on_change=refresh|>
|>
<|
<|{threshold}|slider|min=0|max=1|step=0.01|text_anchor=top|on_change=refresh|>
|>
|>
Порог **<|{threshold}|>** · Исходный 0.18 · Тревога при оценке ≥ порога

<|layout|columns=1 1 1 1|columns[mobile]=1|
<|part|class_name=kpi-card|
Поток карточек

<|{flow_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
Карточки в расчёте

<|{labeled_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
Карточки вне расчёта

<|{unlabeled_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card kpi-highlight|
Пропущенные инциденты

<|{missed_kpi}|text|class_name=kpi-value|>
|>
|>

<|layout|columns=1 1 1 1|columns[mobile]=1|
<|part|class_name=kpi-card|
Accuracy

<|{accuracy_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
Precision

<|{precision_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
Recall

<|{recall_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
F1

<|{f1_kpi}|text|class_name=kpi-value|>
|>
|>

<|layout|columns=1 1|
<|
## 01 / Где модель ошибается?
<|chart|figure={matrix}|>
Строки — решение аналитика. FN — пропуск, FP — ложная тревога.
|>
<|
## 02 / Что пропускаем?
<|chart|figure={risk}|>
Только реальные инциденты. Цвет разделяет исходы.
|>
|>
## 03 / Что изменит другой порог?
<|chart|figure={trend}|>
Доля пропусков считается среди инцидентов, ложных тревог — среди остальных карточек. Пунктир отмечает выбранный порог.
"""
if __name__ == '__main__':
    Gui(page=page,css_file='app.css').run(port=5032,dark_mode=False,use_reloader=False,run_browser=False)
