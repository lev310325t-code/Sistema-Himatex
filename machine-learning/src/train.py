"""Comparación reproducible de promedio y Random Forest con validación temporal.

Ejecutar desde machine-learning: python src/train.py --csv data/ventas.csv
Los registros deben representar un historial completo, no una muestra de ventas.
"""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

FEATURES = ['sku', 'month', 'lag1', 'lag2', 'lag3', 'mean3']


def make_model():
    transform = ColumnTransformer([('sku', OneHotEncoder(handle_unknown='ignore'), ['sku'])], remainder='passthrough')
    return Pipeline([('features', transform), ('regressor', RandomForestRegressor(n_estimators=150, max_depth=6, min_samples_leaf=2, random_state=42, n_jobs=-1))])


def dataset(path, start, end):
    raw = pd.read_csv(path, dtype={'sku': str})
    required = {'fecha', 'sku', 'cantidad'}
    if not required.issubset(raw.columns):
        raise ValueError('El CSV necesita las columnas fecha, sku y cantidad.')
    if raw.empty or raw[list(required)].isna().any().any():
        raise ValueError('CSV vacío o con campos obligatorios ausentes.')
    raw['fecha'] = pd.to_datetime(raw['fecha'], errors='raise')
    raw['cantidad'] = pd.to_numeric(raw['cantidad'], errors='raise')
    if (raw['cantidad'] < 0).any() or not np.isfinite(raw['cantidad']).all():
        raise ValueError('Las cantidades deben ser finitas y no negativas.')
    first_covered = pd.Period(start, freq='M')
    last_covered = pd.Period(end, freq='M')
    if first_covered > last_covered:
        raise ValueError('El periodo inicial no puede ser posterior al final.')
    cutoff = (last_covered + 1).to_timestamp()
    if cutoff > pd.Timestamp.today().normalize().replace(day=1):
        raise ValueError('Solo se admiten meses cerrados.')
    raw = raw[raw['fecha'] >= first_covered.to_timestamp()].copy()
    raw = raw[raw['fecha'] < cutoff].copy()
    raw['period'] = raw['fecha'].dt.to_period('M')
    rows = []
    for sku, part in raw.groupby('sku'):
        # Se descarta el primer mes porque podría ser parcial.
        first = max(first_covered, part['period'].min() + 1)
        last = cutoff.to_period('M') - 1
        periods = pd.period_range(first, last, freq='M')
        if len(periods) < 18:
            continue
        values = part.groupby('period')['cantidad'].sum().reindex(periods, fill_value=0)
        frame = pd.DataFrame({'sku': sku, 'period': periods.to_timestamp(), 'target': values.to_numpy()})
        frame['month'] = frame['period'].dt.month
        for lag in [1, 2, 3]:
            frame[f'lag{lag}'] = frame['target'].shift(lag)
        frame['mean3'] = frame['target'].shift(1).rolling(3).mean()
        rows.append(frame.dropna())
    if not rows:
        raise ValueError('No hay variantes con 18 meses cerrados después del primer mes. Necesitamos más historial completo.')
    return pd.concat(rows, ignore_index=True), raw, cutoff


def train(csv_path, out, start, end):
    data, raw, cutoff = dataset(csv_path, start, end)
    holdout = sorted(data['period'].unique())[-3:]
    predictions = []
    # Evaluación de un paso: se entrena con el pasado y se predice el mes siguiente.
    for period in holdout:
        past = data[data['period'] < period]
        future = data[data['period'] == period]
        if past.empty or future.empty:
            raise ValueError('Faltan registros para separar entrenamiento y evaluación.')
        model = make_model()
        model.fit(past[FEATURES], past['target'])
        result = future[['sku', 'period', 'target']].copy()
        result['baseline'] = future['mean3'].to_numpy()
        result['random_forest'] = np.maximum(0, model.predict(future[FEATURES]))
        predictions.append(result)
    evaluation = pd.concat(predictions, ignore_index=True)
    metrics = {name: {'MAE': float(mean_absolute_error(evaluation['target'], evaluation[name])),
                      'RMSE': float(np.sqrt(mean_squared_error(evaluation['target'], evaluation[name])))}
               for name in ['baseline', 'random_forest']}
    winner = min(metrics, key=lambda k: metrics[k]['MAE'])
    model = make_model()
    model.fit(data[FEATURES], data['target'])
    future_rows = []
    for sku in sorted(data['sku'].unique()):
        periods = pd.period_range(cutoff.to_period('M') - 3, cutoff.to_period('M') - 1)
        values = raw[raw['sku'] == sku].groupby('period')['cantidad'].sum().reindex(periods, fill_value=0).to_list()
        future_rows.append({'sku': sku, 'month': cutoff.month, 'lag1': values[-1], 'lag2': values[-2], 'lag3': values[-3], 'mean3': float(np.mean(values))})
    forecast = pd.DataFrame(future_rows)
    forecast['forecast'] = np.maximum(0, model.predict(forecast[FEATURES])) if winner == 'random_forest' else forecast['mean3']
    forecast['period'] = str(cutoff.date())
    out.mkdir(parents=True, exist_ok=True)
    evaluation.to_csv(out / 'evaluacion.csv', index=False)
    forecast[['sku', 'period', 'forecast']].to_csv(out / 'pronostico.csv', index=False)
    report = {'metrics': metrics, 'winner': winner, 'validation': '3 meses finales, origen móvil de un paso',
              'rows': len(data), 'variants': len(future_rows), 'trained_at': str(pd.Timestamp.now()),
              'limitations': 'Se pronostican ventas observadas. Agotamientos, datos faltantes y pedidos extraordinarios requieren revisión.'}
    (out / 'metricas.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    joblib.dump({'model': model, 'winner': winner, 'features': FEATURES, 'report': report}, out / 'modelo.joblib')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f'Resultados guardados en {out.resolve()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', type=Path, required=True)
    parser.add_argument('--start', required=True, help='Primer mes completo verificado YYYY-MM')
    parser.add_argument('--end', required=True, help='Último mes completo verificado YYYY-MM')
    parser.add_argument('--complete-history', action='store_true', help='Confirma que se revisó continuidad y que las ausencias son ventas cero')
    parser.add_argument('--out', type=Path, default=Path('results'))
    args = parser.parse_args()
    try:
        if not args.complete_history:
            raise ValueError('Verifica la continuidad antes de completar meses sin ventas. Luego utiliza --complete-history.')
        train(args.csv, args.out, args.start, args.end)
    except (ValueError, FileNotFoundError) as error:
        parser.exit(1, f'No se pudo entrenar: {error}\n')
