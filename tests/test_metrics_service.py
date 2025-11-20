from src.services.metrics_service import MetricsService
from datetime import datetime


class FakeCursor:
    def __init__(self, rows=None, single=None):
        self._rows = rows or []
        self._single = single

    def execute(self, sql, params=None):
        # no-op for test
        pass

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._single

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeConnection:
    def __init__(self, rows=None, single=None):
        self._rows = rows
        self._single = single

    def cursor(self):
        return FakeCursor(rows=self._rows, single=self._single)


def test_get_time_series_aggregated_and_aggregate_metrics():
    # Prepare fake rows matching the tuple format produced by the SQL
    period_dt = datetime(2025, 11, 1)
    rows = [
        (period_dt, 150, 7, 12.5, 0.05, 1.78),
    ]
    single = (220, 11, 27.5, 0.05, 2.5)

    conn = FakeConnection(rows=rows, single=single)
    svc = MetricsService(conn)

    ts = svc.get_time_series_aggregated(period='day')
    assert isinstance(ts, list)
    assert len(ts) == 1
    assert ts[0]['date'].startswith('2025-11-01')
    assert ts[0]['impressions'] == 150
    assert ts[0]['clicks'] == 7
    assert abs(ts[0]['spend'] - 12.5) < 1e-6

    agg = svc.get_aggregate_metrics()
    assert agg['total_impressions'] == 220
    assert agg['total_clicks'] == 11
    assert abs(agg['total_spend'] - 27.5) < 1e-6
