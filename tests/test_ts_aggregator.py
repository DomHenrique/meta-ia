from src.utils.ts_aggregator import resample_time_series
from datetime import datetime


def test_resample_daily_and_weekly():
    data = [
        {'date': '2025-11-01', 'impressions': 100, 'clicks': 5, 'spend': 10.0, 'ctr': 0.05, 'cpc': 2.0},
        {'date': '2025-11-01', 'impressions': 50, 'clicks': 2, 'spend': 2.5, 'ctr': 0.04, 'cpc': 1.25},
        {'date': '2025-11-02', 'impressions': 70, 'clicks': 4, 'spend': 5.0, 'ctr': 0.057, 'cpc': 1.25},
    ]

    daily = resample_time_series(data, period='day')
    assert len(daily) >= 2

    # Find 2025-11-01 aggregated row
    d1 = next((r for r in daily if r['date'] == '2025-11-01'), None)
    assert d1 is not None
    assert d1['impressions'] == 150
    assert d1['clicks'] == 7
    assert abs(d1['spend'] - 12.5) < 1e-6

    # Weekly aggregation should collapse into one or two weeks depending on data
    weekly = resample_time_series(data, period='week')
    assert isinstance(weekly, list)
    # weekly sums must be >= daily sums
    w_total_impr = sum(r['impressions'] for r in weekly)
    assert w_total_impr == 220
