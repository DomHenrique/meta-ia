"""
Serviço responsável por consultas de métricas e séries temporais.

Este módulo isola queries SQL e normalização de resultados, permitindo
testes e escalabilidade (caching, execução assíncrona) futuros.
"""
from typing import Optional, List, Dict, Any
import logging

class MetricsService:
    def __init__(self, connection):
        self.conn = connection
        self.logger = logging.getLogger(__name__)

    def get_time_series_aggregated(
        self,
        campaign_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = 'day'
    ) -> List[Dict[str, Any]]:
        """Retorna séries temporais agregadas por período (day, week, month).

        Normaliza a saída para uma lista de dicionários com chaves:
        'date', 'impressions', 'clicks', 'spend', 'ctr', 'cpc'.
        """
        if period not in ('day', 'week', 'month'):
            period = 'day'

        try:
            params: List[Any] = []
            where_clauses: List[str] = []

            if campaign_id:
                where_clauses.append('campaign_id = %s')
                params.append(campaign_id)
            if start_date:
                where_clauses.append('date_start >= %s')
                params.append(start_date)
            if end_date:
                where_clauses.append('date_start <= %s')
                params.append(end_date)

            where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''

            sql = f"""
            SELECT date_trunc('{period}', date_start) as period_start,
                   COALESCE(SUM(impressions), 0) as impressions,
                   COALESCE(SUM(clicks), 0) as clicks,
                   COALESCE(SUM(spend), 0) as spend,
                   CASE WHEN COALESCE(SUM(impressions), 0) > 0 THEN COALESCE(AVG(ctr), 0) ELSE 0 END as ctr,
                   CASE WHEN COALESCE(SUM(clicks), 0) > 0 THEN COALESCE(AVG(cpc), 0) ELSE 0 END as cpc
            FROM campaign_metrics
            {where_sql}
            GROUP BY period_start
            ORDER BY period_start
            """

            with self.conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()

            result: List[Dict[str, Any]] = []
            for r in rows:
                # suportar RealDictRow (dict-like) e tuple
                if hasattr(r, 'get'):
                    period_val = r.get('period_start')
                    impressions = r.get('impressions', 0)
                    clicks = r.get('clicks', 0)
                    spend = float(r.get('spend', 0.0) or 0.0)
                    ctr = float(r.get('ctr', 0.0) or 0.0)
                    cpc = float(r.get('cpc', 0.0) or 0.0)
                else:
                    period_val = r[0]
                    impressions = r[1] or 0
                    clicks = r[2] or 0
                    spend = float(r[3] or 0.0)
                    ctr = float(r[4] or 0.0)
                    cpc = float(r[5] or 0.0)

                date_str = period_val.strftime('%Y-%m-%d') if hasattr(period_val, 'strftime') else str(period_val)

                result.append({
                    'date': date_str,
                    'impressions': int(impressions),
                    'clicks': int(clicks),
                    'spend': spend,
                    'ctr': ctr,
                    'cpc': cpc
                })

            return result

        except Exception as e:
            self.logger.error(f"Erro ao buscar série temporal agregada: {e}")
            return []

    def get_aggregate_metrics(
        self,
        campaign_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Retorna métricas agregadas (soma) no período."""
        try:
            params: List[Any] = []
            where_clauses: List[str] = []

            if campaign_id:
                where_clauses.append('campaign_id = %s')
                params.append(campaign_id)
            if start_date:
                where_clauses.append('date_start >= %s')
                params.append(start_date)
            if end_date:
                where_clauses.append('date_start <= %s')
                params.append(end_date)

            where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''

            sql = f"""
            SELECT
                COALESCE(SUM(impressions), 0) as total_impressions,
                COALESCE(SUM(clicks), 0) as total_clicks,
                COALESCE(SUM(spend), 0) as total_spend,
                COALESCE(AVG(ctr), 0) as avg_ctr,
                COALESCE(AVG(cpc), 0) as avg_cpc
            FROM campaign_metrics
            {where_sql}
            """

            with self.conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()

            if not row:
                return {'total_impressions': 0, 'total_clicks': 0, 'total_spend': 0.0, 'avg_ctr': 0.0, 'avg_cpc': 0.0}

            if hasattr(row, 'get'):
                return {
                    'total_impressions': int(row.get('total_impressions', 0)),
                    'total_clicks': int(row.get('total_clicks', 0)),
                    'total_spend': float(row.get('total_spend', 0.0) or 0.0),
                    'avg_ctr': float(row.get('avg_ctr', 0.0) or 0.0),
                    'avg_cpc': float(row.get('avg_cpc', 0.0) or 0.0)
                }

            return {
                'total_impressions': int(row[0] or 0),
                'total_clicks': int(row[1] or 0),
                'total_spend': float(row[2] or 0.0),
                'avg_ctr': float(row[3] or 0.0),
                'avg_cpc': float(row[4] or 0.0)
            }

        except Exception as e:
            self.logger.error(f"Erro ao buscar métricas agregadas: {e}")
            return {'total_impressions': 0, 'total_clicks': 0, 'total_spend': 0.0, 'avg_ctr': 0.0, 'avg_cpc': 0.0}
