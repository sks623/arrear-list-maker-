#!/bin/bash
set -e

echo "Setting up development container..."

# Update package list
sudo apt-get update

# Install system dependencies
echo "Installing system dependencies..."
sudo apt-get install -y \
    xvfb \
    x11vnc \
    fluxbox \
    chromium-browser \
    chromium-chromedriver \
    git \
    python3-pip

# Install noVNC
echo "Installing noVNC..."
if [ ! -d "/opt/noVNC" ]; then
    cd /tmp
    git clone https://github.com/novnc/noVNC.git
    sudo mv noVNC /opt/noVNC
    sudo chmod -R 755 /opt/noVNC
fi

# Install websockify
sudo pip3 install websockify

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Create sessions directory
echo "Creating sessions directory..."
mkdir -p sessions

# Make VNC scripts executable
chmod +x vnc/*.sh

# Create VNC startup script
echo "Creating VNC startup script..."
sudo tee /usr/local/bin/start-vnc.sh > /dev/null <<'EOF'
#!/bin/bash

# Kill existing processes
pkill -9 Xvfb || true
pkill -9 x11vnc || true
pkill -9 fluxbox || true
pkill -9 websockify || true

# Start Xvfb
export DISPLAY=:99
Xvfb :99 -screen 0 1920x1080x24 &
sleep 2

# Start window manager
fluxbox &
sleep 2

# Start x11vnc
x11vnc -display :99 -forever -nopw -quiet -rfbport 5900 &
sleep 2

# Start noVNC
cd /opt/noVNC && ./utils/novnc_proxy --vnc localhost:5900 --listen 6080 &

echo "VNC services started successfully"
EOF

sudo chmod +x /usr/local/bin/start-vnc.sh

echo "Container setup complete!"
