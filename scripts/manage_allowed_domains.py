"""
Script para gerenciar domínios permitidos para registro de usuários
"""

import os
import sys
from pathlib import Path

# Adicionar o diretório raiz ao path para importar módulos da aplicação
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.auth.user_manager import UserManager

def show_allowed_domains():
    """Mostra os domínios atualmente permitidos"""
    user_manager = UserManager()
    domains = user_manager.get_allowed_domains()
    
    if domains:
        print("Domínios permitidos atualmente:")
        for domain in domains:
            print(f"  - {domain}")
    else:
        print("Nenhum domínio específico permitido (todos os domínios são aceitos)")

def add_domain(domain):
    """Adiciona um domínio à lista de domínios permitidos"""
    # Carregar domínios atuais do ambiente
    current_domains = os.getenv('ALLOWED_DOMAINS', '').split(',') if os.getenv('ALLOWED_DOMAINS') else []
    
    # Adicionar novo domínio se não existir
    if domain not in current_domains:
        current_domains.append(domain)
        # Atualizar variável de ambiente (apenas para esta sessão)
        os.environ['ALLOWED_DOMAINS'] = ','.join(current_domains)
        print(f"Domínio '{domain}' adicionado com sucesso!")
    else:
        print(f"Domínio '{domain}' já está na lista de domínios permitidos.")

def remove_domain(domain):
    """Remove um domínio da lista de domínios permitidos"""
    # Carregar domínios atuais do ambiente
    current_domains = os.getenv('ALLOWED_DOMAINS', '').split(',') if os.getenv('ALLOWED_DOMAINS') else []
    
    # Remover domínio se existir
    if domain in current_domains:
        current_domains.remove(domain)
        # Atualizar variável de ambiente (apenas para esta sessão)
        os.environ['ALLOWED_DOMAINS'] = ','.join(current_domains)
        print(f"Domínio '{domain}' removido com sucesso!")
    else:
        print(f"Domínio '{domain}' não está na lista de domínios permitidos.")

def main():
    """Função principal"""
    print("🔧 Gerenciador de Domínios Permitidos")
    print("=" * 40)
    
    if len(sys.argv) < 2:
        print("Uso:")
        print("  python manage_allowed_domains.py show")
        print("  python manage_allowed_domains.py add <domínio>")
        print("  python manage_allowed_domains.py remove <domínio>")
        return
    
    command = sys.argv[1]
    
    if command == "show":
        show_allowed_domains()
    elif command == "add" and len(sys.argv) == 3:
        add_domain(sys.argv[2])
    elif command == "remove" and len(sys.argv) == 3:
        remove_domain(sys.argv[2])
    else:
        print("Comando inválido. Use 'show', 'add' ou 'remove'.")

if __name__ == "__main__":
    main()