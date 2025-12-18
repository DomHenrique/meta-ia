#!/usr/bin/env python3
"""
Script to manage LangGraph Studio environment and fix permission issues
"""

import os
import shutil
import sys

def fix_permissions():
    """Fix permissions for LangGraph Studio files"""
    # Get the project directory (parent of scripts directory)
    project_dir = os.path.join(os.path.dirname(__file__), "..")
    project_dir = os.path.abspath(project_dir)
    langgraph_dir = os.path.join(project_dir, ".langgraph_api")
    
    try:
        # Create the directory if it doesn't exist
        if not os.path.exists(langgraph_dir):
            os.makedirs(langgraph_dir)
            print(f"Created directory: {langgraph_dir}")
        
        # Fix ownership (if running as root, change to current user)
        if os.getuid() == 0:  # Running as root
            import pwd
            # Get the original user (assuming it's passed as an environment variable)
            sudo_user = os.environ.get("SUDO_USER")
            if sudo_user:
                user_info = pwd.getpwnam(sudo_user)
                uid, gid = user_info.pw_uid, user_info.pw_gid
                os.chown(langgraph_dir, uid, gid)
                # Change ownership of all files in the directory
                for root, dirs, files in os.walk(langgraph_dir):
                    for d in dirs:
                        os.chown(os.path.join(root, d), uid, gid)
                    for f in files:
                        os.chown(os.path.join(root, f), uid, gid)
                print(f"Changed ownership of {langgraph_dir} to {sudo_user}")
        
        # Fix permissions
        os.chmod(langgraph_dir, 0o755)
        for root, dirs, files in os.walk(langgraph_dir):
            for d in dirs:
                os.chmod(os.path.join(root, d), 0o755)
            for f in files:
                os.chmod(os.path.join(root, f), 0o644)
        
        print("Permissions fixed successfully!")
        return True
        
    except Exception as e:
        print(f"Error fixing permissions: {e}")
        return False

def clean_temp_files():
    """Clean temporary files that might cause issues"""
    # Get the project directory (parent of scripts directory)
    project_dir = os.path.join(os.path.dirname(__file__), "..")
    project_dir = os.path.abspath(project_dir)
    langgraph_dir = os.path.join(project_dir, ".langgraph_api")
    
    if not os.path.exists(langgraph_dir):
        print("LangGraph directory doesn't exist, nothing to clean")
        return True
    
    try:
        # Remove temporary files
        temp_patterns = [".tmp", ".temp", ".backup"]
        for root, dirs, files in os.walk(langgraph_dir):
            for f in files:
                if any(pattern in f for pattern in temp_patterns) or f.endswith(".tmp"):
                    file_path = os.path.join(root, f)
                    os.remove(file_path)
                    print(f"Removed temporary file: {file_path}")
        
        print("Temporary files cleaned successfully!")
        return True
        
    except Exception as e:
        print(f"Error cleaning temporary files: {e}")
        return False

def reset_langgraph_state():
    """Reset LangGraph state by removing all checkpoint files"""
    # Get the project directory (parent of scripts directory)
    project_dir = os.path.join(os.path.dirname(__file__), "..")
    project_dir = os.path.abspath(project_dir)
    langgraph_dir = os.path.join(project_dir, ".langgraph_api")
    
    if not os.path.exists(langgraph_dir):
        print("LangGraph directory doesn't exist, nothing to reset")
        return True
    
    try:
        # Remove checkpoint files
        checkpoint_patterns = [".langgraph_checkpoint", ".langgraph_ops", ".langgraph_retry_counter", "store."]
        for root, dirs, files in os.walk(langgraph_dir):
            for f in files:
                if any(pattern in f for pattern in checkpoint_patterns):
                    file_path = os.path.join(root, f)
                    os.remove(file_path)
                    print(f"Removed checkpoint file: {file_path}")
        
        print("LangGraph state reset successfully!")
        return True
        
    except Exception as e:
        print(f"Error resetting LangGraph state: {e}")
        return False

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python manage_langgraph.py [fix-permissions|clean-temp|reset-state|all]")
        return
    
    command = sys.argv[1]
    
    if command == "fix-permissions":
        fix_permissions()
    elif command == "clean-temp":
        clean_temp_files()
    elif command == "reset-state":
        reset_langgraph_state()
    elif command == "all":
        fix_permissions()
        clean_temp_files()
        reset_langgraph_state()
    else:
        print("Unknown command. Use: fix-permissions, clean-temp, reset-state, or all")

if __name__ == "__main__":
    main()