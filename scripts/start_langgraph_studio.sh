#!/usr/bin/env bash
# Script to start LangGraph Studio with proper environment

# Load environment variables
set -a
[ -f .env ] && . .env
[ -f .env.local ] && . .env.local
set +a

# Start LangGraph Studio
echo "Starting LangGraph Studio with environment variables..."
echo "LANGSMITH_API_KEY: ${LANGSMITH_API_KEY:0:10}..."
echo "LANGSMITH_PROJECT: $LANGSMITH_PROJECT"

langgraph studio