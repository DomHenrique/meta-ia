"""
Página de Planos de Campanha
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict
from .cache_utils import get_campaign_plans, get_campaign_plan_by_id, clear_cache

def show_plans(components: Dict):
    """Página para visualizar e gerenciar planos de campanha"""
    # Atualizar atividade do usuário
    from .components import update_last_activity
    update_last_activity()
    
    # Verificar se o usuário está logado
    if not st.session_state.get('user_id'):
        st.warning("Você precisa estar logado para visualizar seus planos de campanha.")
        return
    
    st.title("📋 Planos de Campanha")
    
    # Botão para atualizar dados
    if st.button("🔄 Atualizar Dados"):
        clear_cache()
        st.success("Dados atualizados com sucesso!")
        st.rerun()
    
    # Buscar planos do usuário
    user_plans = get_campaign_plans(
        components.get('db_manager'), 
        st.session_state.get('user_id')
    )
    
    if not user_plans:
        st.info("Você ainda não criou nenhum plano de campanha. Use o assistente de chat para criar seu primeiro plano!")
        return
    
    # Converter para DataFrame para facilitar a manipulação
    plans_data = []
    for plan in user_plans:
        plan_data = plan.get('plan_data', {})
        plan_details = plan_data.get('details', {})
        
        plans_data.append({
            'ID': plan.get('plan_id', '')[:8],
            'ID_Completo': plan.get('plan_id', ''),
            'Produto': plan_details.get('product_name', 'Não especificado'),
            'Objetivo': plan_details.get('campaign_objective', 'Não especificado'),
            'Orçamento': plan_details.get('budget', 'Não especificado'),
            'Data de Criação': plan.get('created_at', 'N/A'),
            'Data de Atualização': plan.get('updated_at', 'N/A')
        })
    
    df_plans = pd.DataFrame(plans_data)
    
    # Filtros
    st.subheader("🔎 Filtros")
    col1, col2 = st.columns(2)
    
    with col1:
        search_term = st.text_input("Buscar por produto ou objetivo")
    
    with col2:
        sort_option = st.selectbox(
            "Ordenar por",
            ["Data de Criação", "Produto", "Orçamento"]
        )
    
    # Aplicar filtros
    if search_term:
        df_plans = df_plans[
            df_plans['Produto'].str.contains(search_term, case=False) |
            df_plans['Objetivo'].str.contains(search_term, case=False)
        ]
    
    # Aplicar ordenação
    if sort_option == "Data de Criação":
        df_plans = df_plans.sort_values('Data de Criação', ascending=False)
    elif sort_option == "Produto":
        df_plans = df_plans.sort_values('Produto')
    elif sort_option == "Orçamento":
        # Converter orçamento para número para ordenação
        df_plans['Orçamento_Num'] = pd.to_numeric(
            df_plans['Orçamento'].str.replace('R$', '').str.replace(',', ''), 
            errors='coerce'
        )
        df_plans = df_plans.sort_values('Orçamento_Num', ascending=False)
        df_plans = df_plans.drop('Orçamento_Num', axis=1)
    
    # Métricas
    st.subheader("📊 Métricas")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total de Planos", len(df_plans))
    
    with col2:
        # Calcular orçamento total
        total_budget = 0
        for plan in user_plans:
            plan_data = plan.get('plan_data', {})
            plan_details = plan_data.get('details', {})
            budget_str = plan_details.get('budget', '0')
            try:
                budget = float(budget_str.replace('R$', '').replace(',', ''))
                total_budget += budget
            except:
                pass
        st.metric("Orçamento Total Planejado", f"R$ {total_budget:,.2f}")
    
    with col3:
        # Data do plano mais recente
        if not df_plans.empty:
            latest_plan_date = pd.to_datetime(df_plans['Data de Criação']).max()
            st.metric("Plano Mais Recente", latest_plan_date.strftime('%d/%m/%Y'))
    
    # Tabela de planos
    st.subheader("📝 Seus Planos de Campanha")
    
    if df_plans.empty:
        st.info("Nenhum plano encontrado com os critérios de busca.")
        return
    
    # Exibir tabela com paginação
    plans_per_page = 10
    page_number = st.number_input(
        "Página", 
        min_value=1, 
        max_value=max(1, (len(df_plans) - 1) // plans_per_page + 1), 
        value=1
    )
    
    start_idx = (page_number - 1) * plans_per_page
    end_idx = start_idx + plans_per_page
    df_page = df_plans.iloc[start_idx:end_idx]
    
    # Exibir tabela
    st.dataframe(
        df_page[['ID', 'Produto', 'Objetivo', 'Orçamento', 'Data de Criação']],
        use_container_width=True,
        hide_index=True
    )
    
    # Detalhes do plano selecionado
    st.subheader("📄 Detalhes do Plano")
    selected_plan_id = st.selectbox(
        "Selecione um plano para visualizar",
        df_plans['ID_Completo'].tolist(),
        format_func=lambda x: df_plans[df_plans['ID_Completo'] == x]['Produto'].iloc[0] + f" ({x[:8]})"
    )
    
    if selected_plan_id:
        # Buscar o plano completo do banco de dados
        full_plan = get_campaign_plan_by_id(components.get('db_manager'), selected_plan_id)
        
        if full_plan:
            plan_data = full_plan.get('plan_data', {})
            plan_details = plan_data.get('details', {})
            plan_content = plan_data.get('plan', '')
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.write(f"**ID do Plano:** {full_plan.get('plan_id', '')}")
                st.write(f"**Produto/Serviço:** {plan_details.get('product_name', 'Não especificado')}")
                st.write(f"**Objetivo:** {plan_details.get('campaign_objective', 'Não especificado')}")
                st.write(f"**Orçamento:** R$ {plan_details.get('budget', 'Não especificado')}")
                st.write(f"**Público-alvo:** {plan_details.get('target_audience', 'Não especificado')}")
                st.write(f"**Data de Criação:** {full_plan.get('created_at', 'N/A')}")
                st.write(f"**Última Atualização:** {full_plan.get('updated_at', 'N/A')}")
            
            with col2:
                if st.button("✅ Aprovar Plano", key=f"approve_{selected_plan_id}"):
                    # Adicionar comando de aprovação ao chat
                    if 'chat_history' not in st.session_state:
                        st.session_state.chat_history = []
                    
                    approval_command = f"aprovar plano {selected_plan_id}"
                    st.session_state.chat_history.append({
                        "role": "user", 
                        "content": approval_command
                    })
                    st.session_state.current_page = "chat_assistant"
                    st.success("Comando de aprovação adicionado ao chat!")
                    st.rerun()
                
                if st.button("🗑️ Excluir Plano", key=f"delete_{selected_plan_id}"):
                    st.warning("Funcionalidade de exclusão ainda não implementada.")
            
            # Exibir conteúdo completo do plano
            st.subheader("📋 Conteúdo do Plano")
            st.markdown(plan_content)
        else:
            st.error("Plano não encontrado.")