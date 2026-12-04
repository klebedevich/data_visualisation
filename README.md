# Интеллектуальный анализ и визуализация данных

Трек Python ML, Taipy GUI. В каталоге [lab1](lab1/) находится дашборд «Карточки SOC». [Теория и материалы для защиты](lab1/DEFENSE.md).

## Запуск лабораторной № 1

Требуется Python 3.12. Из корня репозитория:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r lab1/requirements.txt
python lab1/app.py --demo --host 127.0.0.1
```

Откройте `http://127.0.0.1:3000`. Кнопка «Применить фильтры» обновляет показатели, графики и выводы для выбранного периода и критичности.

Для запуска на данных курса положите `iavd_incidents_raw_target.parquet` или `iavd_1000_incidents_raw_target.parquet` в `lab1/data/` и уберите `--demo`. Если доступны оба файла, приложение выберет полный набор. Для явного выбора используйте `--data /путь/к/файлу.parquet`. Имя источника видно в интерфейсе. Каталог данных и виртуальное окружение исключены из Git.

Схему и число строк в полученном Parquet можно проверить из того же виртуального окружения:

```bash
python -c 'import sys; import pyarrow.parquet as pq; f = pq.ParquetFile(sys.argv[1]); print(f.schema_arrow); print("Строк:", f.metadata.num_rows)' lab1/data/iavd_incidents_raw_target.parquet
```

## Источники

Поля приложения сверены со словарём курса и схемами обоих Parquet. Приложение одногруппника использовано как ориентир. [Пример Taipy и отчёт](https://github.com/Lapoka/Analytics-and-data-visualisation/tree/main/ML-%D1%82%D1%80%D0%B5%D0%BA/SOC-Dashboard)

Полный набор, выборка, календарь, словарь и условия находятся в папке курса. В текущей облачной среде файлы скачаны в `lab1/data/`. [Материалы курса](https://disk.yandex.ru/d/waiZmiOzun8EZA)
