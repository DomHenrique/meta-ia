"""
Script to create a user for Henrique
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

def create_henrique_user():
    """Create a user for Henrique"""
    print("Creating user for Henrique...")
    
    # Load settings
    settings = Settings()
    
    # Create components
    db_manager = DatabaseManager(settings.DATABASE_URL)
    email_manager = EmailManager(settings)
    user_manager = UserManager(db_manager=db_manager, email_manager=email_manager)
    
    # Test database connection
    print("\n1. Testing database connection...")
    connection_result = db_manager.test_connection()
    print(f"   Database connection result: {connection_result}")
    
    if not connection_result:
        print("   ❌ Failed to connect to database")
        return False
    
    # Create tables to ensure they exist
    print("\n2. Creating tables...")
    create_result = db_manager.create_tables()
    print(f"   Table creation result: {create_result}")
    
    # Clean up any existing user with the same username or email
    print("\n3. Cleaning up existing user...")
    try:
        with db_manager.connection.cursor() as cursor:
            # Delete verification tokens first (due to foreign key constraint)
            cursor.execute("DELETE FROM email_verification_tokens WHERE user_id IN (SELECT id FROM users WHERE username = 'henrique' OR email = 'henrique.ferreiracarvalho@gmail.com')")
            # Delete password reset tokens (due to foreign key constraint)
            cursor.execute("DELETE FROM password_reset_tokens WHERE user_id IN (SELECT id FROM users WHERE username = 'henrique' OR email = 'henrique.ferreiracarvalho@gmail.com')")
            # Delete the user
            cursor.execute("DELETE FROM users WHERE username = 'henrique' OR email = 'henrique.ferreiracarvalho@gmail.com'")
        print("   ✅ Existing user cleaned up")
    except Exception as e:
        print(f"   ⚠️  Warning during cleanup: {e}")
    
    # Create user with admin role
    print("\n4. Creating user...")
    create_result = user_manager.create_user("henrique", "henrique.ferreiracarvalho@gmail.com", "senhadeteste123", "admin")
    print(f"   User creation result: {create_result}")
    
    if create_result:
        print("\n✅ User created successfully!")
        print("   Username: henrique")
        print("   Email: henrique.ferreiracarvalho@gmail.com")
        print("   Password: senhadeteste123")
        print("   Role: admin")
        print("\n⚠️  Note: The user will need to verify their email before logging in.")
        print("   Check your email for a verification link.")
        
        # Since this is for testing, let's also manually verify the email
        print("\n5. Manually verifying email for testing purposes...")
        user = user_manager.get_user_by_username("henrique")
        if user:
            user_id = user.get('id')
            # Update user to verified status
            try:
                with db_manager.connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE users SET email_verified = TRUE, is_active = TRUE WHERE id = %s",
                        (user_id,)
                    )
                print("   ✅ User email verified successfully!")
                print("   You can now log in to the application.")
            except Exception as e:
                print(f"   ❌ Error verifying user email: {e}")
        else:
            print("   ❌ Could not find user to verify")
    else:
        print("\n❌ Failed to create user")
        return False
    
    return True

if __name__ == "__main__":
    create_henrique_user()
