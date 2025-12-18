import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict
import plotly.express as px
import plotly.graph_objects as go
from .cache_utils import get_campaigns_data, clear_cache

def show_campaigns(components: Dict):
    """Página de listagem e gestão de campanhas - Estrutura Profissional"""
    
    # Atualizar atividade do usuário
    from .components import update_last_activity
    update_last_activity()

    # === SIDEBAR DE NAVEGAÇÃO ===
    with st.sidebar:
        st.image("https://via.placeholder.com/40x40?text=SP", width=40)
        st.title("Streamlit Dashboard Pro")
        st.markdown("---")
        
        if st.button("🏠 Navegação"):
            pass
        if st.button("📊 Relatórios Detalhados"):
            pass
        
        st.markdown("---")
        st.caption("© 2024 | Meta Ads Analytics")

    # === CABEÇALHO PRINCIPAL ===
    st.title("Central de Performance")
    st.subheader("Análise integrada de campanhas e audiências")

    # === DATA E BOTÃO DE ATUALIZAÇÃO ===
    col_date, col_btn = st.columns([4, 1])
    with col_date:
        st.write(f"Data da Análise: {datetime.now().strftime('%d/%m/%Y')}")
    with col_btn:
        if st.button("Atualizar Dados"):
            clear_cache()
            st.success("✅ Dados atualizados com sucesso!")
            st.rerun()

    st.markdown("---")

    # === PAINEL DE CONTROLE ===
    st.header("Painel de Controle")

    # Seleção de plataformas
    platform_options = ["Google Ads", "Facebook Ads", "Instagram Ads", "LinkedIn Ads"]
    selected_platforms = st.multiselect(
        "Plataformas",
        options=platform_options,
        default=["Facebook Ads", "Instagram Ads"]
    )

    # Filtros de data e visualização
    col_start, col_end, col_view, col_dashboard = st.columns(4)
    with col_start:
        start_date = st.date_input("De:", value=datetime.now() - timedelta(days=30))
    with col_end:
        end_date = st.date_input("Até:", value=datetime.now())
    with col_view:
        view_type = st.selectbox("Visualização", ["Gráfico", "Tabela"])
    with col_dashboard:
        dashboard_type = st.selectbox("Dashboard Executivo", ["Padrão", "Detalhado"])

    # Botão aplicar filtros
    if st.button("Aplicar"):
        st.experimental_rerun()

    # === BUSCAR CAMPAIGNAS ===
    campaigns_list = components['meta_api'].get_campaigns_list()
    if not campaigns_list:
        st.info("ℹ️ Não há campanhas disponíveis.")
        return

    # Seleção de campanha
    selected_campaign = st.selectbox(
        "Selecione uma campanha:",
        campaigns_list,
        format_func=lambda x: x.get('name', 'Campanha sem nome')
    )
    campaign_id = selected_campaign['id'] if selected_campaign else None

    # === FILTROS AVANÇADOS ===
    st.header("Filtros Avançados de Segmentação")
    with st.expander("Abrir filtros"):
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.selectbox("Status", ["Todas", "Ativas", "Pausadas", "Finalizadas"])
        with col2:
            objective_filter = st.selectbox("Objetivo", ["Todos"] + sorted(set(c.get('objective', '') for c in get_campaigns_data(components['meta_api']))))
        with col3:
            date_range = st.date_input("Período", value=(start_date, end_date))

    # === BUSCAR DADOS FILTRADOS ===
    filtered_campaigns = get_campaigns_data(
        components['meta_api'],
        date_range=date_range,
        status=status_filter,
        objective=objective_filter
    )

    if campaign_id:
        filtered_campaigns = [c for c in filtered_campaigns if c.get('campaign_id') == campaign_id]

    if not filtered_campaigns:
        st.info("ℹ️ Nenhuma campanha encontrada com os filtros aplicados.")
        return

    df_campaigns = pd.DataFrame(filtered_campaigns)

    # === KPIs PRINCIPAIS (Cards) ===
    st.header("Indicadores-Chave de Performance")

    # Calculando métricas
    total_spend = df_campaigns['spend'].sum() if 'spend' in df_campaigns else 0
    avg_roas = df_campaigns['roas'].mean() if 'roas' in df_campaigns else 0
    avg_cpl = df_campaigns['cpc'].mean() if 'cpc' in df_campaigns else 0
    total_leads = df_campaigns['conversions'].sum() if 'conversions' in df_campaigns else 0

    # Metas fictícias (você pode carregar de config)
    meta_investimento = 18000
    meta_roas = 2.5
    meta_cpl = 40.0
    meta_leads = 400

    # Cálculo de variação
    var_investimento = ((total_spend - meta_investimento) / meta_investimento) * 100
    var_roas = ((avg_roas - meta_roas) / meta_roas) * 100
    var_cpl = ((avg_cpl - meta_cpl) / meta_cpl) * 100
    var_leads = ((total_leads - meta_leads) / meta_leads) * 100

    # Exibir KPIs em cards
    cols_kpi = st.columns(4)

    with cols_kpi[0]:
        st.metric("Investimento Total", f"R$ {total_spend:,.2f}", f"{var_investimento:+.1f}%")
        st.caption(f"Meta: R$ {meta_investimento:,.2f}")

    with cols_kpi[1]:
        st.metric("ROAS", f"{avg_roas:.1f}X", f"{var_roas:+.1f}%")
        st.caption(f"Meta: {meta_roas}X")

    with cols_kpi[2]:
        st.metric("CPL (Custo por Lead)", f"R$ {avg_cpl:.2f}", f"{var_cpl:+.1f}%")
        st.caption(f"Média: R$ {meta_cpl:.2f}")

    with cols_kpi[3]:
        st.metric("Leads Gerados", f"{total_leads:,}", f"{var_leads:+.1f}%")
        st.caption(f"Meta: {meta_leads:,}")

    st.markdown("---")

    # === GRÁFICOS ===
    st.header("Evolução Temporal")

    col_chart1, col_chart2 = st.columns(2)

    if 'date_start' in df_campaigns.columns and len(df_campaigns) > 1:
        fig_spend = px.line(df_campaigns, x='date_start', y='spend', title='Gasto ao Longo do Tempo')
        fig_spend.update_layout(template="plotly_dark")
        col_chart1.plotly_chart(fig_spend, use_container_width=True)

        fig_conversions = px.bar(df_campaigns, x='date_start', y='conversions', title='Conversões por Dia')
        fig_conversions.update_layout(template="plotly_dark")
        col_chart2.plotly_chart(fig_conversions, use_container_width=True)

    # === DISTRIBUIÇÃO DE PERFORMANCE ===
    st.header("Distribuição de Performance")
    tab1, tab2, tab3 = st.tabs(["Plataformas", "Demográfica", "Dispositivos"])
    
    with tab1:
        st.write("Sem dados de plataforma para o período selecionado.")

    with tab2:
        st.write("Dados demográficos não disponíveis.")

    with tab3:
        st.write("Dados de dispositivos não disponíveis.")

    # === TABELA DE CAMPAÑHAS ===
    st.header("Lista de Campanhas")
    display_columns = [
        'campaign_name', 'status', 'objective', 'spend', 
        'impressions', 'clicks', 'ctr', 'cpc', 'cpm', 
        'conversions', 'roas'
    ]
    
    available_cols = [col for col in display_columns if col in df_campaigns.columns]
    
    if available_cols:
        column_config = {}
        for col in available_cols:
            if col in ['spend', 'cpc', 'cpm']:
                column_config[col] = st.column_config.NumberColumn(col.replace('_', ' ').title(), format="R$ %.2f")
            elif col in ['ctr']:
                column_config[col] = st.column_config.NumberColumn("CTR", format="%.2f%%")
            elif col in ['roas']:
                column_config[col] = st.column_config.NumberColumn("ROAS", format="%.2fx")
            elif col in ['impressions', 'clicks', 'conversions']:
                column_config[col] = st.column_config.NumberColumn(col.replace('_', ' ').title(), format="%d")
            else:
                column_config[col] = st.column_config.TextColumn(col.replace('_', ' ').title())

        st.dataframe(df_campaigns[available_cols], use_container_width=True, column_config=column_config, height=300)

    # === EXPORTAÇÃO ===
    st.header("Exportar Dados")
    csv = df_campaigns.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Baixar dados como CSV",
        data=csv,
        file_name=f"campanhas_meta_ads_{datetime.now().strftime('%Y%m%d')}.csv",
        mime='text/csv'
    )