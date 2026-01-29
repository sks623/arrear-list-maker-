#!/bin/bash
set -e

echo "Installing VNC components..."

# Update package list
sudo apt-get update

# Install Xvfb (virtual display)
sudo apt-get install -y xvfb

# Install x11vnc (VNC server)
sudo apt-get install -y x11vnc

# Install window manager
sudo apt-get install -y fluxbox

# Install Chromium browser
sudo apt-get install -y chromium-browser chromium-chromedriver

# Install noVNC
echo "Installing noVNC..."
cd /tmp
git clone https://github.com/novnc/noVNC.git
sudo mv noVNC /opt/noVNC
sudo chmod -R 755 /opt/noVNC

# Install websockify (required by noVNC)
sudo apt-get install -y python3-pip
sudo pip3 install websockify

# Create startup script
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

echo "VNC setup complete!"
