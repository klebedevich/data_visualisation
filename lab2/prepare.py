"""Восстановление компактной витрины из файла преподавателя."""
import pandas as pd
from pathlib import Path
import sys

df = pd.read_parquet(sys.argv[1])
assert df.pred_id.is_unique
assert (df.y_pred == (df.true_incident_proba >= .18)).all()
df = df[['Дата','Критичность','Flag_ValidLabel','y','y_pred','true_incident_proba']].copy()
df.columns = ['date','level','valid','y','pred','p']
df['month'] = df.date.astype(str).str[:7]
df['level'] = df.level.astype('string').fillna('Не указана')
df.to_parquet(Path(__file__).with_name('scores.parquet'),index=False)
