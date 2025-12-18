"""
Meta Ads Campaign Analyzer - Main Streamlit Application
Aplicação principal para visualização e análise de campanhas Meta Ads
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
from typing import Dict, List, Optional
from pathlib import Path
import json
import re

# Importações locais
from src.auth.jwt_auth import JWTAuth
from src.database.db_manager import DatabaseManager
from src.api.meta_ads_api import MetaAdsAPI
from src.api.audience_search import AudienceSearch
from src.chat.webhook_chat import WebhookChat
from src.agents.interface import LangGraphChatInterface
from src.utils.data_processor import DataProcessor
from src.config.settings import Settings
from src.storage.minio_storage import MinIOStorage
from src.services.assemblyai_service import AssemblyAIService
from src.services.assemblyai_webhook_handler import AssemblyAIWebhookHandler
from src.services.assemblyai_retry_service import AssemblyAIRetryService
from src.agents.nodes.creative_analyzer_agent import CreativeAnalyzerAgent
from src.agents.tools.audience_tools import initialize_audience_tools
from src.agents.tools.campaign_tools import initialize_tools
from src.agents.tools.ad_tools import initialize_ad_tools
import uuid

# Configuração da página
st.set_page_config(
    page_title="Meta Ads Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicialização de componentes
@st.cache_resource
def init_components():
    """Inicializa componentes principais da aplicação"""
    settings = Settings()
    db_manager = DatabaseManager(settings.DATABASE_URL)
    db_manager.create_tables()
    jwt_auth = JWTAuth(settings.JWT_SECRET_KEY)
    
    # Inicializar Meta API com account ID selecionado se disponível
    meta_api = MetaAdsAPI(
        access_token=settings.META_ACCESS_TOKEN,
        selected_account_id=settings.META_SELECTED_ACCOUNT_ID
    )
    initialize_audience_tools(meta_api)
    initialize_tools(meta_api)
    initialize_ad_tools(meta_api)
    
    data_processor = DataProcessor()
    
    # Inicializar LangGraphChatInterface se OpenAI estiver configurado
    langgraph_chat = None
    if settings.OPENAI_API_KEY:
        try:
            langgraph_chat = LangGraphChatInterface(meta_api=meta_api, db_manager=db_manager)
        except Exception as e:
            st.warning(f"⚠️ Erro ao inicializar LangGraph Chat: {e}. Usando WebhookChat como fallback.")
    
    # Inicializar WebhookChat como fallback
    webhook_chat = WebhookChat(settings.WEBHOOK_URL)
    
    # Inicializar MinIO Storage se configurado
    minio_storage = None
    if settings.MINIO_ENDPOINT and settings.MINIO_ACCESS_KEY and settings.MINIO_SECRET_KEY:
        try:
            minio_storage = MinIOStorage(
                endpoint=settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
                region=settings.MINIO_REGION,
                bucket_name=settings.MINIO_BUCKET_NAME
            )
        except Exception as e:
            st.error(f"Erro ao inicializar MinIO: {e}")
    
    # Inicializar AssemblyAI Service se configurado
    assemblyai_service = None
    if settings.ASSEMBLYAI_API_KEY:
        try:
            assemblyai_service = AssemblyAIService(
                api_key=settings.ASSEMBLYAI_API_KEY,
                webhook_url=settings.ASSEMBLYAI_WEBHOOK_URL
            )
        except Exception as e:
            st.warning(f"⚠️ Erro ao inicializar AssemblyAI: {e}")
    
    # Inicializar Creative Analyzer Agent se OpenAI estiver configurado
    creative_analyzer = None
    if settings.OPENAI_API_KEY:
        try:
            creative_analyzer = CreativeAnalyzerAgent()
        except Exception as e:
            st.warning(f"⚠️ Erro ao inicializar Creative Analyzer: {e}")
    
    # Inicializar Webhook Handler para AssemblyAI
    assemblyai_webhook_handler = None
    assemblyai_retry_service = None
    if settings.ASSEMBLYAI_API_KEY:
        try:
            assemblyai_webhook_handler = AssemblyAIWebhookHandler(
                db_manager=db_manager,
                webhook_secret=settings.ASSEMBLYAI_WEBHOOK_SECRET
            )
            
            # Inicializar serviço de retry se AssemblyAI service estiver disponível
            if assemblyai_service:
                assemblyai_retry_service = AssemblyAIRetryService(
                    db_manager=db_manager,
                    assemblyai_service=assemblyai_service,
                    max_retries=3
                )
        except Exception as e:
            st.warning(f"⚠️ Erro ao inicializar AssemblyAI Webhook Handler: {e}")
    
    return {
        'settings': settings,
        'db_manager': db_manager,
        'jwt_auth': jwt_auth,
        'meta_api': meta_api,
        'langgraph_chat': langgraph_chat,
        'webhook_chat': webhook_chat,
        'data_processor': data_processor,
        'minio_storage': minio_storage,
        'assemblyai_service': assemblyai_service,
        'assemblyai_webhook_handler': assemblyai_webhook_handler,
        'assemblyai_retry_service': assemblyai_retry_service,
        'creative_analyzer': creative_analyzer
    }


def _render_selected_account_header(components: Dict):
    """Renderiza o nome da conta de anúncios selecionada como subheader (H3).

    Procura a conta em `st.session_state.selected_ad_account` ou via API.
    """
    try:
        acct = st.session_state.get('selected_ad_account')
        name = None
        if acct and isinstance(acct, dict):
            name = acct.get('name')
        if not name and components.get('meta_api'):
            try:
                accounts = components['meta_api'].get_ad_accounts()
                sel_id = components['meta_api'].selected_account_id or components['settings'].META_SELECTED_ACCOUNT_ID
                for a in accounts:
                    if a.get('id') and sel_id and (sel_id in a.get('id') or a.get('id') in str(sel_id)):
                        name = a.get('name')
                        break
            except Exception:
                name = None

        if name:
            st.subheader(f"Conta de Anúncios: {name}")
    except Exception:
        pass


def _get_current_ad_account_id(components: Dict) -> Optional[str]:
    """Retorna o ad account id atualmente selecionado na sessão (normalizado sem 'act_')."""
    try:
        acct = st.session_state.get('selected_ad_account')
        if acct and isinstance(acct, dict):
            aid = acct.get('id')
            if aid and isinstance(aid, str) and aid.startswith('act_'):
                return aid.replace('act_', '')
            return aid

        # fallback para meta_api.selected_account_id ou settings
        if components.get('meta_api') and getattr(components['meta_api'], 'selected_account_id', None):
            aid = components['meta_api'].selected_account_id
            if aid and isinstance(aid, str) and aid.startswith('act_'):
                return aid.replace('act_', '')
            return aid

        if components.get('settings') and getattr(components['settings'], 'META_SELECTED_ACCOUNT_ID', None):
            aid = components['settings'].META_SELECTED_ACCOUNT_ID
            if aid and isinstance(aid, str) and aid.startswith('act_'):
                return aid.replace('act_', '')
            return aid

        return None
    except Exception:
        return None

def main():
    """Função principal da aplicação"""
    components = init_components()
    
    # Sidebar para navegação
    st.sidebar.title("🚀 Meta Ads Analyzer")
    # Seletor de Conta de Anúncios
    try:
        accounts = components['meta_api'].get_ad_accounts() if components.get('meta_api') else []
    except Exception:
        accounts = []

    if 'selected_ad_account' not in st.session_state:
        sel = None
        if components['settings'].META_SELECTED_ACCOUNT_ID:
            for a in accounts:
                aid = a.get('id')
                if aid and (components['settings'].META_SELECTED_ACCOUNT_ID in aid or aid in components['settings'].META_SELECTED_ACCOUNT_ID):
                    sel = a
                    break
        if not sel and accounts:
            sel = accounts[0]
        st.session_state.selected_ad_account = sel

    if accounts:
        selected = st.sidebar.selectbox(
            "Conta de Anúncios",
            options=accounts,
            format_func=lambda x: x.get('name', str(x)),
            index=next((i for i,a in enumerate(accounts) if a==st.session_state.selected_ad_account), 0)
        )

        if selected:
            st.session_state.selected_ad_account = selected
            selected_id = selected.get('id')
            if selected_id and selected_id.startswith('act_'):
                normalized = selected_id.replace('act_', '')
            else:
                normalized = selected_id
            try:
                components['meta_api'].selected_account_id = normalized
                components['settings'].META_SELECTED_ACCOUNT_ID = normalized
            except Exception:
                pass
    else:
        st.sidebar.info("Nenhuma conta de anúncios encontrada para o token configurado.")

    # Verificação de autenticação
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    if not st.session_state.authenticated:
        show_login_page(components['jwt_auth'])
        return
    
    # Menu principal
    page = st.sidebar.selectbox(
        "Navegação",
        ["Dashboard", "Campanhas", "Análise Detalhada", "Upload de Arquivos", "Chat Assistant", "Planejador de Campanhas", "Configurações"]
    )
    
    # Roteamento de páginas
    if page == "Dashboard":
        show_dashboard(components)
    elif page == "Campanhas":
        show_campaigns(components)
    elif page == "Análise Detalhada":
        show_detailed_analysis(components)
    elif page == "Upload de Arquivos":
        show_file_upload(components)
    elif page == "Chat Assistant":
        show_chat_assistant(components)
    elif page == "Planejador de Campanhas":
        show_campaign_planner(components)
    elif page == "Configurações":
        show_settings(components)

def show_login_page(jwt_auth: JWTAuth):
    """Página de login"""
    st.title("🔐 Login - Meta Ads Analyzer")
    
    with st.form("login_form"):
        username = st.text_input("Usuário")
        password = st.text_input("Senha", type="password")
        submit = st.form_submit_button("Entrar")
        
        if submit:
            if jwt_auth.authenticate_user(username, password):
                st.session_state.authenticated = True
                st.session_state.username = username
                st.success("Login realizado com sucesso!")
                st.rerun()
            else:
                st.error("Credenciais inválidas!")
                
                
                ############# Dashboards

def show_dashboard(components: Dict):
    """Dashboard principal com métricas gerais"""
    st.title("📊 Dashboard - Meta Ads")
    _render_selected_account_header(components)
    
    # Filtro de período
    st.subheader("📅 Período de Análise")
    col_date1, col_date2 = st.columns(2)
    
    with col_date1:
        start_date = st.date_input(
            "Data Inicial",
            value=datetime.now() - timedelta(days=30),
            max_value=datetime.now(),
            help="Selecione a data inicial do período de análise"
        )
    
    with col_date2:
        end_date = st.date_input(
            "Data Final",
            value=datetime.now(),
            max_value=datetime.now(),
            help="Selecione a data final do período de análise"
        )
    
    # Converter date para datetime
    start_datetime = datetime.combine(start_date, datetime.min.time()) if isinstance(start_date, type(datetime.now().date())) else start_date
    end_datetime = datetime.combine(end_date, datetime.max.time()) if isinstance(end_date, type(datetime.now().date())) else end_date
    
    # Validar datas
    if start_datetime > end_datetime:
        st.error("⚠️ A data inicial deve ser anterior à data final!")
        return
    
    st.divider()
    
    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    
    # Buscar dados das campanhas com período selecionado
    current_ad_account = _get_current_ad_account_id(components)
    campaigns_data = components['meta_api'].get_campaigns_summary(
        ad_account_id=current_ad_account,
        start_date=start_datetime,
        end_date=end_datetime
    )
    
    if not campaigns_data:
        st.warning("⚠️ Nenhuma campanha encontrada. Verifique se:")
        st.write("- O Access Token está configurado corretamente no arquivo .env")
        st.write("- O token tem as permissões necessárias (ads_read, ads_management)")
        st.write("- Existem campanhas ativas na sua conta Meta Ads")
        st.write("- A conexão com a API está funcionando")
        return
    
    if campaigns_data:
        processed_data = components['data_processor'].process_campaigns_data(campaigns_data)
        
        # Buscar dados comparativos da API com período selecionado
        comparison_data = components['meta_api'].get_insights_comparison(
            ad_account_id=current_ad_account,
            start_date=start_datetime,
            end_date=end_datetime
        )
        campaigns_comparison = components['meta_api'].get_campaigns_count_comparison(
            ad_account_id=current_ad_account,
            start_date=start_datetime,
            end_date=end_datetime
        )
        
        variations = comparison_data.get('variations', {})
        campaigns_variation = campaigns_comparison.get('variation', 0)
        
        with col1:
            delta_campaigns = f"+{campaigns_variation}" if campaigns_variation > 0 else f"{campaigns_variation}" if campaigns_variation < 0 else None
            st.metric(
                "Total de Campanhas",
                len(processed_data),
                delta=delta_campaigns
            )
        
        with col2:
            total_spend = processed_data['spend'].sum() if 'spend' in processed_data.columns else 0
            spend_variation = variations.get('spend', 0)
            delta_spend = f"+{spend_variation:.1f}%" if spend_variation > 0 else f"{spend_variation:.1f}%" if spend_variation < 0 else None
            st.metric(
                "Gasto Total",
                f"R$ {total_spend:,.2f}",
                delta=delta_spend
            )
        
        with col3:
            avg_ctr = processed_data['ctr'].mean() if 'ctr' in processed_data.columns else 0
            ctr_variation = variations.get('ctr', 0)
            delta_ctr = f"+{ctr_variation:.2f}%" if ctr_variation > 0 else f"{ctr_variation:.2f}%" if ctr_variation < 0 else None
            st.metric(
                "CTR Médio",
                f"{avg_ctr:.2%}",
                delta=delta_ctr
            )
        
        with col4:
            total_impressions = processed_data['impressions'].sum() if 'impressions' in processed_data.columns else 0
            impressions_variation = variations.get('impressions', 0)
            delta_impressions = f"+{impressions_variation:.1f}%" if impressions_variation > 0 else f"{impressions_variation:.1f}%" if impressions_variation < 0 else None
            st.metric(
                "Impressões Totais",
                f"{total_impressions:,}",
                delta=delta_impressions
            )
        
        # Gráficos
        st.subheader("📈 Performance das Campanhas")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Gráfico de gastos por campanha
            fig_spend = px.bar(
                processed_data.head(10),
                x='campaign_name',
                y='spend',
                title="Top 10 Campanhas por Gasto",
                color='spend',
                color_continuous_scale='Blues'
            )
            fig_spend.update_xaxes(tickangle=45)
            st.plotly_chart(fig_spend, width='stretch')
        
        with col2:
            # Gráfico de CTR vs CPC
            fig_scatter = px.scatter(
                processed_data,
                x='cpc',
                y='ctr',
                size='impressions',
                color='spend',
                title="CTR vs CPC (tamanho = impressões)",
                hover_data=['campaign_name']
            )
            st.plotly_chart(fig_scatter, width='stretch')

def show_campaigns(components: Dict):
    """Página de listagem e gestão de campanhas"""
    st.title("🎯 Campanhas Meta Ads")
    _render_selected_account_header(components)
    
    # Filtros
    col1, col2, col3 = st.columns(3)
    
    with col1:
        date_range = st.date_input(
            "Período",
            value=(datetime.now() - timedelta(days=30), datetime.now()),
            max_value=datetime.now()
        )
    
    with col2:
        status_filter = st.selectbox(
            "Status",
            ["Todas", "Ativas", "Pausadas", "Finalizadas"]
        )
    
    with col3:
        objective_filter = st.selectbox(
            "Objetivo",
            ["Todos", "CONVERSIONS", "TRAFFIC", "REACH", "BRAND_AWARENESS"]
        )
    
    # Filtro adicional
    hide_zero_impressions = st.checkbox("Ocultar campanhas sem impressões", value=True)
    
    # Buscar e exibir campanhas
    current_ad_account = _get_current_ad_account_id(components)
    campaigns = components['meta_api'].get_campaigns(
        date_range=date_range,
        status=status_filter,
        objective=objective_filter,
        ad_account_id=current_ad_account
    )
    
    if campaigns:
        df_campaigns = pd.DataFrame(campaigns)
        
        # Aplicar filtro de impressões zero
        if hide_zero_impressions and 'impressions' in df_campaigns.columns:
            df_campaigns = df_campaigns[df_campaigns['impressions'] > 0]
        
        # Tabela de campanhas
        st.subheader("📋 Lista de Campanhas")
        
        # Configurar colunas para exibição
        display_columns = ['campaign_name', 'status', 'objective', 'spend', 'impressions', 'clicks', 'ctr', 'cpc']
        
        if all(col in df_campaigns.columns for col in display_columns):
            st.dataframe(
                df_campaigns[display_columns],
                use_container_width=True,
                column_config={
                    "spend": st.column_config.NumberColumn("Gasto", format="R$ %.2f"),
                    "ctr": st.column_config.NumberColumn("CTR", format="%.2%"),
                    "cpc": st.column_config.NumberColumn("CPC", format="R$ %.2f"),
                    "impressions": st.column_config.NumberColumn("Impressões", format="%d"),
                    "clicks": st.column_config.NumberColumn("Cliques", format="%d")
                }
            )
        else:
            st.dataframe(df_campaigns, use_container_width=True)

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict

def show_detailed_analysis(components: Dict):
    """Página de análise detalhada enriquecida"""
    st.title("🔍 Análise Detalhada de Campanha")
    
    # Renderiza cabeçalho (assumindo que essas funções auxiliares existem no seu código)
    _render_selected_account_header(components)
    current_ad_account = _get_current_ad_account_id(components)
    
    
    # Busca campanhas (mesma função da página Campanhas, filtrando apenas com impressões)
    with st.spinner("Carregando lista de campanhas..."):
        all_campaigns = components['meta_api'].get_campaigns(ad_account_id=current_ad_account)
        # Filtrar apenas campanhas com impressões > 0
        campaigns = [c for c in all_campaigns if c.get('impressions', 0) > 0]
    
    
    if not campaigns:
        st.warning("⚠️ Nenhuma campanha com impressões encontrada nesta conta.")
        st.info("💡 As campanhas precisam ter gerado impressões para aparecer na análise detalhada.")
        # Ainda mostrar a biblioteca de públicos mesmo sem campanhas
    else:
        # Seletor de Campanha
        selected_campaign = st.selectbox(
            "Selecione uma campanha para análise profunda:",
            campaigns,
            format_func=lambda x: f"{x.get('campaign_name', 'Sem nome')} ({x.get('status', 'Unknown')})"
        )
        
        if selected_campaign:
            campaign_id = selected_campaign['id']
            
            # --- 1. CARREGAMENTO DOS DADOS ---
            with st.spinner("Processando inteligência da campanha..."):
                # Dados temporais (Daily breakdowns)
                time_series_data = components['meta_api'].get_campaign_time_series(campaign_id)
                # Dados de Audiência
                audience_data = components['meta_api'].get_audience_insights(campaign_id)


            if not time_series_data:
                st.warning("⚠️ Não há dados históricos suficientes para esta campanha.")
                st.info("💡 A campanha pode ser muito recente ou não ter gerado impressões ainda.")
            else:
                # Preparação do DataFrame
                df_time = pd.DataFrame(time_series_data)
                df_time['date'] = pd.to_datetime(df_time['date'])
                
                # --- 2. CARDS DE KPI (RESUMO) ---
                st.subheader("📊 Resumo de Performance (Período Selecionado)")
                
                # Cálculos de Totais e Médias baseados no DataFrame temporal
                total_spend = df_time['spend'].sum()
                total_clicks = df_time['clicks'].sum()
                total_imp = df_time['impressions'].sum()
                avg_cpc = total_spend / total_clicks if total_clicks > 0 else 0
                avg_ctr = (total_clicks / total_imp * 100) if total_imp > 0 else 0
                avg_cpm = (total_spend / total_imp * 1000) if total_imp > 0 else 0

                kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
                kpi1.metric("Gasto Total", f"R$ {total_spend:,.2f}")
                kpi2.metric("Impressões", f"{total_imp:,}")
                kpi3.metric("Cliques", f"{total_clicks:,}")
                kpi4.metric("CTR Médio", f"{avg_ctr:.2f}%")
                kpi5.metric("CPC Médio", f"R$ {avg_cpc:.2f}")
                
                st.divider()

                # --- 3. ANÁLISE TEMPORAL INTERATIVA ---
                st.subheader("📅 Evolução Temporal Interativa")
            
                col_ctrl1, col_ctrl2 = st.columns(2)
                with col_ctrl1:
                    metric_left = st.selectbox("Eixo Esquerdo (Barras)", 
                                             ['spend', 'impressions', 'clicks'], 
                                             index=0,
                                             format_func=lambda x: x.upper())
                with col_ctrl2:
                    metric_right = st.selectbox("Eixo Direito (Linha)", 
                                              ['ctr', 'cpc', 'cpm', 'reach'], 
                                              index=0,
                                              format_func=lambda x: x.upper())

                # Criação do Gráfico Combinado (Barra + Linha)
                fig_dual = go.Figure()

                # Trace 1: Barras (Métrica de Volume)
                fig_dual.add_trace(go.Bar(
                    x=df_time['date'],
                    y=df_time[metric_left],
                    name=metric_left.upper(),
                    marker_color='#3b5998', # Azul Facebook
                    opacity=0.6,
                    yaxis='y'
                ))

                # Trace 2: Linha (Métrica de Eficiência)
                fig_dual.add_trace(go.Scatter(
                    x=df_time['date'],
                    y=df_time[metric_right],
                    name=metric_right.upper(),
                    mode='lines+markers',
                    line=dict(width=3, color='#e91e63'), # Rosa destaque
                    yaxis='y2'
                ))

                fig_dual.update_layout(
                    title=f"Correlação: {metric_left.upper()} vs {metric_right.upper()}",
                    xaxis_title="Data",
                    yaxis=dict(title=metric_left.upper(), side="left", showgrid=False),
                    yaxis2=dict(title=metric_right.upper(), side="right", overlaying="y", showgrid=True),
                    hovermode='x unified',
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig_dual, use_container_width=True)

                # --- 4. ANÁLISE DE SAZONALIDADE (DIA DA SEMANA) ---
                # Recurso extra: Analisar qual dia da semana performa melhor
                st.subheader("📆 Performance por Dia da Semana")
            
                # Criar coluna dia da semana
                df_time['day_name'] = df_time['date'].dt.day_name()
                # Mapear para português e ordenar
                week_map = {'Monday': 'Seg', 'Tuesday': 'Ter', 'Wednesday': 'Qua', 'Thursday': 'Qui', 
                           'Friday': 'Sex', 'Saturday': 'Sáb', 'Sunday': 'Dom'}
                df_time['day_pt'] = df_time['day_name'].map(week_map)
            
                # Agrupar dados
                df_week = df_time.groupby('day_pt').agg({
                    'spend': 'mean',
                    'ctr': 'mean',
                    'cpc': 'mean',
                    'clicks': 'sum'
                }).reindex(['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']) # Ordenar dias

                col_week1, col_week2 = st.columns(2)
            
                with col_week1:
                    # Heatmap de CTR por dia
                    fig_week = px.bar(
                        df_week, 
                        y='ctr', 
                        title="Média de CTR por Dia da Semana",
                        labels={'ctr': 'CTR Médio (%)', 'index': 'Dia'},
                        color='ctr',
                        color_continuous_scale='Viridis'
                    )
                    st.plotly_chart(fig_week, use_container_width=True)
                
                with col_week2:
                     # Custo por dia
                    fig_week_cpc = px.bar(
                        df_week, 
                        y='cpc', 
                        title="Custo por Clique (CPC) Médio por Dia",
                        labels={'cpc': 'CPC Médio (R$)', 'index': 'Dia'},
                        color='cpc',
                        color_continuous_scale='RdBu_r' # Vermelho é caro, Azul é barato
                    )
                    st.plotly_chart(fig_week_cpc, use_container_width=True)

                # --- 5. ANÁLISE DE AUDIÊNCIA ---
                st.subheader("👥 Perfil da Audiência")
                if audience_data:
                    col_aud1, col_aud2 = st.columns(2)
                
                    with col_aud1:
                        # Idade
                        age_data = audience_data.get('age_distribution', {})
                        if age_data:
                            df_age = pd.DataFrame(list(age_data.items()), columns=['Idade', 'Impressões'])
                            # Ordenar faixas etárias se possível
                            fig_age = px.pie(
                                df_age, 
                                values='Impressões', 
                                names='Idade', 
                                hole=0.4, # Donut chart é mais moderno
                                title="Distribuição por Faixa Etária"
                            )
                            fig_age.update_traces(textposition='inside', textinfo='percent+label')
                            st.plotly_chart(fig_age, use_container_width=True)
                
                    with col_aud2:
                        # Gênero
                        gender_data = audience_data.get('gender_distribution', {})
                        if gender_data:
                            df_gender = pd.DataFrame(list(gender_data.items()), columns=['Gênero', 'Impressões'])
                            fig_gender = px.bar(
                                df_gender, 
                                x='Gênero', 
                                y='Impressões', 
                                color='Gênero',
                                title="Distribuição por Gênero",
                                text_auto='.2s'
                            )
                            st.plotly_chart(fig_gender, use_container_width=True)

                # --- 6. TABELA DE DADOS BRUTOS ---
                with st.expander("Ver dados brutos diários"):
                    st.dataframe(
                        df_time[['date', 'spend', 'impressions', 'clicks', 'ctr', 'cpc', 'cpm']].sort_values('date', ascending=False),
                        use_container_width=True,
                        column_config={
                            "date": "Data",
                            "spend": st.column_config.NumberColumn("Gasto", format="R$ %.2f"),
                            "ctr": st.column_config.NumberColumn("CTR", format="%.2f%%"),
                            "cpc": st.column_config.NumberColumn("CPC", format="R$ %.2f"),
                        }
                    )

    # --- 7. BIBLIOTECA DE PÚBLICOS ---
    st.divider()
    st.subheader("📚 Biblioteca de Públicos da Conta")
    
    audience_search = AudienceSearch(components['meta_api'])
    
    with st.spinner("Carregando biblioteca de públicos..."):
        all_audiences = audience_search.get_all_audiences(current_ad_account)
        
    tab_custom, tab_saved = st.tabs(["Públicos Personalizados", "Públicos Salvos"])
    
    with tab_custom:
        custom = all_audiences.get('custom_audiences', [])
        if custom:
            df_custom = pd.DataFrame(custom)
            # Selecionar colunas relevantes
            cols = ['name', 'id', 'approximate_count', 'subtype', 'time_updated']
            # Filtrar colunas existentes
            cols = [c for c in cols if c in df_custom.columns]
            
            st.dataframe(
                df_custom[cols], 
                use_container_width=True,
                column_config={
                    "name": "Nome",
                    "id": "ID",
                    "approximate_count": "Tamanho Aprox.",
                    "subtype": "Subtipo",
                    "time_updated": "Atualizado em"
                }
            )
        else:
            st.info("Nenhum público personalizado encontrado.")
            
    with tab_saved:
        saved = all_audiences.get('saved_audiences', [])
        if saved:
            df_saved = pd.DataFrame(saved)
            cols = ['name', 'id', 'sentence_lines']
            cols = [c for c in cols if c in df_saved.columns]
            
            st.dataframe(
                df_saved[cols], 
                use_container_width=True,
                column_config={
                    "name": "Nome",
                    "id": "ID",
                    "sentence_lines": "Detalhes"
                }
            )
        else:
            st.info("Nenhum público salvo encontrado.")

# Funções auxiliares Mock (apenas para o código não quebrar se você copiar e colar direto para testar)
# No seu código real, mantenha as suas originais.
def _render_selected_account_header(components):
    pass 

def _get_current_ad_account_id(components):
    # Retorna o ID da conta configurado na API
    return components['meta_api'].get_ad_account_id()

def show_file_upload(components: Dict):
    """Página de upload de arquivos para MinIO"""
    st.title("📤 Upload de Arquivos")
    _render_selected_account_header(components)
    
    minio_storage = components.get('minio_storage')
    
    if not minio_storage:
        st.warning("⚠️ MinIO não configurado. Configure as credenciais no arquivo .env")
        st.info("""
        Para configurar o MinIO, adicione as seguintes variáveis no arquivo `.env`:
        - MINIO_ENDPOINT (ex: localhost:9000)
        - MINIO_ACCESS_KEY
        - MINIO_SECRET_KEY
        - MINIO_SECURE (True/False)
        - MINIO_BUCKET_NAME (opcional, padrão: meta-ads-analyzer)
        """)
        return
    
    # Testar conexão
    if st.button("🔍 Testar Conexão MinIO"):
        if minio_storage.test_connection():
            st.success("✅ Conexão com MinIO estabelecida!")
        else:
            st.error("❌ Erro na conexão com MinIO")
    
    st.divider()
    
    # Seção de upload
    st.subheader("📁 Upload de Arquivo")
    
    # Seleção de pasta
    col1, col2 = st.columns(2)
    
    with col1:
        folder_structure = st.selectbox(
            "Estrutura de Pasta",
            [
                "uploads/",
                "uploads/reports/",
                "uploads/campaigns/",
                "uploads/exports/",
                "custom/"
            ],
            help="Selecione a pasta onde o arquivo será armazenado"
        )
    
    with col2:
        custom_folder = ""
        if folder_structure == "custom/":
            custom_folder = st.text_input(
                "Pasta Personalizada",
                placeholder="ex: uploads/2024/01/",
                help="Digite o caminho da pasta (sem barra inicial)"
            )
    
    # Determinar pasta final
    if folder_structure == "custom/":
        target_folder = custom_folder.strip('/') if custom_folder else None
    else:
        target_folder = folder_structure.strip('/')
    
    # Upload de arquivo
    uploaded_file = st.file_uploader(
        "Selecione um arquivo para upload",
        type=['csv', 'xlsx', 'json', 'txt', 'pdf', 'png', 'jpg', 'jpeg', 'mp4', 'mov', 'avi', 'webm', 'mkv'],
        help="Arquivos suportados: CSV, Excel, JSON, TXT, PDF, imagens (PNG, JPG) e vídeos (MP4, MOV, AVI, WEBM, MKV)"
    )
    
    if uploaded_file is not None:
        # Exibir informações do arquivo
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Nome do Arquivo", uploaded_file.name)
        with col2:
            file_size = len(uploaded_file.getvalue())
            st.metric("Tamanho", f"{file_size / 1024:.2f} KB")
        with col3:
            st.metric("Tipo", uploaded_file.type or "Desconhecido")
        
        # Botão de upload
        if st.button("⬆️ Fazer Upload", type="primary"):
            with st.spinner("Fazendo upload do arquivo..."):
                try:
                    # Ler dados do arquivo
                    file_data = uploaded_file.getvalue()
                    
                    # Determinar content type
                    content_type = uploaded_file.type or "application/octet-stream"
                    
                    # Criar nome único para o arquivo
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    original_name = uploaded_file.name.encode('ascii', 'ignore').decode('ascii')
                    # Remover caracteres especiais e substituir por underscore
                    safe_filename = re.sub(r'[^\w\-.]', '_', original_name)
                    unique_filename = f"{timestamp}_{safe_filename}"
                    
                    # Detectar tipo de mídia
                    file_extension = uploaded_file.name.lower().split('.')[-1] if '.' in uploaded_file.name else ''
                    is_video = file_extension in ['mp4', 'mov', 'avi', 'webm', 'mkv'] or 'video' in content_type.lower()
                    is_image = file_extension in ['png', 'jpg', 'jpeg', 'gif', 'webp'] or 'image' in content_type.lower()
                    
                    # Fazer upload para MinIO
                    storage_path = f"{target_folder}/{unique_filename}" if target_folder else unique_filename
                    success = minio_storage.upload_file(
                        file_data=file_data,
                        object_name=unique_filename,
                        bucket_name=components['settings'].MINIO_BUCKET_NAME,
                        content_type=content_type,
                        folder=target_folder,
                        metadata={
                            'original_name': uploaded_file.name,
                            'upload_date': datetime.now().isoformat(),
                            'uploaded_by': st.session_state.get('username', 'unknown')
                        }
                    )
                    
                    if not success:
                        st.error("❌ Erro ao fazer upload do arquivo")
                        return
                    
                    st.success(f"✅ Arquivo '{uploaded_file.name}' enviado com sucesso!")
                    st.info(f"📁 Localização: {storage_path}")
                    
                    # Processar criativo se for vídeo ou imagem
                    if is_video or is_image:
                        creative_id = str(uuid.uuid4())
                        media_type = 'video' if is_video else 'image'
                        
                        # Salvar criativo no banco
                        db_manager = components.get('db_manager')
                        if db_manager:
                            db_manager.save_creative(
                                creative_id=creative_id,
                                file_name=uploaded_file.name,
                                file_type=content_type,
                                file_size=len(file_data),
                                storage_path=storage_path,
                                storage_url=None,  # Pode ser preenchido depois se MinIO tiver URL pública
                                media_type=media_type,
                                uploaded_by=st.session_state.get('username', 'unknown'),
                                metadata={
                                    'original_name': uploaded_file.name,
                                    'upload_date': datetime.now().isoformat(),
                                    'folder': target_folder
                                }
                            )
                        
                        # Processar vídeo (transcrição)
                        if is_video:
                            st.info("🎬 Vídeo detectado! Iniciando transcrição...")
                            assemblyai_service = components.get('assemblyai_service')
                            
                            if assemblyai_service:
                                # Construir URL do webhook com metadados
                                webhook_url = components['settings'].ASSEMBLYAI_WEBHOOK_URL
                                if webhook_url:
                                    from urllib.parse import urlencode
                                    metadata_params = {
                                        'creative_id': creative_id,
                                        'file_name': uploaded_file.name
                                    }
                                    webhook_url = f"{webhook_url}?{urlencode(metadata_params)}"
                                
                                # Submeter transcrição
                                transcript_result = assemblyai_service.transcribe_video_from_bytes(
                                    file_data=file_data,
                                    filename=uploaded_file.name,
                                    webhook_url=webhook_url,
                                    metadata={
                                        'creative_id': creative_id,
                                        'file_name': uploaded_file.name,
                                        'uploaded_by': st.session_state.get('username', 'unknown')
                                    }
                                )
                                
                                if transcript_result and transcript_result.get('transcript_id'):
                                    transcript_id = transcript_result['transcript_id']
                                    
                                    # Atualizar criativo com ID da transcrição
                                    if db_manager:
                                        db_manager.update_creative_transcription(
                                            creative_id=creative_id,
                                            transcript_id=transcript_id,
                                            transcript_status='queued'
                                        )
                                    
                                    st.success(f"✅ Transcrição submetida! ID: {transcript_id}")
                                    st.info("⏳ A transcrição será processada em segundo plano. Você receberá uma notificação quando estiver pronta.")
                                    
                                    # Opcional: aguardar transcrição (pode demorar)
                                    if st.checkbox("Aguardar transcrição agora (pode demorar alguns minutos)"):
                                        with st.spinner("Aguardando transcrição..."):
                                            final_result = assemblyai_service.wait_for_transcription(
                                                transcript_id,
                                                timeout=300
                                            )
                                            
                                            if final_result and final_result.get('status') == 'completed':
                                                transcript_text = final_result.get('text', '')
                                                confidence = final_result.get('confidence')
                                                
                                                if db_manager:
                                                    db_manager.update_creative_transcription(
                                                        creative_id=creative_id,
                                                        transcript_id=transcript_id,
                                                        transcript_text=transcript_text,
                                                        transcript_status='completed',
                                                        transcript_confidence=confidence
                                                    )
                                                
                                                st.success("✅ Transcrição concluída!")
                                                with st.expander("📝 Ver Transcrição"):
                                                    st.write(transcript_text)
                                            else:
                                                st.warning("⏳ Transcrição ainda em processamento. Verifique depois.")
                                else:
                                    st.error("❌ Erro ao submeter transcrição")
                            else:
                                st.warning("⚠️ AssemblyAI não configurado. Configure ASSEMBLYAI_API_KEY no .env")
                        
                        # Processar imagem (análise)
                        elif is_image:
                            st.info("🖼️ Imagem detectada! Iniciando análise...")
                            creative_analyzer = components.get('creative_analyzer')
                            
                            if creative_analyzer:
                                with st.spinner("Analisando imagem com IA..."):
                                    analysis_result = creative_analyzer.analyze_image_from_bytes(
                                        image_bytes=file_data,
                                        context=f"Arquivo: {uploaded_file.name}"
                                    )
                                    
                                    if analysis_result.get('success'):
                                        analysis_text = analysis_result.get('analysis', '')
                                        
                                        # Extrair palavras-chave (simples - pode ser melhorado)
                                        keywords = extract_keywords_from_analysis(analysis_text)
                                        
                                        # Atualizar criativo com análise
                                        if db_manager:
                                            db_manager.update_creative_analysis(
                                                creative_id=creative_id,
                                                analysis_text=analysis_text,
                                                analysis_keywords=', '.join(keywords) if keywords else None,
                                                analysis_quality_score=None  # Pode ser calculado depois
                                            )
                                        
                                        st.success("✅ Análise concluída!")
                                        with st.expander("📊 Ver Análise Completa"):
                                            st.markdown(analysis_text)
                                        
                                        if keywords:
                                            st.info(f"🏷️ Palavras-chave: {', '.join(keywords[:10])}")
                                    else:
                                        st.error(f"❌ Erro na análise: {analysis_result.get('error')}")
                            else:
                                st.warning("⚠️ Creative Analyzer não disponível. Configure OPENAI_API_KEY no .env")
                        
                        st.success(f"💾 Criativo salvo no banco de dados com ID: {creative_id}")
                        
                except Exception as e:
                    st.error(f"❌ Erro ao fazer upload: {str(e)}")
                    if components['settings'].DEBUG:
                        import traceback
                        with st.expander("🔍 Detalhes do Erro"):
                            st.code(traceback.format_exc())

def extract_keywords_from_analysis(analysis_text: str) -> List[str]:
    """Extrai palavras-chave simples de uma análise (pode ser melhorado)"""
    # Palavras comuns a ignorar
    stop_words = {'o', 'a', 'os', 'as', 'um', 'uma', 'de', 'do', 'da', 'dos', 'das', 
                  'em', 'no', 'na', 'nos', 'nas', 'para', 'com', 'por', 'que', 'e', 'ou'}
    
    # Extrair palavras (simples)
    words = re.findall(r'\b\w+\b', analysis_text.lower())
    keywords = [w for w in words if len(w) > 3 and w not in stop_words]
    
    # Contar frequência e retornar mais comuns
    from collections import Counter
    word_counts = Counter(keywords)
    return [word for word, count in word_counts.most_common(20)]
    
    st.divider()
    
    # Seção de listagem de arquivos
    st.subheader("📋 Arquivos Armazenados")
    
    # Seleção de pasta para listar
    list_folder = st.selectbox(
        "Pasta para Listar",
        [
            "Todas",
            "uploads/",
            "uploads/reports/",
            "uploads/campaigns/",
            "uploads/exports/"
        ]
    )
    
    if st.button("🔄 Atualizar Lista"):
        st.rerun()
    
    # Listar arquivos
    try:
        folder_to_list = None if list_folder == "Todas" else list_folder.strip('/')
        files = minio_storage.list_files(
            bucket_name=components['settings'].MINIO_BUCKET_NAME,
            folder=folder_to_list
        )
        
        if files:
            st.write(f"**Total de arquivos encontrados: {len(files)}**")
            
            # Criar DataFrame para exibição
            files_df = pd.DataFrame(files)
            files_df['size_kb'] = files_df['size'] / 1024
            files_df['last_modified'] = pd.to_datetime(files_df['last_modified'])
            
            # Exibir tabela
            display_cols = ['name', 'size_kb', 'last_modified']
            st.dataframe(
                files_df[display_cols],
                use_container_width=True,
                column_config={
                    "name": "Nome do Arquivo",
                    "size_kb": st.column_config.NumberColumn("Tamanho (KB)", format="%.2f"),
                    "last_modified": st.column_config.DatetimeColumn("Última Modificação")
                },
                hide_index=True
            )
            
            # Opção de download
            if len(files) > 0:
                selected_file = st.selectbox(
                    "Selecione um arquivo para download",
                    [f['name'] for f in files]
                )
                
                if st.button("⬇️ Download"):
                    with st.spinner("Fazendo download..."):
                        file_data = minio_storage.download_file(
                            object_name=selected_file.split('/')[-1],
                            bucket_name=components['settings'].MINIO_BUCKET_NAME,
                            folder='/'.join(selected_file.split('/')[:-1]) if '/' in selected_file else None
                        )
                        
                        if file_data:
                            st.download_button(
                                label="💾 Baixar Arquivo",
                                data=file_data,
                                file_name=selected_file.split('/')[-1],
                                mime="application/octet-stream"
                            )
                        else:
                            st.error("❌ Erro ao fazer download do arquivo")
        else:
            st.info("📭 Nenhum arquivo encontrado nesta pasta")
            
    except Exception as e:
        st.error(f"❌ Erro ao listar arquivos: {str(e)}")

def show_chat_assistant(components: Dict):
    """Chat assistant integrado com agentes LangGraph"""
    st.title("💬 Chat Assistant com Agentes IA")
    _render_selected_account_header(components)
    
    langgraph_chat = components.get('langgraph_chat')
    webhook_chat = components.get('webhook_chat')
    
    # Verificar qual sistema de chat está disponível
    use_agents = langgraph_chat is not None
    
    if use_agents:
        st.success("🤖 Modo Agentes IA ativo - Usando LangGraph")
        st.info("💡 Você pode criar campanhas, analisar dados, fazer perguntas e muito mais!")
    else:
        st.warning("⚠️ Agentes IA não disponíveis (OPENAI_API_KEY não configurado)")
        st.info("💡 Usando WebhookChat como fallback. Configure OPENAI_API_KEY para usar agentes inteligentes.")
    
    # Gerenciar thread_id por sessão
    if 'chat_thread_id' not in st.session_state:
        st.session_state.chat_thread_id = str(uuid.uuid4())
    
    # Obter ID da conta atual para garantir consistência
    current_ad_account_id = _get_current_ad_account_id(components)
    
    # Exibir badge da conta ativa
    if current_ad_account_id:
        st.caption(f"🔒 Conta Ativa: `{current_ad_account_id}`")
    
    # Criar session_info com dados do usuário e CONTA DE ANÚNCIOS
    session_info = {
        'user_id': st.session_state.get('username', 'unknown'),
        'username': st.session_state.get('username', 'unknown'),
        'conversation_id': st.session_state.chat_thread_id,
        'session_id': st.session_state.chat_thread_id,
        'ad_account_id': current_ad_account_id  # CRÍTICO: Passar ID da conta para o agente
    }
    
    # Carregar histórico do banco de dados se usando agentes
    if use_agents and components.get('db_manager'):
        db_history = components['db_manager'].get_chat_history(st.session_state.chat_thread_id)
        
        # Exibir histórico do banco
        for msg in db_history:
            role = msg.get('message_role', 'user')
            content = msg.get('message_content', '')
            with st.chat_message(role):
                st.write(content)
    else:
        # Usar histórico em memória como fallback
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])
    
    # Botão para limpar histórico
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🗑️ Limpar Chat"):
            if use_agents and components.get('db_manager'):
                components['db_manager'].delete_chat_history(st.session_state.chat_thread_id)
            else:
                st.session_state.chat_history = []
            st.session_state.chat_thread_id = str(uuid.uuid4())
            st.rerun()
    
    # Obter dados de campanhas para contexto (se disponível)
    campaigns_data = None
    if components.get('meta_api'):
        try:
            current_ad_account = _get_current_ad_account_id(components)
            campaigns_data = components['meta_api'].get_campaigns_summary(ad_account_id=current_ad_account)
        except:
            pass
    
    # Input do usuário
    if prompt := st.chat_input("Digite sua pergunta sobre as campanhas..."):
        # Adicionar mensagem do usuário
        with st.chat_message("user"):
            st.write(prompt)
        
        # Processar resposta
        with st.chat_message("assistant"):
            with st.spinner("🤔 Processando com agentes IA..." if use_agents else "⏳ Processando..."):
                try:
                    if use_agents:
                        # Adicionar dados de campanhas ao session_info para contexto
                        if campaigns_data:
                            session_info['campaigns_data'] = campaigns_data
                            session_info['campaigns_count'] = len(campaigns_data)
                        
                        # Usar LangGraphChatInterface
                        response = langgraph_chat.send_message(prompt, session_info=session_info)
                        
                        if response:
                            st.write(response)
                        else:
                            error_msg = "Desculpe, não consegui processar sua pergunta no momento."
                            st.write(error_msg)
                    else:
                        # Fallback para WebhookChat
                        response = webhook_chat.send_message(prompt)
                        
                        if response:
                            st.write(response)
                            # Salvar no histórico em memória
                            if 'chat_history' not in st.session_state:
                                st.session_state.chat_history = []
                            st.session_state.chat_history.append({"role": "user", "content": prompt})
                            st.session_state.chat_history.append({"role": "assistant", "content": response})
                        else:
                            error_msg = "Desculpe, não consegui processar sua pergunta no momento."
                            st.write(error_msg)
                            if 'chat_history' not in st.session_state:
                                st.session_state.chat_history = []
                            st.session_state.chat_history.append({"role": "user", "content": prompt})
                            st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                
                except Exception as e:
                    error_msg = f"❌ Erro ao processar: {str(e)}"
                    st.error(error_msg)
                    
                    # Log detalhado do erro (apenas em modo debug)
                    if components['settings'].DEBUG:
                        import traceback
                        with st.expander("🔍 Detalhes do Erro (Debug)"):
                            st.code(traceback.format_exc())
                    
                    # Tentar fallback para webhook se agentes falharem
                    if use_agents and webhook_chat and webhook_chat.webhook_url:
                        st.info("🔄 Tentando fallback para WebhookChat...")
                        try:
                            fallback_response = webhook_chat.send_message(prompt)
                            if fallback_response and not fallback_response.startswith("❌"):
                                st.success("✅ Resposta via WebhookChat:")
                                st.write(fallback_response)
                        except Exception as fallback_error:
                            st.error(f"❌ Fallback também falhou: {str(fallback_error)}")

def show_creatives(components: Dict):
    """Página para consultar e visualizar criativos (vídeos e imagens)"""
    st.title("🎬 Criativos - Vídeos e Imagens")
    
    db_manager = components.get('db_manager')
    
    if not db_manager:
        st.error("❌ Banco de dados não configurado")
        return
    
    # Filtros
    col1, col2, col3 = st.columns(3)
    
    with col1:
        media_type_filter = st.selectbox(
            "Tipo de Mídia",
            ["Todos", "Vídeo", "Imagem"]
        )
    
    with col2:
        status_filter = st.selectbox(
            "Status",
            ["Todos", "Concluído", "Processando", "Pendente", "Erro"]
        )
    
    with col3:
        limit_filter = st.number_input(
            "Limite de Resultados",
            min_value=10,
            max_value=100,
            value=20,
            step=10
        )
    
    # Converter filtros
    media_type = None if media_type_filter == "Todos" else ("video" if media_type_filter == "Vídeo" else "image")
    status = None if status_filter == "Todos" else status_filter.lower()
    
    # Buscar criativos
    if st.button("🔍 Buscar Criativos", type="primary"):
        st.rerun()
    
    try:
        creatives = db_manager.list_creatives(
            media_type=media_type,
            status=status,
            limit=limit_filter
        )
        
        if not creatives:
            st.info("📭 Nenhum criativo encontrado com os filtros selecionados.")
            return
        
        st.success(f"📊 {len(creatives)} criativo(s) encontrado(s)")
        
        # Exibir criativos
        for creative in creatives:
            with st.expander(
                f"{'🎬' if creative['media_type'] == 'video' else '🖼️'} {creative['file_name']} - {creative['status']}",
                expanded=False
            ):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**ID:** `{creative['creative_id']}`")
                    st.write(f"**Tipo:** {creative['media_type']}")
                    st.write(f"**Tamanho:** {creative['file_size'] / 1024:.2f} KB")
                
                with col2:
                    st.write(f"**Status:** {creative['status']}")
                    st.write(f"**Upload:** {creative['uploaded_at']}")
                    if creative.get('processed_at'):
                        st.write(f"**Processado:** {creative['processed_at']}")
                
                with col3:
                    st.write(f"**Upload por:** {creative.get('uploaded_by', 'N/A')}")
                    if creative.get('storage_path'):
                        st.write(f"**Caminho:** `{creative['storage_path']}`")
                
                st.divider()
                
                # Conteúdo específico por tipo
                if creative['media_type'] == 'video':
                    # Informações de transcrição
                    st.subheader("📝 Transcrição")
                    
                    if creative.get('transcript_id'):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Transcript ID", creative['transcript_id'])
                        with col2:
                            if creative.get('transcript_status'):
                                status_emoji = "✅" if creative['transcript_status'] == 'completed' else "⏳" if creative['transcript_status'] == 'processing' else "❌"
                                st.metric("Status", f"{status_emoji} {creative['transcript_status']}")
                        
                        if creative.get('transcript_confidence'):
                            st.metric("Confiança", f"{creative['transcript_confidence']:.2%}")
                        
                        if creative.get('transcript_text'):
                            # Estatísticas da transcrição
                            word_count = len(creative['transcript_text'].split())
                            char_count = len(creative['transcript_text'])
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Palavras", word_count)
                            with col2:
                                st.metric("Caracteres", char_count)
                            with col3:
                                if creative.get('transcript_confidence'):
                                    st.metric("Confiança", f"{creative['transcript_confidence']:.2%}")
                            
                            # Visualização da transcrição
                            tab1, tab2 = st.tabs(["📄 Transcrição", "📊 Análise"])
                            
                            with tab1:
                                st.text_area(
                                    "Texto Transcrito",
                                    creative['transcript_text'],
                                    height=300,
                                    disabled=True,
                                    key=f"transcript_{creative['creative_id']}"
                                )
                                
                                # Botão para copiar
                                st.download_button(
                                    "💾 Baixar Transcrição",
                                    data=creative['transcript_text'],
                                    file_name=f"{creative['file_name']}_transcript.txt",
                                    mime="text/plain"
                                )
                            
                            with tab2:
                                # Análise básica da transcrição
                                words = creative['transcript_text'].lower().split()
                                
                                # Palavras mais frequentes
                                from collections import Counter
                                word_freq = Counter(words)
                                top_words = word_freq.most_common(20)
                                
                                st.write("**Palavras mais frequentes:**")
                                word_df = pd.DataFrame(top_words, columns=['Palavra', 'Frequência'])
                                st.dataframe(word_df, use_container_width=True, hide_index=True)
                                
                                # Estatísticas adicionais
                                sentences = creative['transcript_text'].split('.')
                                avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("Sentenças", len([s for s in sentences if s.strip()]))
                                with col2:
                                    st.metric("Média de Palavras/Sentença", f"{avg_sentence_length:.1f}")
                        else:
                            if creative['transcript_status'] == 'processing':
                                st.info("⏳ Transcrição em processamento...")
                            elif creative['transcript_status'] == 'error':
                                st.error("❌ Erro na transcrição")
                            else:
                                st.warning("⚠️ Transcrição ainda não disponível")
                    else:
                        st.info("📭 Nenhuma transcrição iniciada ainda")
                
                elif creative['media_type'] == 'image':
                    # Informações de análise
                    st.subheader("🔍 Análise da Imagem")
                    
                    if creative.get('analysis_text'):
                        # Score de qualidade
                        if creative.get('analysis_quality_score'):
                            st.metric("Score de Qualidade", f"{creative['analysis_quality_score']:.2%}")
                        
                        # Visualização da análise
                        tab1, tab2 = st.tabs(["📊 Análise Completa", "🏷️ Palavras-chave"])
                        
                        with tab1:
                            st.markdown(creative['analysis_text'])
                            
                            # Extrair seções da análise (se estruturada)
                            analysis_lines = creative['analysis_text'].split('\n')
                            sections = {}
                            current_section = None
                            
                            for line in analysis_lines:
                                if line.strip().startswith('#'):
                                    current_section = line.strip()
                                    sections[current_section] = []
                                elif current_section and line.strip():
                                    sections[current_section].append(line.strip())
                            
                            if sections:
                                st.write("**Estrutura da Análise:**")
                                for section, content in sections.items():
                                    with st.expander(section):
                                        st.write('\n'.join(content))
                        
                        with tab2:
                            if creative.get('analysis_keywords'):
                                keywords = creative['analysis_keywords'].split(', ') if isinstance(creative['analysis_keywords'], str) else creative['analysis_keywords']
                                
                                # Exibir como tags
                                st.write("**Palavras-chave identificadas:**")
                                cols = st.columns(min(5, len(keywords)))
                                for idx, keyword in enumerate(keywords[:20]):
                                    with cols[idx % 5]:
                                        st.markdown(f"`{keyword}`")
                                
                                # Gráfico de frequência (se houver múltiplas ocorrências)
                                if len(keywords) > 5:
                                    st.write("**Top 10 Palavras-chave:**")
                                    keyword_df = pd.DataFrame(
                                        [(kw, 1) for kw in keywords[:10]],
                                        columns=['Palavra-chave', 'Relevância']
                                    )
                                    st.dataframe(keyword_df, use_container_width=True, hide_index=True)
                            else:
                                st.info("Nenhuma palavra-chave extraída")
                        
                        # Botão para baixar análise
                        st.download_button(
                            "💾 Baixar Análise",
                            data=creative['analysis_text'],
                            file_name=f"{creative['file_name']}_analysis.md",
                            mime="text/markdown"
                        )
                    else:
                        st.info("📭 Análise ainda não disponível")
                
                st.divider()
        
        # Estatísticas gerais
        st.subheader("📈 Estatísticas Gerais")
        
        total_videos = sum(1 for c in creatives if c['media_type'] == 'video')
        total_images = sum(1 for c in creatives if c['media_type'] == 'image')
        completed = sum(1 for c in creatives if c['status'] == 'completed')
        errors = sum(1 for c in creatives if c['status'] == 'error')
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total de Vídeos", total_videos)
        with col2:
            st.metric("Total de Imagens", total_images)
        with col3:
            st.metric("Concluídos", completed)
        with col4:
            st.metric("Com Erro", errors)
        
        # Retry automático para criativos com erro
        if errors > 0:
            st.divider()
            st.subheader("🔄 Reprocessar Criativos com Erro")
            
            retry_service = components.get('assemblyai_retry_service')
            if retry_service:
                col1, col2 = st.columns([1, 2])
                with col1:
                    if st.button("🔄 Reprocessar Todos os Erros", type="primary"):
                        with st.spinner("Reprocessando criativos com erro..."):
                            result = retry_service.retry_failed_transcriptions()
                            
                            if result.get('success'):
                                retry_results = result.get('results', {})
                                st.success(f"✅ Processamento concluído!")
                                st.info(f"""
                                - Sucesso: {retry_results.get('success', 0)}
                                - Falhados: {retry_results.get('failed', 0)}
                                - Ignorados: {retry_results.get('skipped', 0)}
                                """)
                                st.rerun()
                            else:
                                st.error(f"❌ Erro: {result.get('error')}")
                
                with col2:
                    st.info("💡 O sistema tentará reprocessar automaticamente criativos que falharam (máximo 3 tentativas)")
            else:
                st.warning("⚠️ Serviço de retry não disponível")
        
        # Buscar criativo específico
        st.divider()
        st.subheader("🔍 Buscar Criativo Específico")
        
        creative_id_search = st.text_input(
            "ID do Criativo",
            placeholder="Cole o ID do criativo aqui",
            help="Digite o creative_id para buscar um criativo específico"
        )
        
        if creative_id_search and st.button("🔍 Buscar"):
            try:
                creative = db_manager.get_creative(creative_id_search.strip())
                
                if creative:
                    st.success(f"✅ Criativo encontrado: {creative['file_name']}")
                    
                    # Mostrar detalhes completos
                    st.json(creative)
                    
                    # Botão para reprocessar se for vídeo com erro
                    if (creative['media_type'] == 'video' and 
                        creative.get('status') == 'error' and 
                        creative.get('transcript_id')):
                        
                        retry_service = components.get('assemblyai_retry_service')
                        if retry_service and st.button("🔄 Reprocessar Este Criativo"):
                            with st.spinner("Reprocessando..."):
                                result = retry_service.retry_specific_creative(creative_id_search.strip())
                                
                                if result.get('success'):
                                    st.success(f"✅ {result.get('message')}")
                                    if result.get('text_length'):
                                        st.info(f"📝 Transcrição com {result.get('text_length')} caracteres")
                                    st.rerun()
                                else:
                                    st.error(f"❌ {result.get('error')}")
                else:
                    st.warning("⚠️ Criativo não encontrado")
            except Exception as e:
                st.error(f"❌ Erro ao buscar: {str(e)}")
    
    except Exception as e:
        st.error(f"❌ Erro ao buscar criativos: {str(e)}")
        if components['settings'].DEBUG:
            import traceback
            with st.expander("🔍 Detalhes do Erro"):
                st.code(traceback.format_exc())

def show_campaign_planner(components: Dict):
    """Página para aprovar/rejeitar planos de campanha criados pelos agentes"""
    st.title("📋 Planejador de Campanhas")
    _render_selected_account_header(components)

    db_manager = components.get('db_manager')

    if not db_manager:
        st.error("❌ Banco de dados não configurado")
        return

    username = st.session_state.get('username', None)

    # Inicializar estado do planejador
    if 'planner_draft' not in st.session_state:
        st.session_state.planner_draft = {
            'campaign_name': '',
            'objective': 'AWARENESS',
            'budget': {'amount': 100.0, 'currency': 'BRL'},
            'start_date': None,
            'end_date': None,
            'audience': '',
            'placements': '',
            'notes': ''
        }

    if 'planner_chat' not in st.session_state:
        st.session_state.planner_chat = []

    if 'planner_conversation_id' not in st.session_state:
        import uuid
        st.session_state.planner_conversation_id = str(uuid.uuid4())

    pending_plans = db_manager.get_pending_campaign_plans(user_id=username)

    # Layout: form (left) + chat assistant (right)
    form_col, chat_col = st.columns([2, 1])

    with form_col:
        st.subheader("✏️ Criar / Editar Plano de Campanha")
        draft = st.session_state.planner_draft

        draft['campaign_name'] = st.text_input("Nome da Campanha", value=draft.get('campaign_name', ''))
        draft['objective'] = st.selectbox("Objetivo", options=['AWARENESS', 'TRAFFIC', 'CONVERSIONS', 'LEADS', 'OUTCOME_SALES'], index=0 if draft.get('objective') is None else ['AWARENESS', 'TRAFFIC', 'CONVERSIONS', 'LEADS', 'OUTCOME_SALES'].index(draft.get('objective', 'AWARENESS')))
        budget_amt = st.number_input("Orçamento Total (R$)", value=float(draft.get('budget', {}).get('amount', 100.0)), min_value=0.0, step=10.0)
        draft['budget'] = {'amount': float(budget_amt), 'currency': 'BRL'}

        start_date = st.date_input("Data de Início", value=draft.get('start_date') or None)
        end_date = st.date_input("Data de Término", value=draft.get('end_date') or None)
        draft['start_date'] = start_date.isoformat() if start_date else None
        draft['end_date'] = end_date.isoformat() if end_date else None

        draft['audience'] = st.text_area("Briefing / Público alvo (descrição)", value=draft.get('audience', ''), height=120)
        draft['placements'] = st.text_input("Placements (ex: feeds, stories)", value=draft.get('placements', ''))
        draft['notes'] = st.text_area("Notas adicionais", value=draft.get('notes', ''), height=80)

        st.divider()

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("📤 Finalizar Plano", key="finalize_plan"):
                # Show final preview
                st.session_state.planner_final = draft.copy()
                st.experimental_rerun()

        with col2:
            if st.button("💾 Salvar Rascunho", key="save_draft"):
                import uuid
                plan_id = f"plan_{uuid.uuid4().hex[:8]}"
                ok = db_manager.save_campaign_plan(plan_id=plan_id, plan_data=draft, user_id=username, status='draft')
                if ok:
                    st.success("✅ Rascunho salvo com sucesso!")
                else:
                    st.error("❌ Falha ao salvar rascunho")

        with col3:
            if st.button("🧾 Limpar Campo", key="clear_draft"):
                st.session_state.planner_draft = {
                    'campaign_name': '',
                    'objective': 'AWARENESS',
                    'budget': {'amount': 100.0, 'currency': 'BRL'},
                    'start_date': None,
                    'end_date': None,
                    'audience': '',
                    'placements': '',
                    'notes': ''
                }
                st.session_state.planner_chat = []
                st.success("Formulário limpo")

        # If finalized, show the final preview and actions
        if st.session_state.get('planner_final'):
            final = st.session_state.planner_final
            st.divider()
            st.subheader("📦 Plano Finalizado")
            st.write(f"**Nome:** {final.get('campaign_name')}")
            st.write(f"**Objetivo:** {final.get('objective')}")
            st.write(f"**Orçamento:** R$ {final.get('budget', {}).get('amount', 0):,.2f}")
            st.write(f"**Período:** {final.get('start_date')} → {final.get('end_date')}")
            st.write(f"**Público/Briefing:** {final.get('audience')}" )
            st.write(f"**Placements:** {final.get('placements')}")
            st.write(f"**Notas:** {final.get('notes')}")

            act1, act2, act3 = st.columns(3)
            with act1:
                if st.button("▶️ Executar Agora", key="execute_now"):
                    # Call ExecutorAgent directly
                    try:
                        from src.agents.nodes.executor_agent import ExecutorAgent
                        exec_agent = ExecutorAgent(db_manager=db_manager)
                        result = exec_agent.run({'campaign_plan_json': final})
                        # Show execution log
                        msgs = result.get('messages', []) if isinstance(result, dict) else []
                        if msgs:
                            st.subheader("🧾 Log de Execução")
                            for m in msgs:
                                txt = m.content if hasattr(m, 'content') else str(m)
                                st.text(txt)
                        else:
                            st.info("Executor iniciado — verifique logs para progresso.")
                    except Exception as e:
                        st.error(f"Erro ao executar o plano: {e}")

            with act2:
                if st.button("✏️ Editar Plano", key="edit_plan"):
                    # Put draft back to edit
                    st.session_state.planner_draft = final.copy()
                    st.session_state.pop('planner_final', None)
                    st.experimental_rerun()

            with act3:
                if st.button("💾 Salvar Rascunho (Final)", key="save_final_draft"):
                    import uuid
                    plan_id = f"plan_{uuid.uuid4().hex[:8]}"
                    ok = db_manager.save_campaign_plan(plan_id=plan_id, plan_data=final, user_id=username, status='pending')
                    if ok:
                        st.success("✅ Plano salvo como pendente para aprovação.")
                        st.session_state.pop('planner_final', None)
                    else:
                        st.error("❌ Falha ao salvar plano")

    with chat_col:
        st.subheader("🤖 Chat Assistant")
        # Display chat history
        for msg in st.session_state.planner_chat:
            if msg.get('role') == 'user':
                st.markdown(f"**Você:** {msg.get('text')}")
            else:
                st.markdown(f"**Assistente:** {msg.get('text')}")

        user_input = st.text_area("Enviar mensagem ao assistente (use para pedir ajuda na criação da campanha)", value="", key='planner_input')
        if st.button("Enviar Mensagem ao Assistente", key='send_planner_msg'):
            if not user_input.strip():
                st.warning("Digite uma mensagem para o assistente.")
            else:
                st.session_state.planner_chat.append({'role': 'user', 'text': user_input})
                # Call LangGraph chat if available
                if components.get('langgraph_chat'):
                    try:
                        session_info = {
                            'conversation_id': st.session_state.planner_conversation_id,
                            'user_id': username,
                            'username': username,
                            'campaigns_data': [st.session_state.planner_draft]
                        }
                        resp = components['langgraph_chat'].send_message(user_input, session_info=session_info)
                        st.session_state.planner_chat.append({'role': 'assistant', 'text': resp})
                        st.experimental_rerun()
                    except Exception as e:
                        st.error(f"Erro ao chamar assistente: {e}")
                else:
                    st.warning("Assistente de agentes não configurado. Configure OpenAI/LangGraph para usar o chat.")

    st.divider()

    # Exibir planos pendentes (igual ao fluxo anterior)
    if pending_plans:
        st.success(f"📋 {len(pending_plans)} plano(s) pendente(s) de aprovação")
        for plan in pending_plans:
            with st.expander(f"📝 Plano: {plan.get('plan_data', {}).get('campaign_name', plan['plan_id'])} - Status: {plan['status']}", expanded=True):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**ID do Plano:** {plan['plan_id']}")
                    st.write(f"**Criado em:** {plan['created_at']}")
                    if plan.get('user_id'):
                        st.write(f"**Criado por:** {plan['user_id']}")
                with col2:
                    st.write(f"**Status:** {plan['status']}")
                st.divider()
                plan_data = plan.get('plan_data', {})
                if plan_data:
                    st.subheader("📊 Detalhes do Plano")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Nome da Campanha", plan_data.get('campaign_name', 'N/A'))
                    with col2:
                        st.metric("Objetivo", plan_data.get('objective', 'N/A'))
                    with col3:
                        budget = plan_data.get('budget', {})
                        if isinstance(budget, dict):
                            st.metric("Orçamento", f"R$ {budget.get('amount', 0):,.2f}")
                        else:
                            st.metric("Orçamento", f"R$ {budget:,.2f}" if budget else "N/A")
                    with st.expander("📄 Ver Plano Completo (JSON)"):
                        st.json(plan_data)
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        if st.button("✅ Aprovar Plano", key=f"approve_{plan['plan_id']}"):
                            if db_manager.update_campaign_plan_status(plan['plan_id'], 'approved'):
                                st.success(f"✅ Plano '{plan['plan_id']}' aprovado com sucesso!")
                                st.info("💡 O ExecutorAgent executará o plano na próxima interação no Chat Assistant.")
                                st.experimental_rerun()
                            else:
                                st.error("❌ Erro ao aprovar plano")
                    with c2:
                        if st.button("❌ Rejeitar Plano", key=f"reject_{plan['plan_id']}"):
                            if db_manager.update_campaign_plan_status(plan['plan_id'], 'rejected'):
                                st.warning(f"❌ Plano '{plan['plan_id']}' rejeitado.")
                                st.experimental_rerun()
                            else:
                                st.error("❌ Erro ao rejeitar plano")
                    with c3:
                        if st.button("🗑️ Deletar Plano", key=f"delete_{plan['plan_id']}"):
                            st.info("Funcionalidade de deleção será implementada")
                with col2:
                    if st.button("❌ Rejeitar Plano", key=f"reject_{plan['plan_id']}"):
                        if db_manager.update_campaign_plan_status(plan['plan_id'], 'rejected'):
                            st.warning(f"❌ Plano '{plan['plan_id']}' rejeitado.")
                            st.rerun()
                        else:
                            st.error("❌ Erro ao rejeitar plano")
                
                with col3:
                    if st.button("🗑️ Deletar Plano", key=f"delete_{plan['plan_id']}"):
                        # Implementar método de deleção se necessário
                        st.info("Funcionalidade de deleção será implementada")
            
            st.divider()
    
    # Seção para ver planos aprovados/executados
    st.subheader("📜 Histórico de Planos")
    
    tab1, tab2, tab3 = st.tabs(["Aprovados", "Rejeitados", "Executados"])
    
    # Nota: Para implementar completamente, seria necessário adicionar métodos
    # get_campaign_plans_by_status() no db_manager, mas por enquanto
    # focamos nos planos pendentes que são os mais importantes

def show_settings(components: Dict):
    """Página de configurações"""
    st.title("⚙️ Configurações")
    _render_selected_account_header(components)
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["API Meta", "Webhook", "Banco de Dados", "MinIO Storage", "Agentes IA", "AssemblyAI"])
    
    with tab1:
        st.subheader("🔑 Configurações da API Meta")
        
        current_token = st.text_input(
            "Access Token",
            value="***" if components['settings'].META_ACCESS_TOKEN else "",
            type="password"
        )
        
        if st.button("Testar Conexão Meta API"):
            if components['meta_api'].test_connection():
                st.success("✅ Conexão com Meta API estabelecida!")
            else:
                st.error("❌ Erro na conexão com Meta API")

        # Botão para salvar conta selecionada como padrão
        st.divider()
        st.caption("Salvar a conta selecionada como padrão no arquivo .env")
        if st.button("💾 Salvar Conta Selecionada como Padrão"):
            sel = st.session_state.get('selected_ad_account')
            if not sel or not isinstance(sel, dict) or not sel.get('id'):
                st.warning("Nenhuma conta selecionada para salvar.")
            else:
                aid = sel.get('id')
                # Garantir que aid seja string e não None
                ok = False
                normalized = ""
                if aid is None:
                    st.warning("ID da conta inválido.")
                else:
                    if not isinstance(aid, str):
                        aid = str(aid)

                    # Normalizar
                    normalized = aid.replace('act_', '') if aid.startswith('act_') else aid
                    if not normalized:
                        st.warning("ID da conta inválido após normalização.")
                    else:
                        ok = _write_env_var('META_SELECTED_ACCOUNT_ID', normalized)
                if ok:
                    # Atualizar runtime
                    try:
                        components['settings'].META_SELECTED_ACCOUNT_ID = normalized
                        components['meta_api'].selected_account_id = normalized
                    except Exception:
                        pass
                    st.success("✅ Conta salva em .env. Reinicie a aplicação para garantir que todas as instâncias usem a nova configuração.")
                else:
                    st.error("❌ Falha ao salvar em .env. Verifique permissões de arquivo.")
    
    with tab2:
        st.subheader("🔗 Configurações do Webhook")
        
        webhook_url = st.text_input(
            "URL do Webhook (n8n)",
            value=components['settings'].WEBHOOK_URL or ""
        )
        
        if st.button("Testar Webhook"):
            test_response = components['webhook_chat'].test_webhook()
            if test_response:
                st.success("✅ Webhook funcionando!")
            else:
                st.error("❌ Erro no webhook")
    
    with tab3:
        st.subheader("🗄️ Status do Banco de Dados")
        
        if components['db_manager'].test_connection():
            st.success("✅ Conexão com PostgreSQL estabelecida!")
            
            # Estatísticas do banco
            stats = components['db_manager'].get_database_stats()
            if stats:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Campanhas Armazenadas", stats.get('campaigns_count', 0))
                with col2:
                    st.metric("Último Update", stats.get('last_update', 'N/A'))
        else:
            st.error("❌ Erro na conexão com PostgreSQL")
    
    with tab4:
        st.subheader("🗄️ Configurações do MinIO Storage")
        
        minio_storage = components.get('minio_storage')
        
        if minio_storage:
            if minio_storage.test_connection():
                st.success("✅ Conexão com MinIO estabelecida!")
                
                # Listar buckets
                buckets = minio_storage.list_buckets()
                if buckets:
                    st.write("**Buckets disponíveis:**")
                    for bucket in buckets:
                        st.write(f"- {bucket}")
                else:
                    st.info("Nenhum bucket encontrado")
                
                # Criar novo bucket
                st.divider()
                st.write("**Criar Novo Bucket**")
                new_bucket = st.text_input("Nome do Bucket")
                if st.button("Criar Bucket"):
                    if new_bucket:
                        if minio_storage.create_bucket(new_bucket):
                            st.success(f"✅ Bucket '{new_bucket}' criado com sucesso!")
                            st.rerun()
                        else:
                            st.error(f"❌ Erro ao criar bucket '{new_bucket}'")
                    else:
                        st.warning("Digite um nome para o bucket")
            else:
                st.error("❌ Erro na conexão com MinIO")
        else:
            st.warning("⚠️ MinIO não configurado")
            st.info("""
            Configure as seguintes variáveis no arquivo `.env`:
            - MINIO_ENDPOINT (ex: localhost:9000)
            - MINIO_ACCESS_KEY
            - MINIO_SECRET_KEY
            - MINIO_SECURE (True/False)
            - MINIO_BUCKET_NAME (opcional)
            - MINIO_REGION (opcional)
            """)
    
    with tab5:
        st.subheader("🤖 Configurações dos Agentes IA (LangGraph)")
        
        langgraph_chat = components.get('langgraph_chat')
        settings = components['settings']
        
        # Status da configuração OpenAI
        col1, col2 = st.columns(2)
        
        with col1:
            if settings.OPENAI_API_KEY:
                st.success("✅ OpenAI API Key configurada")
                # Mostrar apenas últimos 4 caracteres para segurança
                key_preview = settings.OPENAI_API_KEY[-4:] if len(settings.OPENAI_API_KEY) > 4 else "****"
                st.caption(f"Chave termina em: ...{key_preview}")
            else:
                st.error("❌ OpenAI API Key não configurada")
                st.info("Configure OPENAI_API_KEY no arquivo .env para usar agentes IA")
        
        with col2:
            if settings.LANGSMITH_API_KEY:
                st.success("✅ LangSmith configurado")
                st.caption(f"Projeto: {settings.LANGSMITH_PROJECT}")
            else:
                st.info("ℹ️ LangSmith não configurado (opcional)")
                st.caption("Configure para tracing e monitoramento")
        
        st.divider()
        
        # Status dos agentes
        if langgraph_chat:
            st.success("✅ Sistema de Agentes IA inicializado")
            
            # Testar conexão
            if st.button("🔍 Testar Conexão com Agentes"):
                with st.spinner("Testando..."):
                    if langgraph_chat.test_connection():
                        st.success("✅ Agentes funcionando corretamente!")
                    else:
                        st.error("❌ Erro ao testar agentes")
            
            # Informações sobre os agentes
            st.subheader("📊 Agentes Disponíveis")
            
            agents_info = [
                {"Nome": "MessageClassifierAgent", "Função": "Classifica mensagens e roteia para o agente apropriado"},
                {"Nome": "CustomerServiceAgent", "Função": "Coleta briefing e informações do usuário"},
                {"Nome": "PlannerAgent", "Função": "Cria planos estruturados de campanhas"},
                {"Nome": "ExecutorAgent", "Função": "Executa planos aprovados via API Meta"},
                {"Nome": "InsightsAgent", "Função": "Analisa campanhas existentes e gera insights"},
                {"Nome": "SocialMediaAgent", "Função": "Analisa dados de redes sociais"}
            ]
            
            st.dataframe(
                pd.DataFrame(agents_info),
                use_container_width=True,
                hide_index=True
            )
            
            # Estatísticas do chat
            if components.get('db_manager'):
                st.subheader("📈 Estatísticas do Chat")
                
                # Contar mensagens (exemplo - pode ser expandido)
                st.info("💡 Histórico de conversas está sendo salvo no banco de dados")
        else:
            st.warning("⚠️ Agentes IA não inicializados")
            st.info("""
            Para ativar os agentes IA, configure:
            1. **OPENAI_API_KEY** no arquivo `.env`
            2. (Opcional) **LANGSMITH_API_KEY** para tracing
            3. (Opcional) **META_SELECTED_ACCOUNT_ID** para usar conta específica
            
            Após configurar, reinicie a aplicação.
            """)
        
        st.divider()
        
        # Informações sobre o grafo de agentes
        st.subheader("🕸️ Fluxo dos Agentes")
        st.info("""
        **Fluxo Principal:**
        1. **MessageClassifierAgent** → Classifica a mensagem do usuário
        2. **CustomerServiceAgent** → Coleta briefing (se necessário)
        3. **PlannerAgent** → Cria plano de campanha estruturado
        4. **ExecutorAgent** → Executa plano aprovado
        
        **Fluxos Alternativos:**
        - Perguntas de análise → **InsightsAgent**
        - Dados de redes sociais → **SocialMediaAgent**
        """)
    
    with tab6:
        st.subheader("🎬 Configurações do AssemblyAI")
        
        assemblyai_service = components.get('assemblyai_service')
        settings = components['settings']
        
        # Status da configuração
        col1, col2 = st.columns(2)
        
        with col1:
            if settings.ASSEMBLYAI_API_KEY:
                st.success("✅ AssemblyAI API Key configurada")
                # Mostrar apenas últimos 4 caracteres para segurança
                key_preview = settings.ASSEMBLYAI_API_KEY[-4:] if len(settings.ASSEMBLYAI_API_KEY) > 4 else "****"
                st.caption(f"Chave termina em: ...{key_preview}")
            else:
                st.error("❌ AssemblyAI API Key não configurada")
                st.info("Configure ASSEMBLYAI_API_KEY no arquivo .env para transcrição de vídeos")
        
        with col2:
            if settings.ASSEMBLYAI_WEBHOOK_URL:
                st.success("✅ Webhook URL configurada")
                st.caption(f"URL: {settings.ASSEMBLYAI_WEBHOOK_URL}")
            else:
                st.warning("⚠️ Webhook URL não configurada")
                st.info("Configure ASSEMBLYAI_WEBHOOK_URL para receber notificações de transcrição")
        
        st.divider()
        
        # Testar conexão
        if assemblyai_service:
            st.success("✅ Serviço AssemblyAI inicializado")
            
            if st.button("🔍 Testar Conexão AssemblyAI"):
                with st.spinner("Testando conexão..."):
                    if assemblyai_service.test_connection():
                        st.success("✅ Conexão com AssemblyAI estabelecida!")
                    else:
                        st.error("❌ Erro na conexão com AssemblyAI")
        else:
            st.warning("⚠️ AssemblyAI não inicializado")
            st.info("""
            Para ativar a transcrição de vídeos, configure:
            1. **ASSEMBLYAI_API_KEY** no arquivo `.env`
            2. (Opcional) **ASSEMBLYAI_WEBHOOK_URL** para receber notificações
            
            Após configurar, reinicie a aplicação.
            """)
        
        st.divider()
        
        # Informações sobre webhook
        st.subheader("📡 Configuração de Webhook")
        st.info("""
        **Como configurar o webhook:**
        
        1. Configure a URL do webhook no AssemblyAI ao submeter transcrições
        2. O webhook será chamado quando a transcrição estiver concluída
        3. Os dados serão automaticamente salvos no banco de dados
        
        **Formato da URL do webhook:**
        ```
        https://seu-dominio.com/webhook/assemblyai
        ```
        
        **Nota:** Para desenvolvimento local, você pode usar ferramentas como:
        - [ngrok](https://ngrok.com/) para expor seu servidor local
        - [webhook.site](https://webhook.site) para testes
        """)
        
        # Estatísticas de transcrições
        if components.get('db_manager'):
            st.subheader("📊 Estatísticas de Transcrições")
            
            try:
                # Buscar criativos de vídeo
                video_creatives = components['db_manager'].list_creatives(
                    media_type='video',
                    limit=10
                )
                
                if video_creatives:
                    completed = sum(1 for c in video_creatives if c.get('status') == 'completed')
                    processing = sum(1 for c in video_creatives if c.get('status') == 'processing')
                    pending = sum(1 for c in video_creatives if c.get('status') == 'pending')
                    errors = sum(1 for c in video_creatives if c.get('status') == 'error')
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Concluídas", completed)
                    with col2:
                        st.metric("Processando", processing)
                    with col3:
                        st.metric("Pendentes", pending)
                    with col4:
                        st.metric("Erros", errors)
                else:
                    st.info("📭 Nenhum vídeo processado ainda")
            except Exception as e:
                st.warning(f"Erro ao buscar estatísticas: {e}")
        
        st.divider()
        
        # Processar webhook manualmente (para testes)
        st.subheader("🧪 Processar Webhook Manualmente")
        st.info("Use esta função para processar um webhook recebido da AssemblyAI manualmente")
        
        webhook_json = st.text_area(
            "JSON do Webhook",
            placeholder='{"transcript_id": "...", "status": "completed", "text": "...", ...}',
            height=200,
            help="Cole o JSON recebido do webhook da AssemblyAI"
        )
        
        if st.button("📥 Processar Webhook"):
            if not webhook_json:
                st.warning("Por favor, cole o JSON do webhook")
            else:
                webhook_handler = components.get('assemblyai_webhook_handler')
                if webhook_handler:
                    try:
                        import json
                        webhook_data = json.loads(webhook_json)
                        
                        with st.spinner("Processando webhook..."):
                            result = webhook_handler.process_webhook(webhook_data)
                        
                        if result.get('success'):
                            st.success("✅ Webhook processado com sucesso!")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.metric("Creative ID", result.get('creative_id', 'N/A'))
                            with col2:
                                st.metric("Transcript ID", result.get('transcript_id', 'N/A'))
                            
                            if result.get('status') == 'completed':
                                st.info(f"📝 Transcrição concluída ({result.get('text_length', 0)} caracteres)")
                                if result.get('confidence'):
                                    st.metric("Confiança", f"{result.get('confidence', 0):.2%}")
                        else:
                            st.error(f"❌ Erro: {result.get('error')}")
                    
                    except json.JSONDecodeError:
                        st.error("❌ JSON inválido. Verifique o formato.")
                    except Exception as e:
                        st.error(f"❌ Erro ao processar: {str(e)}")
                else:
                    st.warning("⚠️ Webhook Handler não disponível")
        
        # Instruções para configurar webhook
        st.divider()
        st.subheader("📋 Instruções de Configuração")
        
        with st.expander("🔧 Como configurar o webhook"):
            st.markdown("""
            **Opção 1: Usar servidor webhook separado (Recomendado)**
            
            1. Execute o servidor webhook:
               ```bash
               python webhook_server.py
               ```
            
            2. Use ngrok para expor localmente:
               ```bash
               ngrok http 8000
               ```
            
            3. Configure a URL no `.env`:
               ```
               ASSEMBLYAI_WEBHOOK_URL=https://seu-dominio.ngrok.io/webhook/assemblyai
               ```
            
            **Opção 2: Usar webhook.site para testes**
            
            1. Acesse https://webhook.site
            2. Copie a URL única gerada
            3. Configure no `.env`:
               ```
               ASSEMBLYAI_WEBHOOK_URL=https://webhook.site/seu-id-unico
               ```
            
            **Nota:** O webhook será automaticamente chamado quando a transcrição estiver pronta.
            """)

if __name__ == "__main__":
    main()
 
def _write_env_var(key: str, value: str) -> bool:
    """Atualiza ou adiciona uma variável no arquivo `.env` na raiz do projeto.

    Retorna True se escrito com sucesso.
    """
    try:
        env_path = Path(__file__).parent / '.env'
        lines = []
        if env_path.exists():
            with env_path.open('r', encoding='utf-8') as f:
                lines = f.read().splitlines()

        key_upper = key
        found = False
        new_lines = []
        for line in lines:
            if line.strip().startswith(f"{key_upper}="):
                new_lines.append(f"{key_upper}={value}")
                found = True
            else:
                new_lines.append(line)

        if not found:
            new_lines.append(f"{key_upper}={value}")

        with env_path.open('w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines) + '\n')

        return True
    except Exception as e:
        try:
            # Tentativa simples de escrita direta
            with open('.env', 'a', encoding='utf-8') as f:
                f.write(f"\n{key}={value}\n")
            return True
        except Exception:
            return False
