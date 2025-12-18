"""
Funções de cache para o dashboard
"""
from datetime import datetime
import streamlit as st
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache para dados da API
@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_campaigns_data(_meta_api, date_range=None, status="Todas", objective="Todos"):
    """Busca dados de campanhas com cache"""
    logger.info("Iniciando busca de dados de campanhas...")
    logger.info(f"Parâmetros recebidos: date_range={date_range}, status={status}, objective={objective}")
    try:
        # 🔥 Ajuste: converter datetime.date -> datetime.datetime
        if date_range and isinstance(date_range, (list, tuple)):
            start, end = date_range
            if isinstance(start, datetime):
                start_dt = start
            else:
                start_dt = datetime.combine(start, datetime.min.time())

            if isinstance(end, datetime):
                end_dt = end
            else:
                end_dt = datetime.combine(end, datetime.max.time())

            date_range = (start_dt, end_dt)

        result = _meta_api.get_campaigns(date_range, status, objective)
        logger.info(f"Dados de campanhas obtidos com sucesso. Total: {len(result) if result else 0}")
        return result
    except Exception as e:
        logger.error(f"Erro ao buscar dados de campanhas: {e}")
        return []

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_campaign_details(_meta_api, campaign_id):
    """Busca detalhes de uma campanha com cache"""
    return _meta_api.get_campaign_details(campaign_id)

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_campaign_time_series(_meta_api, campaign_id, breakdowns=None):
    """Busca dados temporais de uma campanha com cache"""
    return _meta_api.get_campaign_time_series(campaign_id, breakdowns)

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_audience_insights(_meta_api, campaign_id):
    """Busca insights de audiência com cache"""
    return _meta_api.get_audience_insights(campaign_id)

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_segmentation_options(_meta_api):
    """Obtém opções de segmentação para filtros"""
    # Opções padrão de segmentação baseadas nos dados simulados
    segmentation_options = {
        'platforms': ['Todas', 'facebook', 'instagram'],
        'age_groups': ['Todas', '18-24', '25-34', '35-44', '45-54', '55-64'],
        'genders': ['Todos', 'male', 'female'],
        'devices': ['Todos', 'mobile', 'desktop'],
        'regions': ['Todas', 'SP', 'RJ', 'MG', 'Outros']
    }
    
    # Se a API estiver disponível, tentar obter opções reais
    try:
        # Esta é uma implementação básica, você pode querer aprimorá-la
        # com base nos dados reais da API
        pass
    except Exception as e:
        logger.warning(f"Não foi possível obter opções de segmentação da API: {e}")
    
    return segmentation_options

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_campaign_plans(_db_manager, user_id):
    """Busca planos de campanha do usuário com cache"""
    if _db_manager and user_id:
        try:
            return _db_manager.get_user_campaign_plans(user_id)
        except Exception as e:
            logger.error(f"Erro ao buscar planos de campanha: {e}")
            return []
    return []

@st.cache_data(ttl=300)  # Cache de 5 minutos
def get_campaign_plan_by_id(_db_manager, plan_id):
    """Busca um plano de campanha específico por ID com cache"""
    if _db_manager and plan_id:
        try:
            return _db_manager.get_campaign_plan(plan_id)
        except Exception as e:
            logger.error(f"Erro ao buscar plano de campanha por ID: {e}")
            return None
    return None

def clear_cache():
    """Limpa todos os caches"""
    st.cache_data.clear()
    st.cache_resource.clear()

# Nova função para obter dados agregados por objetivo
@st.cache_data(ttl=300)
def get_objective_summary(_meta_api, date_range=None, status="Todas", objective="Todos"):
    """Obtém sumário agregado por objetivo"""
    campaigns_data = get_campaigns_data(_meta_api, date_range, status, objective)
    if not campaigns_data:
        return []
    
    try:
        import pandas as pd
        df = pd.DataFrame(campaigns_data)
        if 'objective' in df.columns:
            summary = df.groupby('objective').agg({
                'spend': 'sum',
                'impressions': 'sum',
                'clicks': 'sum',
                'conversions': 'sum'
            }).reset_index()
            return summary.to_dict('records')
    except Exception as e:
        logger.error(f"Erro ao gerar sumário por objetivo: {e}")
    return []