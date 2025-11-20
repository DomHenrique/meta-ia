"""Smoke-test para `src.utils.ts_aggregator.resample_time_series`.

Executar localmente para verificar comportamento de agregação.
"""
from src.utils.ts_aggregator import resample_time_series


def main():
    # Dados de exemplo: 10 dias com variação simples
    sample = []
    from datetime import datetime, timedelta
    start = datetime(2025, 11, 1)
    for i in range(10):
        d = start + timedelta(days=i)
        sample.append({
            'date': d.strftime('%Y-%m-%d'),
            'impressions': 100 + i * 10,
            'clicks': 5 + i,
            'spend': 10.0 + i * 1.5,
            'ctr': 0.05 + i * 0.001,
            'cpc': 2.0 + i * 0.1
        })

    print('--- raw sample (first 3) ---')
    for row in sample[:3]:
        print(row)

    print('\n--- resample daily (should match original per-day sums) ---')
    daily = resample_time_series(sample, period='day')
    for row in daily[:3]:
        print(row)

    print('\n--- resample weekly ---')
    weekly = resample_time_series(sample, period='week')
    for row in weekly:
        print(row)

    print('\n--- resample monthly ---')
    monthly = resample_time_series(sample, period='month')
    for row in monthly:
        print(row)


if __name__ == '__main__':
    main()
