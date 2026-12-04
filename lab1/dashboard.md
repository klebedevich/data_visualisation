<|part|class_name=dashboard|

# Карточки SOC

<|{source_text}|text|class_name=source|>

<|part|class_name=panel|

## Период и критичность

<|layout|columns=1 1 1|columns[mobile]=1|gap=1rem|

<|part|
**Начало, ГГГГ-ММ-ДД**

<|{date_from}|input|change_delay=0|>
|>

<|part|
**Конец, ГГГГ-ММ-ДД**

<|{date_to}|input|change_delay=0|>
|>

<|part|
**Критичность**

<|{severity}|selector|lov={severity_options}|dropdown|>
|>
|>

<|Применить фильтры|button|on_action=on_apply|>

<|{message}|text|class_name=filter-message|>

<|{selection}|text|class_name=selection|>
|>

<|layout|columns=1 1 1|columns[mobile]=1|gap=1rem|

<|part|class_name=metric|
Карточек в срезе

<|{total}|text|class_name=metric-value|>
|>

<|part|class_name=metric|
Ложных тревог

<|{false_positives}|text|class_name=metric-value|>
|>

<|part|class_name=metric|
Ложных тревог от всех карточек

<|{fp_share}|text|class_name=metric-value|>
|>
|>

<|layout|columns=1 1|columns[mobile]=1|gap=1rem|

<|part|class_name=panel|
## Какие вердикты встречаются чаще?

Полосы позволяют сравнить число карточек по категориям, в том числе без вердикта.

<|chart|figure={verdicts_fig}|>

<|{verdicts_conclusion}|text|class_name=conclusion|>
|>

<|part|class_name=panel|
## Как меняется поток по дням?

Линия показывает последовательность суточных объёмов и помогает увидеть пики и провалы.

<|chart|figure={daily_fig}|>

<|{daily_conclusion}|text|class_name=conclusion|>
|>

<|part|class_name=panel|
## В какие часы поступает больше карточек?

Столбцы сравнивают число карточек в 24 отдельных часовых интервалах (UTC).

<|chart|figure={hourly_fig}|>

<|{hourly_conclusion}|text|class_name=conclusion|>
|>

<|part|class_name=panel|
## Какие правила дают больше ложных тревог?

Горизонтальные полосы ранжируют до 10 правил по числу ложных тревог. В подсказке показаны общее число карточек правила и доля ложных тревог.

<|chart|figure={rules_fig}|>

<|{rules_conclusion}|text|class_name=conclusion|>
|>
|>

<|part|class_name=panel|
## Качество данных по всему источнику

<|{quality_text}|text|>

В графики входят карточки с пригодным ID и датой. Доля ложных тревог считается от всех карточек в срезе, включая карточки без вердикта.
|>
|>
