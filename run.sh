#!/bin/bash

# Simple script to run the frontend
# This will start a local web server on port 7000

echo "Starting frontend server..."
echo "Open your browser and go to: http://localhost:7000/html/login.html"
echo "Press Ctrl+C to stop the server"
echo ""

cd "$(dirname "$0")"
python3 -m http.server 7000

