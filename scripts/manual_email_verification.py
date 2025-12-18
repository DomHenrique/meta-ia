"""
Script to manually verify email using token
"""

import sys
from pathlib import Path

# Add the root directory to the path
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.database.db_manager import DatabaseManager
from src.config.settings import Settings
from src.auth.user_manager import UserManager
from src.utils.email_manager import EmailManager

def manual_email_verification(token):
    """Manually verify email using token"""
    print(f"Manually verifying email with token: {token}")
    
    # Load settings
    settings = Settings()
    
    # Create components
    db_manager = DatabaseManager(settings.DATABASE_URL)
    email_manager = EmailManager(settings)
    user_manager = UserManager(db_manager=db_manager, email_manager=email_manager)
    
    # Validate token
    print("\n1. Validating verification token...")
    token_data = user_manager.validate_verification_token(token)
    print(f"   Token validation result: {token_data is not None}")
    
    if not token_data:
        print("   ❌ Invalid or expired token")
        return False
    
    # Verify email
    print("\n2. Verifying email...")
    verify_result = user_manager.verify_email(token)
    print(f"   Email verification result: {verify_result}")
    
    if verify_result:
        print("   ✅ Email verified successfully")
        
        # Check that user is now verified
        print("\n3. Checking updated user status...")
        user = user_manager.get_user_by_username(token_data['username'])
        if user:
            print(f"   Email verified: {user.get('email_verified', False)}")
            print(f"   Account active: {user.get('is_active', False)}")
        
        # Test authentication (should now succeed)
        print("\n4. Testing authentication (should succeed)...")
        auth_result = user_manager.authenticate_user(token_data['username'], "password123")
        print(f"   Authentication result: {auth_result}")
        
        return True
    else:
        print("   ❌ Failed to verify email")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python manual_email_verification.py <verification_token>")
        sys.exit(1)
    
    token = sys.argv[1]
    manual_email_verification(token)