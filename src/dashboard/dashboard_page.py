import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Dict
from .cache_utils import get_campaigns_data, clear_cache

def show_dashboard(components: Dict):
    """Dashboard principal com métricas gerais - versão profissional"""

    from .components import update_last_activity
    update_last_activity()

    st.title("📊 Dashboard - Meta Ads")

    # Botão para atualizar
    if st.button("🔄 Atualizar Dados"):
        clear_cache()
        st.success("Dados atualizados com sucesso!")
        st.rerun()

    # Buscar dados
    campaigns_data = get_campaigns_data(components['meta_api'])

    if not campaigns_data:
        st.info("Nenhuma campanha encontrada. Verifique a conexão com a API do Meta Ads.")
        return

    processed_data = components['data_processor'].process_campaigns_data(campaigns_data)

    # ==========================
    # KPIs principais
    # ==========================
    st.subheader("📌 Visão Geral")

    total_spend = processed_data['spend'].sum() if 'spend' in processed_data.columns else 0
    total_revenue = processed_data['revenue'].sum() if 'revenue' in processed_data.columns else 0
    total_conversions = processed_data['conversions'].sum() if 'conversions' in processed_data.columns else 0
    avg_roas = processed_data['roas'].mean() if 'roas' in processed_data.columns else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💰 Investimento Total", f"R$ {total_spend:,.2f}")
    with col2:
        st.metric("📦 Receita Total", f"R$ {total_revenue:,.2f}")
    with col3:
        st.metric("📊 ROAS Médio", f"{avg_roas:.2f}x")
    with col4:
        cost_per_conv = (total_spend / total_conversions) if total_conversions > 0 else 0
        st.metric("🎯 Custo por Conversão", f"R$ {cost_per_conv:,.2f}")

    # ==========================
    # KPIs secundários
    # ==========================
    st.subheader("📈 Métricas Secundárias")
    col5, col6, col7, col8 = st.columns(4)

    with col5:
        total_impressions = processed_data['impressions'].sum() if 'impressions' in processed_data.columns else 0
        st.metric("👀 Impressões", f"{total_impressions:,}")
    with col6:
        total_clicks = processed_data['clicks'].sum() if 'clicks' in processed_data.columns else 0
        st.metric("🖱️ Cliques", f"{total_clicks:,}")
    with col7:
        avg_ctr = processed_data['ctr'].mean() if 'ctr' in processed_data.columns else 0
        st.metric("📌 CTR Médio", f"{avg_ctr:.2%}")
    with col8:
        avg_cpc = processed_data['cpc'].mean() if 'cpc' in processed_data.columns else 0
        st.metric("💵 CPC Médio", f"R$ {avg_cpc:.2f}")

    # ==========================
    # Tendência temporal
    # ==========================
    if 'date_start' in processed_data.columns and len(processed_data) > 1:
        st.subheader("📈 Evolução do Investimento")
        fig_spend_trend = px.line(
            processed_data.sort_values('date_start'),
            x='date_start',
            y='spend',
            labels={'date_start': 'Data', 'spend': 'Gasto (R$)'},
            title="Evolução de Gastos"
        )
        st.plotly_chart(fig_spend_trend, use_container_width=True)

    # ==========================
    # Distribuição e Comparativos
    # ==========================
    st.subheader("📊 Distribuição e Comparativos")
    col1, col2 = st.columns(2)

    with col1:
        if 'spend' in processed_data.columns and 'campaign_name' in processed_data.columns:
            top_spend_campaigns = processed_data.nlargest(10, 'spend')
            fig_spend = px.bar(
                top_spend_campaigns,
                x='campaign_name',
                y='spend',
                color='spend',
                color_continuous_scale='Blues',
                title="Top 10 Campanhas por Gasto"
            )
            fig_spend.update_layout(xaxis_tickangle=45, height=400)
            st.plotly_chart(fig_spend, use_container_width=True)

    with col2:
        if 'cpc' in processed_data.columns and 'ctr' in processed_data.columns:
            fig_scatter = px.scatter(
                processed_data,
                x='cpc',
                y='ctr',
                size='impressions',
                color='spend',
                hover_data=['campaign_name'],
                labels={'cpc': 'CPC (R$)', 'ctr': 'CTR (%)'},
                title="CTR vs CPC"
            )
            st.plotly_chart(fig_scatter, use_container_width=True)

    if 'objective' in processed_data.columns:
        st.subheader("🎯 Distribuição por Objetivo")
        objective_summary = processed_data.groupby('objective').agg({
            'spend': 'sum',
            'impressions': 'sum',
            'clicks': 'sum',
            'conversions': 'sum'
        }).reset_index()

        fig_objective = px.pie(
            objective_summary,
            values='spend',
            names='objective',
            title='Distribuição de Gasto por Objetivo'
        )
        st.plotly_chart(fig_objective, use_container_width=True)

    # ==========================
    # Tabela de campanhas
    # ==========================
    st.subheader("📋 Detalhamento de Campanhas")
    display_columns = [
        'campaign_name', 'status', 'objective', 'spend',
        'impressions', 'clicks', 'ctr', 'cpc', 'cpm',
        'conversions', 'roas'
    ]
    available_columns = [c for c in display_columns if c in processed_data.columns]

    if available_columns and len(processed_data) > 0:
        st.dataframe(
            processed_data[available_columns].sort_values('spend', ascending=False),
            use_container_width=True,
            height=600
        )

        # Exportação
        st.markdown("### 📥 Exportar Dados")
        csv = processed_data[available_columns].to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Baixar CSV",
            data=csv,
            file_name=f"campanhas_meta_ads_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime='text/csv'
        )
    else:
        st.info("Nenhuma campanha disponível para exibir na tabela.")
