from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from taipy.gui import Gui

root = Path(__file__).parent
cards = pd.read_csv(root/'cards_practice.csv',sep=';').set_index('EntityId')
raw = pd.read_parquet(root/'cards_raw.parquet')
raw.EntityId = raw.EntityId.astype(int)
raw = raw.set_index('EntityId')
shap = pd.read_csv(root/'shap_cards.csv',sep=';').set_index('EntityId').loc[cards.index]
values = shap.iloc[:,4:]
score = shap.base + values.sum(axis=1)
delta = (1/(1+np.exp(-score))-cards.proba).abs()
assert values.shape == (320,73) and delta.max() <= 1e-6
assert ((cards.proba>=.0193)==cards.outcome.isin(['TP','FP'])).all()
assert cards.groupby(['team','outcome']).size().eq(2).all()
importance = values.abs().mean().nlargest(5)
cards = cards.loc[cards.team.eq(12)].sort_values('rank_in_team')
assert len(cards) == 8 and cards.index.is_unique
teams = ['12']
team = '12'


def options(n):
    return [f'{r.outcome} · {i}' for i,r in cards[cards.team==int(n)].sort_values('rank_in_team').iterrows()]


def bars(v):
    v = v.iloc[::-1]
    return go.Figure(go.Bar(y=v.index.tolist(),x=v.tolist(),orientation='h',
        marker_color=['#126784' if z>=0 else '#c7603a' for z in v])).update_layout(
        template='plotly_white',height=380,margin=dict(l=15,r=24,t=18,b=35),yaxis_automargin=True)


def top(i):
    a = values.loc[i]
    return a.loc[a.abs().nlargest(10).index]


def explain(card,limit):
    i = int(card.split()[-1])
    r = cards.loc[i]
    v = top(i)
    outcome = ('T' if (r.proba>=limit)==bool(r.y_true) else 'F') + ('P' if r.proba>=limit else 'N')
    score_kpi = f"{r.proba:.6f}"
    verdict_kpi = "Инцидент" if r.y_true else "Норма"
    outcome_kpi = outcome
    baseline_outcome = f"При 0,0193 — {r.outcome}"
    check = f'База {shap.at[i,"base"]:.6f}   +   сумма вкладов ({values.loc[i].sum():+.6f})   =   {score[i]:.6f}   ·   Ошибка после сигмоиды {delta[i]:.2e}'
    labels = ['База'] + list(v.index) + ['Другие 63','Итог']
    flow = go.Figure(go.Waterfall(x=labels,y=[shap.at[i,'base'],*v,values.loc[i].sum()-v.sum(),0],
        measure=['absolute']+['relative']*11+['total'],increasing_marker_color='#126784',
        decreasing_marker_color='#c7603a')).update_layout(template='plotly_white',height=450,
        xaxis_tickangle=-35,xaxis_automargin=True,margin=dict(t=20,b=35))
    table = pd.DataFrame([dict(Признак=k,Вклад=round(z,6),Значение=str(raw.at[i,k])[:110] if k in raw else 'Вычисляемый признак') for k,z in v.items()])
    return (
    score_kpi, verdict_kpi, outcome_kpi, baseline_outcome,
    check, flow, bars(v), table,
)


choices = options(team)
card = choices[0]
limit = .0193
(
    score_kpi, verdict_kpi, outcome_kpi, baseline_outcome,
    check, flow, local, details,
) = explain(card, limit)
overall = bars(importance)


def update(state):
    with state as s:
        (
            s.score_kpi, s.verdict_kpi, s.outcome_kpi, s.baseline_outcome,
            s.check, s.flow, s.local, s.details,
        ) = explain(s.card, s.limit)


def switch(state):
    state.choices = options(state.team)
    state.card = state.choices[0]
    update(state)


page = """
SOC   /   03     •     lgbm_gate1__v001
# Почему так?
<|layout|columns=1 1 1|
<|
<|{team}|selector|lov={teams}|dropdown|label=Набор|on_change=switch|>
|>
<|
<|{card}|selector|lov={choices}|dropdown|label=Исход и карточка|on_change=update|>
|>
<|
<|{limit}|slider|min=0|max=1|step=0.0001|text_anchor=top|on_change=update|>
|>
|>
Порог **<|{limit}|>** · Стандарт 0.0193 · Калибровка оценки не проверялась.

<|layout|columns=1 1 1|columns[mobile]=1|
<|part|class_name=kpi-card|
Оценка модели

<|{score_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card|
Вердикт аналитика

<|{verdict_kpi}|text|class_name=kpi-value|>
|>
<|part|class_name=kpi-card kpi-highlight|
Текущий исход

<|{outcome_kpi}|text|class_name=kpi-value|>

<|{baseline_outcome}|text|>
|>
|>
<|{check}|>

## От базовой оценки к решению
<|chart|figure={flow}|>
Синий повышает логарифм шансов инцидента, оранжевый снижает. Порог меняет решение, вклады остаются прежними.
<|layout|columns=1 1|
<|
## Карточка · 10 вкладов
<|chart|figure={local}|>
|>
<|
## Поток · 5 главных факторов
<|chart|figure={overall}|>
Средний модуль вклада на 320 практических карточках.
|>
|>
## Сверка с исходными полями
<|{details}|table|page_size=10|show_all|>
"""
if __name__=='__main__':
    Gui(page=page,css_file='app.css').run(port=5033,dark_mode=False,use_reloader=False,run_browser=False)
