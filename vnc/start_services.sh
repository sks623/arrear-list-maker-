#!/bin/bash
set -e

echo "Starting VNC and Flask services..."

# Start VNC services
echo "Starting VNC..."
/usr/local/bin/start-vnc.sh

# Wait for VNC to be ready
sleep 5

# Start Flask application
echo "Starting Flask application..."
cd "$(dirname "$0")/.."
export DISPLAY=:99
python3 run.py
