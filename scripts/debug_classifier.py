#!/usr/bin/env python3
"""
Debug script for the message classifier agent
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

def debug_classification():
    """Debug the message classification"""
    message = "Preciso desenvolver um novo anúncio"
    message_lower = message.lower().strip()
    
    print(f"Message: {message}")
    print(f"Lowercase: {message_lower}")
    
    # Check which keywords match
    execution_keywords = [
        "executar", "rodar", "ativar", "pausar", "parar", "alterar", "mudar",
        "modificar", "atualizar", "editar", "duplicar", "copiar", "clonar",
        "excluir", "deletar", "remover", "apagar", "corrigir", "ajustar",
        "aprovar", "confirmar", "validar", "orçamento", "orcamento", "budget"
    ]
    
    insights_keywords = [
        "analisar", "relatório", "relatorio", "dados", "métricas", "metricas",
        "performance", "desempenho", "resultado", "resultados", "ver", "consultar",
        "status", "situação", "situacao", "relatar", "mostrar", "análise", "analise"
    ]
    
    planning_keywords = [
        "criar", "planejar", "nova", "novo", "criação", "planejamento",
        "desenvolver", "elaborar", "montar", "estratégia", "campanha",
        "anúncio", "anuncio", "publicidade", "ads", "ad", "promoção", "promocao", "vamos",
        "investimento", "investir"
    ]
    
    print("\nChecking keyword matches:")
    print("Execution keywords found:", [kw for kw in execution_keywords if kw in message_lower])
    print("Insights keywords found:", [kw for kw in insights_keywords if kw in message_lower])
    print("Planning keywords found:", [kw for kw in planning_keywords if kw in message_lower])

if __name__ == "__main__":
    debug_classification()