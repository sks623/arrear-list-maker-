# Deployment Guide

## GitHub Codespaces Deployment (Recommended)

### Step 1: Prepare Repository

```bash
# Initialize git repository (if not already)
git init

# Add all files
git add .

# Create initial commit
git commit -m "VNC-enabled web application for arrear list maker"

# Create GitHub repository and push
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

### Step 2: Create Codespace

1. Go to your GitHub repository
2. Click the green "Code" button
3. Select "Codespaces" tab
4. Click "Create codespace on main"

### Step 3: Wait for Build

The container will automatically:
1. Install system dependencies (Xvfb, x11vnc, Chromium)
2. Install Python packages
3. Set up noVNC
4. Create session directories
5. Start VNC services
6. Start Flask application

**First build takes ~5-10 minutes**

### Step 4: Access Application

Once build completes:
1. Look for "Ports" tab in Codespaces terminal
2. Port 5000 should show "Flask Application" - click to open
3. Port 6080 shows noVNC (embedded in app UI)

### Step 5: Verify Installation

Check that all services are running:

```bash
# Check VNC display
ps aux | grep Xvfb

# Check x11vnc server
ps aux | grep x11vnc

# Check Flask app
ps aux | grep python
```

## Local Development Setup

### Prerequisites

- Ubuntu 20.04+ or Debian-based Linux
- Python 3.11+
- Chrome/Chromium browser
- Git

### Installation Steps

```bash
# 1. Clone repository
git clone <repo-url>
cd arrear-list-maker

# 2. Run setup script
bash vnc/setup_vnc.sh

# 3. Install Python dependencies
pip3 install -r requirements.txt

# 4. Create sessions directory
mkdir -p sessions

# 5. Start services
bash vnc/start_services.sh
```

### Manual Service Start

If automatic startup fails:

```bash
# Terminal 1: Start VNC
export DISPLAY=:99
Xvfb :99 -screen 0 1920x1080x24 &
sleep 2
fluxbox &
sleep 2
x11vnc -display :99 -forever -nopw -quiet -rfbport 5900 &
sleep 2
cd /opt/noVNC && ./utils/novnc_proxy --vnc localhost:5900 --listen 6080 &

# Terminal 2: Start Flask
export DISPLAY=:99
python3 run.py
```

## Production Deployment

### Environment Variables

Set these in production:

```bash
export SECRET_KEY="your-secure-random-key"
export DISPLAY=:99
export SESSION_FOLDER="/var/www/sessions"
```

### Using Gunicorn

```bash
# Install gunicorn
pip install gunicorn eventlet

# Run with eventlet worker (required for WebSocket)
gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5000 run:app
```

### Using systemd

Create `/etc/systemd/system/arrear-web.service`:

```ini
[Unit]
Description=Arrear List Maker Web Application
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/arrear-web
Environment="DISPLAY=:99"
Environment="SECRET_KEY=your-secret-key"
ExecStartPre=/usr/local/bin/start-vnc.sh
ExecStart=/usr/bin/python3 run.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable arrear-web
sudo systemctl start arrear-web
```

### Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /socket.io {
        proxy_pass http://127.0.0.1:5000/socket.io;
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
    }

    location /vnc {
        proxy_pass http://127.0.0.1:6080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Testing

### Test Phase 1: Excel Formatting

```bash
# Run with test data
python3 -c "
from backend.scraper_backend import RevenueScraper
scraper = RevenueScraper()
# Test format_excel function
scraper.format_excel('test_output.xlsx', 'TEST_VILLAGE')
print('Excel formatting test complete')
"
```

### Test Phase 2: Flask Backend

```bash
# Start Flask in test mode
python3 run.py

# In another terminal, test API
curl http://localhost:5000/api/sessions -X POST -H "Content-Type: application/json"
```

### Test Phase 3: WebSocket

Open browser console and test:

```javascript
const socket = io();
socket.on('connect', () => console.log('Connected'));
socket.on('log_message', (data) => console.log('Log:', data));
```

### Test Phase 4: Full Workflow

1. Create session
2. Login to Revenue portal
3. Verify browser appears in VNC
4. Solve CAPTCHA
5. Verify villages load
6. Scrape sample village
7. Check output files
8. Generate report
9. Verify Excel format

## Troubleshooting

### Port Already in Use

```bash
# Kill processes on port 5000
sudo lsof -ti:5000 | xargs kill -9

# Kill processes on port 6080
sudo lsof -ti:6080 | xargs kill -9
```

### VNC Not Starting

```bash
# Check display
echo $DISPLAY  # Should be :99

# Restart VNC services
pkill -9 Xvfb x11vnc fluxbox websockify
/usr/local/bin/start-vnc.sh
```

### Browser Not Launching

```bash
# Check chromedriver
which chromedriver

# Test Selenium
python3 -c "
from selenium import webdriver
options = webdriver.ChromeOptions()
options.add_argument('--no-sandbox')
driver = webdriver.Chrome(options=options)
driver.get('https://google.com')
print('Browser test successful')
driver.quit()
"
```

### WebSocket Connection Failed

Check Flask-SocketIO version:

```bash
pip show Flask-SocketIO
# Should be 5.3.5 or compatible
```

Ensure eventlet is installed:

```bash
pip install eventlet
```

### Session Files Not Saving

Check permissions:

```bash
ls -la sessions/
# Should be writable by Flask user
chmod -R 755 sessions/
```

## Monitoring

### Check Logs

```bash
# Flask logs
tail -f /var/log/arrear-web/flask.log

# VNC logs
tail -f /var/log/arrear-web/vnc.log

# Session logs
tail -f sessions/<session-id>/logs.txt
```

### Health Checks

Create monitoring endpoint in `app/routes.py`:

```python
@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'vnc': os.system('pgrep x11vnc > /dev/null') == 0,
        'sessions': len(session_manager.sessions)
    })
```

## Backup & Maintenance

### Backup Session Data

```bash
# Backup all sessions
tar -czf sessions-backup-$(date +%Y%m%d).tar.gz sessions/
```

### Clean Old Sessions

```bash
# Remove sessions older than 7 days
find sessions/ -type d -mtime +7 -exec rm -rf {} \;
```

### Update Application

```bash
git pull origin main
pip install -r requirements.txt --upgrade
sudo systemctl restart arrear-web
```

## Security Considerations

1. **Change Secret Key**: Use strong random key in production
2. **HTTPS**: Always use HTTPS in production (Let's Encrypt)
3. **Firewall**: Restrict access to ports 5000, 5900, 6080
4. **User Authentication**: Add login system for web interface
5. **Session Cleanup**: Implement automatic session cleanup
6. **Rate Limiting**: Add rate limiting to API endpoints
7. **Input Validation**: Validate all user inputs
8. **CORS**: Configure CORS properly for production

## Performance Tuning

### Multiple Workers

For high traffic:

```bash
# Use multiple workers (eventlet)
gunicorn --worker-class eventlet -w 4 --bind 0.0.0.0:5000 run:app
```

### Redis Session Storage

For distributed deployment:

```python
# Install redis
pip install redis flask-session

# Configure in config.py
SESSION_TYPE = 'redis'
SESSION_REDIS = redis.from_url('redis://localhost:6379')
```

### Database for Sessions

For persistent storage:

```python
# Install SQLAlchemy
pip install flask-sqlalchemy

# Store session metadata in database
# Keep files on disk or object storage
```
