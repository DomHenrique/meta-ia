"""Helpers para agregação e reamostragem de séries temporais.

Esta função é intencionalmente simples e independente do restante do projeto
para facilitar testes unitários e reutilização (ex: em serviços web, jobs
assíncronos ou pipelines de dados).
"""
from typing import List, Dict, Any
import pandas as pd


def resample_time_series(time_series_data: List[Dict[str, Any]], period: str = 'day') -> List[Dict[str, Any]]:
    """Agrega uma lista de datapoints temporais por 'day', 'week' ou 'month'.

    Args:
        time_series_data: lista de dicts com chave 'date' e métricas numéricas
        period: 'day'|'week'|'month'

    Returns:
        Lista agregada de dicts com 'date', 'impressions', 'clicks', 'spend', 'ctr', 'cpc'
    """
    if not time_series_data:
        return []

    df = pd.DataFrame(time_series_data)
    if df.empty or 'date' not in df.columns:
        return []

    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df = df.set_index('date')

    freq_map = {'day': 'D', 'week': 'W', 'month': 'M'}
    freq = freq_map.get(period, 'D')

    agg = df.resample(freq).agg({
        'impressions': 'sum',
        'clicks': 'sum',
        'spend': 'sum',
        'ctr': 'mean',
        'cpc': 'mean'
    }).fillna(0)

    agg = agg.reset_index()
    result = []
    for _, row in agg.iterrows():
        result.append({
            'date': row['date'].strftime('%Y-%m-%d'),
            'impressions': int(row['impressions']),
            'clicks': int(row['clicks']),
            'spend': float(row['spend']),
            'ctr': float(row['ctr']),
            'cpc': float(row['cpc'])
        })

    return result
