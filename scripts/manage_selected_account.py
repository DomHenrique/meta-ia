"""
Script to manage the selected Meta Ads account
"""

import sys
from pathlib import Path

# Add the root directory to the path
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.config.settings import Settings
from src.api.meta_ads_api import MetaAdsAPI
import os

def show_current_account():
    \"\"\"Show the currently selected account\"\"\"
    settings = Settings()
    if settings.META_SELECTED_ACCOUNT_ID:
        print(f\"Currently selected account ID: {settings.META_SELECTED_ACCOUNT_ID}\")
    else:
        print(\"No account currently selected. All accounts will be used.\")

def list_available_accounts():
    \"\"\"List all available ad accounts\"\"\"
    settings = Settings()
    meta_api = MetaAdsAPI(settings.META_ACCESS_TOKEN)
    
    print(\"Fetching available ad accounts...\")
    accounts = meta_api.get_ad_accounts()
    
    if accounts:
        print(\"\\nAvailable ad accounts:\")
        for account in accounts:
            print(f\"  - {account.get('name', 'N/A')} ({account.get('id', 'N/A')})\")
            print(f\"    Status: {account.get('account_status', 'N/A')}\")
            print(f\"    Currency: {account.get('currency', 'N/A')}\")
            print(f\"    Timezone: {account.get('timezone_name', 'N/A')}\")
            print()
    else:
        print(\"No ad accounts found.\")

def set_selected_account(account_id):
    \"\"\"Set the selected account ID in the .env file\"\"\"
    # Read the current .env file
    env_path = Path(root_dir) / \".env\"
    
    if not env_path.exists():
        print(\"Error: .env file not found\")
        return False
    
    with open(env_path, \"r\") as f:
        lines = f.readlines()
    
    # Update or add the META_SELECTED_ACCOUNT_ID line
    updated = False
    for i, line in enumerate(lines):
        if line.startswith(\"META_SELECTED_ACCOUNT_ID=\"):
            lines[i] = f\"META_SELECTED_ACCOUNT_ID={account_id}\\n\"
            updated = True
            break
    
    if not updated:
        # Add the line if it doesn't exist
        lines.append(f\"\\n# ID da conta de anúncios selecionada (será definido pelo administrador)\\nMETA_SELECTED_ACCOUNT_ID={account_id}\\n\")
    
    # Write back to the file
    with open(env_path, \"w\") as f:
        f.writelines(lines)
    
    print(f\"Selected account ID set to: {account_id}\")
    print(\"Please restart the application for changes to take effect.\")
    return True

def clear_selected_account():
    \"\"\"Clear the selected account ID\"\"\"
    return set_selected_account(\"\\")

def main():
    \"\"\"Main function\"\"\"
    if len(sys.argv) < 2:
        print(\"Usage:\")
        print(\"  python scripts/manage_selected_account.py show-current\")
        print(\"  python scripts/manage_selected_account.py list-accounts\")
        print(\"  python scripts/manage_selected_account.py set-account <account_id>\")
        print(\"  python scripts/manage_selected_account.py clear-account\")
        return
    
    command = sys.argv[1]
    
    if command == \"show-current\":
        show_current_account()
    elif command == \"list-accounts\":
        list_available_accounts()
    elif command == \"set-account\":
        if len(sys.argv) < 3:
            print(\"Please provide an account ID\")
            return
        account_id = sys.argv[2]
        set_selected_account(account_id)
    elif command == \"clear-account\":
        clear_selected_account()
    else:
        print(f\"Unknown command: {command}\")
        print(\"Available commands: show-current, list-accounts, set-account, clear-account\")

if __name__ == \"__main__\":
    main()
