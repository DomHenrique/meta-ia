"""
Script to set up the database and test connection
"""

import sys
import psycopg2
from pathlib import Path

# Add the root directory to the path
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.database.db_manager import DatabaseManager
from src.config.settings import Settings

def setup_database():
    """Set up the database and test connection"""
    print("Setting up database...")
    
    # Load settings
    settings = Settings()
    
    # Try to connect to PostgreSQL server
    try:
        # Parse the database URL to get connection details
        # Format: postgresql://user:password@host:port/database
        db_url = settings.DATABASE_URL
        if db_url.startswith("postgresql://"):
            db_url = db_url[len("postgresql://"):]
            
        user_pass, host_port_db = db_url.split("@", 1)
        user, password = user_pass.split(":", 1)
        host_port, database = host_port_db.split("/", 1)
        
        if ":" in host_port:
            host, port = host_port.split(":")
        else:
            host = host_port
            port = "5432"
            
        print(f"Attempting to connect to PostgreSQL server at {host}:{port}...")
        
        # Connect to PostgreSQL server (without specifying database)
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database="postgres"  # Connect to default database first
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (database,))
        exists = cursor.fetchone()
        
        if not exists:
            print(f"Database '{database}' does not exist. Creating it...")
            cursor.execute(f'CREATE DATABASE "{database}"')
            print(f"✅ Database '{database}' created successfully")
        else:
            print(f"✅ Database '{database}' already exists")
            
        # Close connection
        cursor.close()
        conn.close()
        
        # Now test connection to the specific database
        print(f"\nTesting connection to database '{database}'...")
        db_manager = DatabaseManager(settings.DATABASE_URL)
        connection_result = db_manager.test_connection()
        print(f"Database connection result: {connection_result}")
        
        if connection_result:
            print("✅ Successfully connected to database")
            
            # Create tables
            print("\nCreating tables...")
            create_result = db_manager.create_tables()
            print(f"Table creation result: {create_result}")
            
            if create_result:
                print("✅ Tables created successfully")
                return True
            else:
                print("❌ Failed to create tables")
                return False
        else:
            print("❌ Failed to connect to database")
            return False
            
    except psycopg2.OperationalError as e:
        print(f"❌ Failed to connect to PostgreSQL server: {e}")
        print("\nPlease check:")
        print("1. PostgreSQL server is running")
        print("2. Database credentials are correct")
        print("3. Network connectivity to database server")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    setup_database()