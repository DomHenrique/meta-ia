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
import json
import re

# Importações locais
from src.auth.jwt_auth import JWTAuth
from src.database.db_manager import DatabaseManager
from src.api.meta_ads_api import MetaAdsAPI
from src.chat.webhook_chat import WebhookChat
from src.utils.data_processor import DataProcessor
from src.config.settings import Settings
from src.storage.minio_storage import MinIOStorage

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
    jwt_auth = JWTAuth(settings.JWT_SECRET_KEY)
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN)
    webhook_chat = WebhookChat(settings.WEBHOOK_URL)
    data_processor = DataProcessor()
    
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
    
    return {
        'settings': settings,
        'db_manager': db_manager,
        'jwt_auth': jwt_auth,
        'meta_api': meta_api,
        'webhook_chat': webhook_chat,
        'data_processor': data_processor,
        'minio_storage': minio_storage
    }

def main():
    """Função principal da aplicação"""
    components = init_components()
    
    # Sidebar para navegação
    st.sidebar.title("🚀 Meta Ads Analyzer")
    
    # Verificação de autenticação
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    if not st.session_state.authenticated:
        show_login_page(components['jwt_auth'])
        return
    
    # Menu principal
    page = st.sidebar.selectbox(
        "Navegação",
        ["Dashboard", "Campanhas", "Análise Detalhada", "Upload de Arquivos", "Chat Assistant", "Configurações"]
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

def show_dashboard(components: Dict):
    """Dashboard principal com métricas gerais"""
    st.title("📊 Dashboard - Meta Ads")
    
    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    
    # Buscar dados das campanhas
    campaigns_data = components['meta_api'].get_campaigns_summary()
    
    if not campaigns_data:
        st.warning("⚠️ Nenhuma campanha encontrada. Verifique se:")
        st.write("- O Access Token está configurado corretamente no arquivo .env")
        st.write("- O token tem as permissões necessárias (ads_read, ads_management)")
        st.write("- Existem campanhas ativas na sua conta Meta Ads")
        st.write("- A conexão com a API está funcionando")
        return
    
    if campaigns_data:
        processed_data = components['data_processor'].process_campaigns_data(campaigns_data)
        
        # Buscar dados comparativos da API
        comparison_data = components['meta_api'].get_insights_comparison(days_current=30, days_previous=30)
        campaigns_comparison = components['meta_api'].get_campaigns_count_comparison()
        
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
    
    # Buscar e exibir campanhas
    campaigns = components['meta_api'].get_campaigns(
        date_range=date_range,
        status=status_filter,
        objective=objective_filter
    )
    
    if campaigns:
        df_campaigns = pd.DataFrame(campaigns)
        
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

def show_detailed_analysis(components: Dict):
    """Página de análise detalhada"""
    st.title("🔍 Análise Detalhada")
    
    # Seleção de campanha para análise
    campaigns = components['meta_api'].get_campaigns_list()
    
    if campaigns:
        selected_campaign = st.selectbox(
            "Selecione uma campanha para análise detalhada:",
            campaigns,
            format_func=lambda x: x.get('name', 'Campanha sem nome')
        )
        
        if selected_campaign:
            campaign_id = selected_campaign['id']
            
            # Análise temporal
            st.subheader("📅 Performance Temporal")
            
            time_series_data = components['meta_api'].get_campaign_time_series(campaign_id)
            
            if time_series_data:
                df_time = pd.DataFrame(time_series_data)
                df_time['date'] = pd.to_datetime(df_time['date'])
                
                # Gráfico de linha temporal
                fig_time = go.Figure()
                
                fig_time.add_trace(go.Scatter(
                    x=df_time['date'],
                    y=df_time['spend'],
                    mode='lines+markers',
                    name='Gasto Diário',
                    yaxis='y'
                ))
                
                fig_time.add_trace(go.Scatter(
                    x=df_time['date'],
                    y=df_time['impressions'],
                    mode='lines+markers',
                    name='Impressões',
                    yaxis='y2'
                ))
                
                fig_time.update_layout(
                    title="Performance Temporal da Campanha",
                    xaxis_title="Data",
                    yaxis=dict(title="Gasto (R$)", side="left"),
                    yaxis2=dict(title="Impressões", side="right", overlaying="y"),
                    hovermode='x unified'
                )
                
                st.plotly_chart(fig_time, width='stretch')
            
            # Análise de audiência
            st.subheader("👥 Análise de Audiência")
            
            audience_data = components['meta_api'].get_audience_insights(campaign_id)
            
            if audience_data:
                col1, col2 = st.columns(2)
                
                with col1:
                    # Distribuição por idade
                    age_data = audience_data.get('age_distribution', {})
                    if age_data:
                        fig_age = px.pie(
                            values=list(age_data.values()),
                            names=list(age_data.keys()),
                            title="Distribuição por Idade"
                        )
                        st.plotly_chart(fig_age, width='stretch')
                
                with col2:
                    # Distribuição por gênero
                    gender_data = audience_data.get('gender_distribution', {})
                    if gender_data:
                        fig_gender = px.bar(
                            x=list(gender_data.keys()),
                            y=list(gender_data.values()),
                            title="Distribuição por Gênero"
                        )
                        st.plotly_chart(fig_gender, width='stretch')

def show_file_upload(components: Dict):
    """Página de upload de arquivos para MinIO"""
    st.title("📤 Upload de Arquivos")
    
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
        type=['csv', 'xlsx', 'json', 'txt', 'pdf', 'png', 'jpg', 'jpeg'],
        help="Arquivos suportados: CSV, Excel, JSON, TXT, PDF, imagens"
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
                    
                    # Fazer upload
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
                    
                    if success:
                        st.success(f"✅ Arquivo '{uploaded_file.name}' enviado com sucesso!")
                        st.info(f"📁 Localização: {target_folder}/{unique_filename}" if target_folder else f"📁 Localização: {unique_filename}")
                    else:
                        st.error("❌ Erro ao fazer upload do arquivo")
                        
                except Exception as e:
                    st.error(f"❌ Erro ao fazer upload: {str(e)}")
    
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
    """Chat assistant integrado via webhook"""
    st.title("💬 Chat Assistant")
    
    st.info("💡 Faça perguntas sobre suas campanhas e obtenha insights automatizados!")
    
    # Histórico do chat
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    # Exibir histórico
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    # Input do usuário
    if prompt := st.chat_input("Digite sua pergunta sobre as campanhas..."):
        # Adicionar mensagem do usuário
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.write(prompt)
        
        # Processar resposta via webhook
        with st.chat_message("assistant"):
            with st.spinner("Processando..."):
                response = components['webhook_chat'].send_message(prompt)
                
                if response:
                    st.write(response)
                    st.session_state.chat_history.append({"role": "assistant", "content": response})
                else:
                    error_msg = "Desculpe, não consegui processar sua pergunta no momento."
                    st.write(error_msg)
                    st.session_state.chat_history.append({"role": "assistant", "content": error_msg})

def show_settings(components: Dict):
    """Página de configurações"""
    st.title("⚙️ Configurações")
    
    tab1, tab2, tab3, tab4 = st.tabs(["API Meta", "Webhook", "Banco de Dados", "MinIO Storage"])
    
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

if __name__ == "__main__":
    main()
