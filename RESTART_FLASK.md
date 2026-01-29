# How to Restart Flask

## The Fix

✅ Fixed `run.py` to properly locate templates and static files

The issue was that Flask couldn't find `app/templates/index.html`

## Restart Instructions

### Step 1: Stop Flask
In the terminal where Flask is running, press:
```
Ctrl + C
```

### Step 2: Start Flask Again
```bash
python run.py
```

### Step 3: Open Browser
```
http://localhost:5000
```

The web interface should now load correctly!

## What Was Fixed

**Before:**
```python
app = Flask(__name__)
```

**After:**
```python
app = Flask(__name__,
            template_folder='app/templates',
            static_folder='app/static')
```

This tells Flask exactly where to find the templates and static files.

## Expected Output

When Flask starts, you should see:
```
* Serving Flask app 'run'
* Running on http://0.0.0.0:5000
```

When you open http://localhost:5000, you should see:
- Three-column layout
- Header with "Arrear List Maker - Web Application"
- Controls panel on left
- VNC viewer panel in center (will be blank on Windows)
- Logs panel on right

## If Still Not Working

1. **Check file locations:**
   ```bash
   ls app/templates/index.html
   ls app/static/css/main.css
   ls app/static/js/main.js
   ```
   All should exist

2. **Check current directory:**
   ```bash
   pwd
   ```
   Should be: `D:\coding\arrear list maker`

3. **Try absolute paths:**
   If still issues, edit run.py to use absolute paths:
   ```python
   import os
   base_dir = os.path.dirname(os.path.abspath(__file__))
   app = Flask(__name__,
               template_folder=os.path.join(base_dir, 'app', 'templates'),
               static_folder=os.path.join(base_dir, 'app', 'static'))
   ```

## Ready!

After restart, the web interface should load successfully.
