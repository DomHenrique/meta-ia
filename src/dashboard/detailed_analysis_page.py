"""
Página de análise detalhada
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List
from datetime import datetime, timedelta
from .cache_utils import get_campaign_time_series, get_audience_insights, get_campaign_details, clear_cache, get_segmentation_options, get_campaigns_data
from .components import update_last_activity


def show_detailed_analysis(components: Dict):
    """Página de análise detalhada"""
    # Atualizar atividade do usuário
    update_last_activity()

    # Configuração de layout wide para aproveitar toda a tela
    st.set_page_config(layout="wide")
    
    # =====================
    # HEADER PRINCIPAL
    # =====================
    header_col1, header_col2, header_col3 = st.columns([6, 2, 2])
    with header_col1:
        st.title("🎯 Central de Performance")
        st.caption("Análise integrada de campanhas e audiências")
    with header_col2:
        st.metric("Data de Análise", datetime.now().strftime("%d/%m/%Y"))
    with header_col3:
        if st.button("🔄 Atualizar Dados", use_container_width=True):
            clear_cache()
            st.success("Dados atualizados!")
            st.rerun()

    # Buscar todas as campanhas através do cache
    all_campaigns_data = get_campaigns_data(components['meta_api'])
    
    # Extrair lista de campanhas para o selectbox
    if all_campaigns_data:
        campaigns_list = []
        for campaign in all_campaigns_data:
            campaign_id = campaign.get('campaign_id') or campaign.get('id')
            campaign_name = campaign.get('campaign_name') or campaign.get('name', 'Campanha sem nome')
            if campaign_id:
                campaigns_list.append({
                    'id': str(campaign_id),
                    'name': str(campaign_name)
                })
    else:
        campaigns_list = []

    if not campaigns_list:
        st.info("📊 Não há campanhas disponíveis para análise. Crie uma nova campanha para começar.")
        return

    # =====================
    # BARRA DE FILTROS SUPERIOR
    # =====================
    with st.container():
        st.markdown("### 🎛️ Painel de Controle")
        
        # Linha de filtros principais
        filter_col1, filter_col2, filter_col3, filter_col4 = st.columns([3, 2, 2, 1])
        
        with filter_col1:
            # Seleção de campanhas com multiselect
            default_campaigns = [c['id'] for c in campaigns_list[:5]]  # Primeiras 5 como padrão
            selected_campaign_ids = st.multiselect(
                "📍 Campanhas",
                options=[c['id'] for c in campaigns_list],
                default=default_campaigns,
                format_func=lambda x: next((c['name'] for c in campaigns_list if c['id'] == x), x),
                help="Selecione as campanhas para análise"
            )
        
        with filter_col2:
            # Período com date_input
            col_start, col_end = st.columns(2)
            with col_start:
                start_date = st.date_input(
                    "De",
                    value=datetime.now() - timedelta(days=30),
                    max_value=datetime.now()
                )
            with col_end:
                end_date = st.date_input(
                    "Até",
                    value=datetime.now(),
                    max_value=datetime.now()
                )
            date_range = (start_date, end_date)
        
        with filter_col3:
            # Tipo de visualização
            view_type = st.selectbox(
                "📊 Visualização",
                ["Dashboard Executivo", "Análise Detalhada", "Comparativo"],
                help="Escolha o tipo de visualização"
            )
        
        with filter_col4:
            # Botão de aplicar filtros
            apply_main_filters = st.button("Aplicar", type="primary", use_container_width=True)

    # =====================
    # FILTROS AVANÇADOS (Expander)
    # =====================
    with st.expander("⚙️ Filtros Avançados de Segmentação"):
        seg_options = get_segmentation_options(components['meta_api'])
        
        seg_col1, seg_col2, seg_col3, seg_col4, seg_col5 = st.columns(5)
        
        with seg_col1:
            selected_platforms = st.multiselect(
                "Plataformas",
                options=seg_options['platforms'][1:],
                default=[]
            )
        
        with seg_col2:
            selected_ages = st.multiselect(
                "Faixa Etária",
                options=seg_options['age_groups'][1:],
                default=[]
            )
        
        with seg_col3:
            selected_genders = st.multiselect(
                "Gênero",
                options=seg_options['genders'][1:],
                default=[]
            )
        
        with seg_col4:
            selected_devices = st.multiselect(
                "Dispositivos",
                options=seg_options['devices'][1:],
                default=[]
            )
        
        with seg_col5:
            selected_regions = st.multiselect(
                "Regiões",
                options=seg_options['regions'][1:],
                default=[]
            )

    # Preparar filtros
    breakdown_filters = {
        'platforms': selected_platforms,
        'ages': selected_ages,
        'genders': selected_genders,
        'devices': selected_devices,
        'regions': selected_regions
    }

    # Verificar se há campanhas selecionadas
    if not selected_campaign_ids:
        st.warning("⚠️ Por favor, selecione pelo menos uma campanha para análise.")
        return

    # =====================
    # KPIs PRINCIPAIS
    # =====================
    st.markdown("---")
    
    # Obter dados agregados
    aggregated_metrics = get_aggregated_campaign_data(
        components['meta_api'], 
        selected_campaign_ids, 
        breakdown_filters, 
        date_range
    )
    
    if aggregated_metrics:
        # Container para KPIs com fundo destacado
        with st.container():
            st.markdown("### 📊 Indicadores-Chave de Performance")
            
            # KPIs principais em destaque
            kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
            
            with kpi_col1:
                st.metric(
                    "💰 Investimento Total",
                    f"R$ {aggregated_metrics['total_spend']:,.2f}",
                    help="Valor total investido no período"
                )
            
            with kpi_col2:
                roas = (aggregated_metrics['total_conversions'] * 100.0) / aggregated_metrics['total_spend'] if aggregated_metrics['total_spend'] > 0 else 0
                delta_roas = "+" if roas > 2.5 else "-"
                st.metric(
                    "📈 ROAS",
                    f"{roas:.2f}x",
                    f"{delta_roas}{abs(roas - 2.5):.1f}",
                    help="Retorno sobre investimento em publicidade"
                )
            
            with kpi_col3:
                cpa = aggregated_metrics['total_spend'] / aggregated_metrics['total_conversions'] if aggregated_metrics['total_conversions'] > 0 else 0
                st.metric(
                    "🎯 CPA",
                    f"R$ {cpa:.2f}",
                    help="Custo por aquisição"
                )
            
            with kpi_col4:
                ctr = (aggregated_metrics['total_clicks'] / aggregated_metrics['total_impressions'] * 100) if aggregated_metrics['total_impressions'] > 0 else 0
                delta_ctr = "+" if ctr > 1.5 else "-"
                st.metric(
                    "👆 CTR",
                    f"{ctr:.2f}%",
                    f"{delta_ctr}{abs(ctr - 1.5):.1f}%",
                    help="Taxa de cliques"
                )
            
            with kpi_col5:
                st.metric(
                    "🛒 Conversões",
                    f"{aggregated_metrics['total_conversions']:,}",
                    help="Total de conversões no período"
                )
            
            # KPIs secundários
            st.markdown("")
            kpi2_col1, kpi2_col2, kpi2_col3, kpi2_col4, kpi2_col5, kpi2_col6 = st.columns(6)
            
            with kpi2_col1:
                st.metric("👁️ Impressões", f"{aggregated_metrics['total_impressions']/1000:.1f}K")
            
            with kpi2_col2:
                st.metric("🎯 Alcance", f"{aggregated_metrics['total_reach']/1000:.1f}K")
            
            with kpi2_col3:
                st.metric("👆 Cliques", f"{aggregated_metrics['total_clicks']:,}")
            
            with kpi2_col4:
                cpc = aggregated_metrics['total_spend'] / aggregated_metrics['total_clicks'] if aggregated_metrics['total_clicks'] > 0 else 0
                st.metric("💵 CPC", f"R$ {cpc:.2f}")
            
            with kpi2_col5:
                cpm = (aggregated_metrics['total_spend'] / aggregated_metrics['total_impressions'] * 1000) if aggregated_metrics['total_impressions'] > 0 else 0
                st.metric("📊 CPM", f"R$ {cpm:.2f}")
            
            with kpi2_col6:
                frequency = aggregated_metrics['total_impressions'] / aggregated_metrics['total_reach'] if aggregated_metrics['total_reach'] > 0 else 0
                st.metric("🔄 Frequência", f"{frequency:.2f}")

    # =====================
    # GRÁFICOS PRINCIPAIS
    # =====================
    st.markdown("---")
    
    # Criar layout de duas colunas para gráficos
    graph_col1, graph_col2 = st.columns([3, 2])
    
    with graph_col1:
        # Gráfico temporal principal
        st.markdown("### 📈 Evolução Temporal")
        
        time_series_data = get_aggregated_time_series(
            components['meta_api'], 
            selected_campaign_ids, 
            breakdown_filters, 
            date_range
        )
        
        if time_series_data and len(time_series_data) > 0:
            df_time = pd.DataFrame(time_series_data)
            
            if 'date_start' in df_time.columns:
                df_time['date'] = pd.to_datetime(df_time['date_start'])
                df_time = df_time.sort_values('date')
                
                # Criar gráfico com subplots
                fig = make_subplots(
                    rows=2, cols=1,
                    shared_xaxes=True,
                    vertical_spacing=0.1,
                    row_heights=[0.7, 0.3],
                    subplot_titles=("Métricas Principais", "Taxa de Conversão")
                )
                
                # Gráfico principal - Gasto e Conversões
                if 'spend' in df_time.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=df_time['date'],
                            y=df_time['spend'],
                            name='Investimento',
                            line=dict(color='#1f77b4', width=3),
                            mode='lines+markers',
                            marker=dict(size=8),
                            fill='tozeroy',
                            fillcolor='rgba(31, 119, 180, 0.1)'
                        ),
                        row=1, col=1
                    )
                
                if 'conversions' in df_time.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=df_time['date'],
                            y=df_time['conversions'],
                            name='Conversões',
                            line=dict(color='#ff7f0e', width=3),
                            mode='lines+markers',
                            marker=dict(size=8),
                            yaxis='y2'
                        ),
                        row=1, col=1
                    )
                
                # Gráfico secundário - CTR
                if 'ctr' in df_time.columns:
                    fig.add_trace(
                        go.Bar(
                            x=df_time['date'],
                            y=df_time['ctr'],
                            name='CTR (%)',
                            marker_color='#2ca02c',
                            opacity=0.7
                        ),
                        row=2, col=1
                    )
                
                # Configurar layout
                fig.update_layout(
                    height=500,
                    showlegend=True,
                    hovermode='x unified',
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    font=dict(size=12),
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    ),
                    yaxis2=dict(
                        title="Conversões",
                        overlaying='y',
                        side='right'
                    )
                )
                
                fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128, 128, 128, 0.2)')
                fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='rgba(128, 128, 128, 0.2)')
                
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Dados temporais não disponíveis")
    
    with graph_col2:
        # Gráficos de distribuição
        st.markdown("### 🎯 Distribuição de Performance")
        
        # Tabs para diferentes visualizações
        tab1, tab2, tab3 = st.tabs(["Plataformas", "Demografia", "Dispositivos"])
        
        audience_data = get_aggregated_audience_insights(
            components['meta_api'], 
            selected_campaign_ids, 
            breakdown_filters
        )
        
        with tab1:
            platform_data = audience_data.get('platform_distribution', {}) if audience_data else {}
            if platform_data:
                platform_df = pd.DataFrame(list(platform_data.items()), columns=['Plataforma', 'Impressões'])
                
                fig_platform = go.Figure(data=[
                    go.Pie(
                        labels=platform_df['Plataforma'],
                        values=platform_df['Impressões'],
                        hole=0.4,
                        marker=dict(colors=px.colors.qualitative.Set3)
                    )
                ])
                
                fig_platform.update_layout(
                    height=350,
                    showlegend=True,
                    plot_bgcolor='white',
                    paper_bgcolor='white'
                )
                
                st.plotly_chart(fig_platform, use_container_width=True)
            else:
                st.info("Sem dados de plataforma")
        
        with tab2:
            age_data = audience_data.get('age_distribution', {}) if audience_data else {}
            gender_data = audience_data.get('gender_distribution', {}) if audience_data else {}
            
            if age_data or gender_data:
                # Criar subplot com idade e gênero
                fig_demo = make_subplots(
                    rows=2, cols=1,
                    subplot_titles=("Faixa Etária", "Gênero"),
                    vertical_spacing=0.15
                )
                
                if age_data:
                    age_df = pd.DataFrame(list(age_data.items()), columns=['Idade', 'Impressões'])
                    age_df = age_df.sort_values('Impressões', ascending=True)
                    
                    fig_demo.add_trace(
                        go.Bar(
                            x=age_df['Impressões'],
                            y=age_df['Idade'],
                            orientation='h',
                            marker_color='#3498db',
                            text=age_df['Impressões'],
                            textposition='auto'
                        ),
                        row=1, col=1
                    )
                
                if gender_data:
                    gender_df = pd.DataFrame(list(gender_data.items()), columns=['Gênero', 'Impressões'])
                    
                    fig_demo.add_trace(
                        go.Bar(
                            x=gender_df['Gênero'],
                            y=gender_df['Impressões'],
                            marker_color=['#3498db', '#e74c3c'],
                            text=gender_df['Impressões'],
                            textposition='auto'
                        ),
                        row=2, col=1
                    )
                
                fig_demo.update_layout(
                    height=350,
                    showlegend=False,
                    plot_bgcolor='white',
                    paper_bgcolor='white'
                )
                
                st.plotly_chart(fig_demo, use_container_width=True)
            else:
                st.info("Sem dados demográficos")
        
        with tab3:
            device_data = audience_data.get('device_distribution', {}) if audience_data else {}
            if device_data:
                device_df = pd.DataFrame(list(device_data.items()), columns=['Dispositivo', 'Impressões'])
                
                fig_device = go.Figure(data=[
                    go.Bar(
                        x=device_df['Dispositivo'],
                        y=device_df['Impressões'],
                        marker_color='#9b59b6',
                        text=device_df['Impressões'],
                        textposition='auto'
                    )
                ])
                
                fig_device.update_layout(
                    height=350,
                    showlegend=False,
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    yaxis_title="Impressões"
                )
                
                st.plotly_chart(fig_device, use_container_width=True)
            else:
                st.info("Sem dados de dispositivo")

    # =====================
    # TABELA COMPARATIVA DE CAMPANHAS
    # =====================
    st.markdown("---")
    st.markdown("### 📊 Análise Comparativa de Campanhas")
    
    # Obter dados individuais das campanhas
    campaign_comparison_data = []
    for campaign_id in selected_campaign_ids[:10]:
        campaign_info = next((c for c in campaigns_list if c['id'] == campaign_id), None)
        if campaign_info:
            campaign_data = get_campaign_data_with_filters(
                components['meta_api'], 
                campaign_id, 
                breakdown_filters, 
                date_range
            )
            if campaign_data:
                campaign_comparison_data.append({
                    'Campanha': campaign_info['name'][:30],
                    'Investimento': campaign_data.get('spend', 0),
                    'Impressões': campaign_data.get('impressions', 0),
                    'Cliques': campaign_data.get('clicks', 0),
                    'CTR (%)': (campaign_data.get('clicks', 0) / campaign_data.get('impressions', 1)) * 100 if campaign_data.get('impressions', 0) > 0 else 0,
                    'CPC': campaign_data.get('spend', 0) / campaign_data.get('clicks', 1) if campaign_data.get('clicks', 0) > 0 else 0,
                    'Conversões': campaign_data.get('conversions', 0),
                    'CPA': campaign_data.get('spend', 0) / campaign_data.get('conversions', 1) if campaign_data.get('conversions', 0) > 0 else 0,
                    'ROAS': (campaign_data.get('conversions', 0) * 100.0) / campaign_data.get('spend', 1) if campaign_data.get('spend', 1) > 0 else 0
                })
    
    if campaign_comparison_data:
        df_comparison = pd.DataFrame(campaign_comparison_data)
        
        # Criar duas colunas para gráfico e tabela
        comp_col1, comp_col2 = st.columns([2, 3])
        
        with comp_col1:
            # Gráfico de comparação de ROAS
            fig_roas = go.Figure(data=[
                go.Bar(
                    x=df_comparison['ROAS'],
                    y=df_comparison['Campanha'],
                    orientation='h',
                    marker_color=df_comparison['ROAS'].apply(
                        lambda x: '#27ae60' if x > 3 else '#e74c3c' if x < 1 else '#f39c12'
                    ),
                    text=df_comparison['ROAS'].apply(lambda x: f'{x:.2f}x'),
                    textposition='auto'
                )
            ])
            
            fig_roas.update_layout(
                title="ROAS por Campanha",
                height=400,
                xaxis_title="ROAS",
                plot_bgcolor='white',
                paper_bgcolor='white'
            )
            
            st.plotly_chart(fig_roas, use_container_width=True)
        
        with comp_col2:
            # Formatar a tabela para exibição
            df_display = df_comparison.copy()
            df_display['Investimento'] = df_display['Investimento'].apply(lambda x: f'R$ {x:,.2f}')
            df_display['Impressões'] = df_display['Impressões'].apply(lambda x: f'{x:,}')
            df_display['Cliques'] = df_display['Cliques'].apply(lambda x: f'{x:,}')
            df_display['CTR (%)'] = df_display['CTR (%)'].apply(lambda x: f'{x:.2f}%')
            df_display['CPC'] = df_display['CPC'].apply(lambda x: f'R$ {x:.2f}')
            df_display['Conversões'] = df_display['Conversões'].apply(lambda x: f'{x:,}')
            df_display['CPA'] = df_display['CPA'].apply(lambda x: f'R$ {x:.2f}')
            df_display['ROAS'] = df_display['ROAS'].apply(lambda x: f'{x:.2f}x')
            
            # Estilizar a tabela
            st.dataframe(
                df_display,
                use_container_width=True,
                height=400,
                hide_index=True
            )

    # =====================
    # FOOTER COM EXPORTAÇÃO
    # =====================
    st.markdown("---")
    
    footer_col1, footer_col2, footer_col3, footer_col4 = st.columns([1, 1, 1, 3])
    
    with footer_col1:
        if time_series_data and len(time_series_data) > 0:
            df_export = pd.DataFrame(time_series_data)
            csv = df_export.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Exportar Temporal",
                data=csv,
                file_name=f"dados_temporais_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime='text/csv',
                use_container_width=True
            )
    
    with footer_col2:
        if audience_data and any(audience_data.values()):
            all_audience_data = []
            for key, value in audience_data.items():
                if value:
                    for sub_key, sub_value in value.items():
                        all_audience_data.append({
                            'Categoria': key.replace('_distribution', ''),
                            'Segmento': sub_key,
                            'Valor': sub_value
                        })
            
            if all_audience_data:
                df_audience_export = pd.DataFrame(all_audience_data)
                csv_audience = df_audience_export.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Exportar Audiência",
                    data=csv_audience,
                    file_name=f"dados_audiencia_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime='text/csv',
                    use_container_width=True
                )
    
    with footer_col3:
        if campaign_comparison_data:
            df_comparison_export = pd.DataFrame(campaign_comparison_data)
            csv_comparison = df_comparison_export.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Exportar Comparativo",
                data=csv_comparison,
                file_name=f"comparacao_campanhas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime='text/csv',
                use_container_width=True
            )
    
    with footer_col4:
        st.caption(f"Última atualização: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")

# =====================
# FUNÇÕES AUXILIARES (mantidas sem alteração)
# =====================

def get_aggregated_campaign_data(meta_api, campaign_ids, filters, date_range):
    """Obtém dados agregados de múltiplas campanhas"""
    total_spend = 0
    total_impressions = 0
    total_clicks = 0
    total_reach = 0
    total_conversions = 0
    
    for campaign_id in campaign_ids:
        campaign_data = get_campaign_data_with_filters(meta_api, campaign_id, filters, date_range)
        if campaign_data:
            total_spend += float(campaign_data.get('spend', 0))
            total_impressions += int(campaign_data.get('impressions', 0))
            total_clicks += int(campaign_data.get('clicks', 0))
            total_reach += int(campaign_data.get('reach', 0))
            total_conversions += int(campaign_data.get('conversions', 0))
    
    return {
        'total_spend': total_spend,
        'total_impressions': total_impressions,
        'total_clicks': total_clicks,
        'total_reach': total_reach,
        'total_conversions': total_conversions
    }

def get_campaign_data_with_filters(meta_api, campaign_id, filters, date_range):
    """Obtém dados de uma campanha com filtros aplicados"""
    try:
        insights_params = {
            "fields": "spend,impressions,clicks,reach,frequency,actions,ctr,cpc,cpm,action_values,date_start,date_stop",
            "limit": 1000
        }
        
        if date_range and len(date_range) == 2:
            start_date, end_date = date_range
            if isinstance(start_date, datetime):
                start_str = start_date.strftime('%Y-%m-%d')
            else:
                start_str = start_date.strftime('%Y-%m-%d')
                
            if isinstance(end_date, datetime):
                end_str = end_date.strftime('%Y-%m-%d')
            else:
                end_str = end_date.strftime('%Y-%m-%d')
            
            insights_params['time_range'] = f"{{'since':'{start_str}','until':'{end_str}'}}"
        else:
            insights_params['date_preset'] = 'last_30d'
        
        breakdowns = []
        filtering = []
        
        if filters.get('platforms') and len(filters['platforms']) > 0:
            breakdowns.append('platform')
            filtering.append({'field': 'platform', 'operator': 'IN', 'value': filters['platforms']})
            
        if filters.get('ages') and len(filters['ages']) > 0:
            breakdowns.append('age')
            filtering.append({'field': 'age', 'operator': 'IN', 'value': filters['ages']})
            
        if filters.get('genders') and len(filters['genders']) > 0:
            breakdowns.append('gender')
            filtering.append({'field': 'gender', 'operator': 'IN', 'value': filters['genders']})
            
        if filters.get('devices') and len(filters['devices']) > 0:
            breakdowns.append('device_platform')
            filtering.append({'field': 'device_platform', 'operator': 'IN', 'value': filters['devices']})
            
        if filters.get('regions') and len(filters['regions']) > 0:
            breakdowns.append('region')
            filtering.append({'field': 'region', 'operator': 'IN', 'value': filters['regions']})
        
        if breakdowns:
            insights_params["breakdowns"] = list(set(breakdowns))
            
        if filtering:
            insights_params["filtering"] = filtering

        insights_resp = meta_api._make_request(f"{campaign_id}/insights", insights_params)

        if insights_resp and 'data' in insights_resp and insights_resp['data']:
            total_spend = 0
            total_impressions = 0
            total_clicks = 0
            total_reach = 0
            total_conversions = 0
            
            for insight in insights_resp['data']:
                total_spend += float(insight.get('spend', 0))
                total_impressions += int(insight.get('impressions', 0))
                total_clicks += int(insight.get('clicks', 0))
                total_reach += int(insight.get('reach', 0))
                
                actions = insight.get('actions', [])
                for action in actions:
                    if action.get('action_type') == 'purchase':
                        total_conversions += int(action.get('value', 0))
                        break
            
            return {
                'spend': total_spend,
                'impressions': total_impressions,
                'clicks': total_clicks,
                'reach': total_reach,
                'conversions': total_conversions,
                'ctr': (total_clicks / total_impressions * 100) if total_impressions > 0 else 0,
                'cpc': total_spend / total_clicks if total_clicks > 0 else 0,
                'cpm': (total_spend / total_impressions * 1000) if total_impressions > 0 else 0,
                'roas': (total_conversions * 100.0) / total_spend if total_spend > 0 else 0
            }
        return None
    except Exception as e:
        return None

def get_aggregated_time_series(meta_api, campaign_ids, filters, date_range):
    """Obtém dados temporais agregados de múltiplas campanhas"""
    all_time_data = []
    
    for campaign_id in campaign_ids:
        try:
            params = {
                "fields": "date_start,spend,impressions,clicks,reach,ctr,cpc,cpm,actions",
                "time_increment": 1,
                "limit": 1000
            }
            
            if date_range and len(date_range) == 2:
                start_date, end_date = date_range
                if isinstance(start_date, datetime):
                    start_str = start_date.strftime('%Y-%m-%d')
                else:
                    start_str = start_date.strftime('%Y-%m-%d')
                    
                if isinstance(end_date, datetime):
                    end_str = end_date.strftime('%Y-%m-%d')
                else:
                    end_str = end_date.strftime('%Y-%m-%d')
                
                params['time_range'] = f"{{'since':'{start_str}','until':'{end_str}'}}"
            else:
                params['date_preset'] = 'last_30d'
            
            breakdowns = []
            filtering = []
            
            if filters.get('platforms') and len(filters['platforms']) > 0:
                breakdowns.append('platform')
                filtering.append({'field': 'platform', 'operator': 'IN', 'value': filters['platforms']})
                
            if filters.get('ages') and len(filters['ages']) > 0:
                breakdowns.append('age')
                filtering.append({'field': 'age', 'operator': 'IN', 'value': filters['ages']})
                
            if filters.get('genders') and len(filters['genders']) > 0:
                breakdowns.append('gender')
                filtering.append({'field': 'gender', 'operator': 'IN', 'value': filters['genders']})
                
            if filters.get('devices') and len(filters['devices']) > 0:
                breakdowns.append('device_platform')
                filtering.append({'field': 'device_platform', 'operator': 'IN', 'value': filters['devices']})
                
            if filters.get('regions') and len(filters['regions']) > 0:
                breakdowns.append('region')
                filtering.append({'field': 'region', 'operator': 'IN', 'value': filters['regions']})
            
            if breakdowns:
                params["breakdowns"] = list(set(breakdowns))
                
            if filtering:
                params["filtering"] = filtering

            response = meta_api._make_request(f"{campaign_id}/insights", params)
            
            if response and 'data' in response:
                processed_data = []
                for item in response['data']:
                    actions = item.get('actions', [])
                    conversions = 0
                    for action in actions:
                        if action.get('action_type') == 'purchase':
                            conversions = float(action.get('value', 0))
                            break
                    
                    item['conversions'] = conversions
                    processed_data.append(item)
                
                all_time_data.extend(processed_data)
        except Exception as e:
            pass
    
    if all_time_data:
        df = pd.DataFrame(all_time_data)
        
        numeric_columns = ['spend', 'impressions', 'clicks', 'reach', 'ctr', 'cpc', 'cpm', 'conversions']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        df['date_start'] = pd.to_datetime(df['date_start'], errors='coerce')
        df = df.dropna(subset=['date_start'])
        
        available_columns = ['spend', 'impressions', 'clicks', 'reach']
        if 'conversions' in df.columns:
            available_columns.append('conversions')
        
        agg_dict = {col: 'sum' for col in available_columns if col in df.columns}
        aggregated = df.groupby('date_start').agg(agg_dict).reset_index()
        
        if 'clicks' in aggregated.columns and 'impressions' in aggregated.columns:
            aggregated['ctr'] = (aggregated['clicks'] / aggregated['impressions'] * 100).fillna(0)
        if 'spend' in aggregated.columns and 'clicks' in aggregated.columns:
            aggregated['cpc'] = (aggregated['spend'] / aggregated['clicks']).fillna(0)
        if 'spend' in aggregated.columns and 'impressions' in aggregated.columns:
            aggregated['cpm'] = (aggregated['spend'] / aggregated['impressions'] * 1000).fillna(0)
        
        return aggregated.to_dict('records')
    
    return []

def get_aggregated_audience_insights(meta_api, campaign_ids, filters):
    """Obtém insights de audiência agregados de múltiplas campanhas"""
    all_audience_data = {
        'age_distribution': {},
        'gender_distribution': {},
        'platform_distribution': {},
        'device_distribution': {},
        'region_distribution': {}
    }
    
    for campaign_id in campaign_ids:
        try:
            params = {
                "fields": "age,gender,platform,device_platform,region,impressions",
                "date_preset": "last_30d",
                "limit": 1000
            }
            
            breakdowns = []
            filtering = []
            
            if filters.get('platforms') and len(filters['platforms']) > 0:
                breakdowns.append('platform')
                filtering.append({'field': 'platform', 'operator': 'IN', 'value': filters['platforms']})
                
            if filters.get('ages') and len(filters['ages']) > 0:
                breakdowns.append('age')
                filtering.append({'field': 'age', 'operator': 'IN', 'value': filters['ages']})
                
            if filters.get('genders') and len(filters['genders']) > 0:
                breakdowns.append('gender')
                filtering.append({'field': 'gender', 'operator': 'IN', 'value': filters['genders']})
                
            if filters.get('devices') and len(filters['devices']) > 0:
                breakdowns.append('device_platform')
                filtering.append({'field': 'device_platform', 'operator': 'IN', 'value': filters['devices']})
                
            if filters.get('regions') and len(filters['regions']) > 0:
                breakdowns.append('region')
                filtering.append({'field': 'region', 'operator': 'IN', 'value': filters['regions']})
            
            if breakdowns:
                params["breakdowns"] = list(set(breakdowns))
                
            if filtering:
                params["filtering"] = filtering

            response = meta_api._make_request(f"{campaign_id}/insights", params)
            
            if response and 'data' in response:
                data = response['data']
                for item in data:
                    imp = int(item.get('impressions', 0))
                    if 'age' in item and item['age']:
                        all_audience_data['age_distribution'][item['age']] = all_audience_data['age_distribution'].get(item['age'], 0) + imp
                    if 'gender' in item and item['gender']:
                        all_audience_data['gender_distribution'][item['gender']] = all_audience_data['gender_distribution'].get(item['gender'], 0) + imp
                    if 'platform' in item and item['platform']:
                        all_audience_data['platform_distribution'][item['platform']] = all_audience_data['platform_distribution'].get(item['platform'], 0) + imp
                    if 'device_platform' in item and item['device_platform']:
                        all_audience_data['device_distribution'][item['device_platform']] = all_audience_data['device_distribution'].get(item['device_platform'], 0) + imp
                    if 'region' in item and item['region']:
                        all_audience_data['region_distribution'][item['region']] = all_audience_data['region_distribution'].get(item['region'], 0) + imp
        except Exception as e:
            pass
    
    return all_audience_data