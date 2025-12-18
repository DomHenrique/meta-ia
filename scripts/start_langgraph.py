#!/usr/bin/env python3
"""
Script to start LangGraph Studio with environment variables properly loaded
"""

import os
import subprocess
import sys
from dotenv import load_dotenv

def start_langgraph_studio():
    """Start LangGraph Studio with environment variables"""
    # Load environment variables from .env file
    load_dotenv()
    
    # Also load from .env.local if it exists
    if os.path.exists(".env.local"):
        from dotenv import dotenv_values
        local_env = dotenv_values(".env.local")
        for key, value in local_env.items():
            os.environ[key] = value
    
    # Verify LangSmith variables are loaded
    langsmith_key = os.environ.get("LANGSMITH_API_KEY")
    langsmith_project = os.environ.get("LANGSMITH_PROJECT")
    
    if not langsmith_key:
        print("ERROR: LANGSMITH_API_KEY not found in environment")
        print("Please ensure your .env file contains LANGSMITH_API_KEY")
        return False
    
    if not langsmith_project:
        print("ERROR: LANGSMITH_PROJECT not found in environment")
        print("Please ensure your .env file contains LANGSMITH_PROJECT")
        return False
    
    print("Environment variables loaded successfully:")
    print(f"LANGSMITH_API_KEY: {langsmith_key[:10]}...")
    print(f"LANGSMITH_PROJECT: {langsmith_project}")
    print("\nStarting LangGraph Studio...")
    
    # Start LangGraph Studio
    try:
        # Set the environment for the subprocess
        env = os.environ.copy()
        
        # Start LangGraph Studio
        process = subprocess.Popen(["langgraph", "studio"], env=env)
        process.wait()
        return True
    except FileNotFoundError:
        print("ERROR: LangGraph Studio not found")
        print("Please install it with: pip install langgraph-studio")
        return False
    except Exception as e:
        print(f"ERROR starting LangGraph Studio: {e}")
        return False

if __name__ == "__main__":
    start_langgraph_studio()