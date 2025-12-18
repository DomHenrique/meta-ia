"""
Script to update database schema with new role column
"""

import sys
import psycopg2
from pathlib import Path

# Add the root directory to the path
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.database.db_manager import DatabaseManager
from src.config.settings import Settings

def update_database_schema():
    """Update database schema with new role column"""
    print("Updating database schema with new role column...")
    
    # Load settings
    settings = Settings()
    
    # Create database manager
    db_manager = DatabaseManager(settings.DATABASE_URL)
    
    # Test database connection
    print("\n1. Testing database connection...")
    connection_result = db_manager.test_connection()
    print(f"   Database connection result: {connection_result}")
    
    if not connection_result:
        print("   ❌ Failed to connect to database")
        return False
    
    # Check if role column exists
    print("\n2. Checking if role column exists...")
    try:
        with db_manager.connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'users' AND column_name = 'role'
            """)
            role_column = cursor.fetchone()
            
            if role_column:
                print("   ✅ Role column already exists")
                return True
            else:
                print("   ❌ Role column does not exist, creating it...")
    except Exception as e:
        print(f"   ❌ Error checking for role column: {e}")
        return False
    
    # Add role column to users table
    print("\n3. Adding role column to users table...")
    try:
        with db_manager.connection.cursor() as cursor:
            cursor.execute("""
                ALTER TABLE users 
                ADD COLUMN role VARCHAR(20) DEFAULT 'user'
            """)
        print("   ✅ Role column added successfully")
        
        # Create indexes for better performance
        print("\n4. Creating indexes...")
        with db_manager.connection.cursor() as cursor:
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
        print("   ✅ Indexes created successfully")
        
        return True
    except Exception as e:
        print(f"   ❌ Error adding role column: {e}")
        return False

if __name__ == "__main__":
    update_database_schema()