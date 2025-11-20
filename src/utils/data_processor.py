"""
Processador de dados para análise de campanhas
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

class DataProcessor:
    """Classe para processamento e análise de dados de campanhas"""
    
    def __init__(self):
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def process_campaigns_data(self, campaigns_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Processa dados brutos de campanhas"""
        try:
            df = pd.DataFrame(campaigns_data)
            
            if df.empty:
                return df
            
            # Conversões de tipos
            numeric_columns = ['spend', 'impressions', 'clicks', 'reach', 'ctr', 'cpc', 'cpm']
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            # Conversão de datas
            if 'created_time' in df.columns:
                df['created_time'] = pd.to_datetime(df['created_time'], errors='coerce')
            
            # Calcular métricas adicionais
            df = self._calculate_additional_metrics(df)
            
            return df
        
        except Exception as e:
            self.logger.error(f"Erro ao processar dados de campanhas: {e}")
            return pd.DataFrame()
    
    def _calculate_additional_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula métricas adicionais baseadas em dados reais"""
        try:
            # Frequency (calculado a partir de impressões e alcance reais)
            if 'impressions' in df.columns and 'reach' in df.columns:
                df['frequency'] = df['impressions'] / df['reach'].replace(0, 1)
            
            # Cost per thousand impressions (já deve vir da API, mas recalcula se necessário)
            if 'spend' in df.columns and 'impressions' in df.columns:
                if 'cpm' not in df.columns or df['cpm'].isna().any():
                    df['cpm'] = (df['spend'] / df['impressions'].replace(0, 1)) * 1000
            
            # Engagement rate (baseado em cliques reais)
            if 'clicks' in df.columns and 'impressions' in df.columns:
                df['engagement_rate'] = df['clicks'] / df['impressions'].replace(0, 1)
            
            # Nota: ROAS e revenue estimados foram removidos pois não são dados reais da API
            # Se necessário, devem ser buscados da API Meta Ads com campos específicos como 'actions',
            # 'action_values', etc., que requerem configuração adicional de eventos de conversão
            
            return df
        
        except Exception as e:
            self.logger.error(f"Erro ao calcular métricas adicionais: {e}")
            return df
    
    def analyze_performance_trends(self, time_series_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analisa tendências de performance"""
        try:
            df = pd.DataFrame(time_series_data)
            
            if df.empty:
                return {}
            
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
            
            # Calcular tendências
            trends = {}
            
            for metric in ['spend', 'impressions', 'clicks', 'ctr']:
                if metric in df.columns:
                    # Tendência linear simples
                    x = np.arange(len(df))
                    y = df[metric].values
                    
                    if len(y) > 1:
                        slope = np.polyfit(x, y, 1)[0]
                        trends[f'{metric}_trend'] = 'crescente' if slope > 0 else 'decrescente'
                        trends[f'{metric}_slope'] = slope
            
            # Métricas de resumo
            summary = {
                'total_days': len(df),
                'avg_daily_spend': df['spend'].mean() if 'spend' in df.columns else 0,
                'best_day': df.loc[df['clicks'].idxmax(), 'date'].strftime('%Y-%m-%d') if 'clicks' in df.columns and not df.empty else None,
                'worst_day': df.loc[df['clicks'].idxmin(), 'date'].strftime('%Y-%m-%d') if 'clicks' in df.columns and not df.empty else None
            }
            
            return {
                'trends': trends,
                'summary': summary
            }
        
        except Exception as e:
            self.logger.error(f"Erro na análise de tendências: {e}")
            return {}
    
    def calculate_audience_insights(self, audience_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calcula insights de audiência"""
        try:
            insights = {}
            
            # Análise de distribuição por idade
            if 'age_distribution' in audience_data:
                age_dist = audience_data['age_distribution']
                total_age = sum(age_dist.values())
                
                if total_age > 0:
                    # Faixa etária dominante
                    dominant_age = max(age_dist, key=age_dist.get)
                    insights['dominant_age_group'] = dominant_age
                    insights['dominant_age_percentage'] = (age_dist[dominant_age] / total_age) * 100
            
            # Análise de distribuição por gênero
            if 'gender_distribution' in audience_data:
                gender_dist = audience_data['gender_distribution']
                total_gender = sum(gender_dist.values())
                
                if total_gender > 0:
                    # Gênero dominante
                    dominant_gender = max(gender_dist, key=gender_dist.get)
                    insights['dominant_gender'] = dominant_gender
                    insights['dominant_gender_percentage'] = (gender_dist[dominant_gender] / total_gender) * 100
            
            return insights
        
        except Exception as e:
            self.logger.error(f"Erro no cálculo de insights de audiência: {e}")
            return {}

    def resample_time_series(self, time_series_data: List[Dict[str, Any]], period: str = 'day') -> List[Dict[str, Any]]:
        """Wrapper que delega para `src.utils.ts_aggregator.resample_time_series`.

        Mantém compatibilidade com quem usa `DataProcessor` enquanto a
        implementação permanece isolada para testes e reutilização.
        """
        try:
            from src.utils.ts_aggregator import resample_time_series as _resample
            return _resample(time_series_data, period=period)
        except Exception as e:
            self.logger.error(f"Erro ao reamostrar série temporal: {e}")
            return []
    
    def generate_recommendations(self, campaign_data: Dict[str, Any]) -> List[str]:
        """Gera recomendações baseadas nos dados da campanha"""
        recommendations = []
        
        try:
            # Análise de CTR
            ctr = campaign_data.get('ctr', 0)
            if ctr < 0.01:  # CTR menor que 1%
                recommendations.append("🎯 CTR baixo detectado. Considere revisar o público-alvo ou criativos.")
            elif ctr > 0.05:  # CTR maior que 5%
                recommendations.append("✅ Excelente CTR! Considere aumentar o orçamento desta campanha.")
            
            # Análise de CPC
            cpc = campaign_data.get('cpc', 0)
            if cpc > 5.0:  # CPC alto
                recommendations.append("💰 CPC elevado. Revise as palavras-chave e segmentação.")
            
            # Análise de gasto
            spend = campaign_data.get('spend', 0)
            impressions = campaign_data.get('impressions', 0)
            
            if spend > 1000 and impressions < 10000:
                recommendations.append("📊 Alto gasto com baixas impressões. Verifique a segmentação de audiência.")
            
            # Análise de status
            status = campaign_data.get('status', '')
            if status == 'PAUSED':
                recommendations.append("⏸️ Campanha pausada. Analise os motivos e considere reativar se a performance foi boa.")
            
            return recommendations
        
        except Exception as e:
            self.logger.error(f"Erro ao gerar recomendações: {e}")
            return ["❌ Erro ao gerar recomendações"]
    
    def export_to_csv(self, data: pd.DataFrame, filename: str) -> bool:
        """Exporta dados para CSV"""
        try:
            data.to_csv(filename, index=False, encoding='utf-8')
            return True
        except Exception as e:
            self.logger.error(f"Erro ao exportar CSV: {e}")
            return False
    
    def create_summary_report(self, campaigns_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Cria relatório resumo das campanhas"""
        try:
            df = self.process_campaigns_data(campaigns_data)
            
            if df.empty:
                return {}
            
            report = {
                'total_campaigns': len(df),
                'active_campaigns': len(df[df['status'] == 'ACTIVE']) if 'status' in df.columns else 0,
                'total_spend': df['spend'].sum() if 'spend' in df.columns else 0,
                'total_impressions': df['impressions'].sum() if 'impressions' in df.columns else 0,
                'total_clicks': df['clicks'].sum() if 'clicks' in df.columns else 0,
                'average_ctr': df['ctr'].mean() if 'ctr' in df.columns else 0,
                'average_cpc': df['cpc'].mean() if 'cpc' in df.columns else 0,
                'best_performing_campaign': df.loc[df['clicks'].idxmax(), 'campaign_name'] if 'clicks' in df.columns and 'campaign_name' in df.columns and not df.empty else 'N/A',
                'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return report
        
        except Exception as e:
            self.logger.error(f"Erro ao criar relatório resumo: {e}")
            return {}
