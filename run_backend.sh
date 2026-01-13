#!/bin/bash

# Script to run the backend API server

echo "Starting backend API server..."
echo "Make sure Ollama is running on http://localhost:11434"
echo "API will be available at: http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo ""

cd "$(dirname "$0")"

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install requirements if needed
if [ ! -f "venv/.requirements_installed" ]; then
    echo "Installing requirements..."
    pip install -r requirements.txt
    touch venv/.requirements_installed
fi

# Run the API server with uvicorn
uvicorn api:app --host 0.0.0.0 --port 5000 --reload

