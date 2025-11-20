"""Smoke-test para `src.services.metrics_service.MetricsService` usando conexão falsa.

Este script não precisa de Postgres — usa um fake cursor/connection para
simular resultados e validar normalização/formatos de saída.
"""
from datetime import datetime

from src.services.metrics_service import MetricsService


class FakeCursor:
    def __init__(self, rows=None, one=None):
        self._rows = rows or []
        self._one = one

    def execute(self, sql, params=()):
        # no-op: we already have rows prepared
        pass

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._one

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeConnection:
    def __init__(self, rows=None, one=None):
        self._rows = rows
        self._one = one

    def cursor(self):
        return FakeCursor(rows=self._rows, one=self._one)


def make_sample_rows():
    # Simulate two aggregated rows (period_start, impressions, clicks, spend, ctr, cpc)
    return [
        (datetime(2025, 11, 1), 100, 5, 12.5, 0.05, 2.5),
        (datetime(2025, 11, 2), 120, 6, 15.0, 0.05, 2.5),
    ]


def main():
    # Test time-series aggregated
    fake_conn = FakeConnection(rows=make_sample_rows())
    svc = MetricsService(fake_conn)
    ts = svc.get_time_series_aggregated(campaign_id='cmp_1', period='day')
    print('Time series aggregated (fake):')
    for r in ts:
        print(r)

    # Test aggregate metrics
    fake_one = (220, 11, 27.5, 0.05, 2.5)  # total_impressions, total_clicks, total_spend, avg_ctr, avg_cpc
    fake_conn2 = FakeConnection(one=fake_one)
    svc2 = MetricsService(fake_conn2)
    agg = svc2.get_aggregate_metrics(campaign_id='cmp_1')
    print('\nAggregate metrics (fake):')
    print(agg)


if __name__ == '__main__':
    main()
