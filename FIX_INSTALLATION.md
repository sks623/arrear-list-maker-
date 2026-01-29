# Fix Installation Issues on Windows

## Problem: numpy/pandas Build Error

You're seeing this error because pip is trying to **compile** numpy/pandas from source, but you don't have Visual C++ build tools installed.

---

## Solution 1: Use Pre-built Wheels (FASTEST) ⚡

### Step 1: Upgrade pip
```bash
python -m pip install --upgrade pip
```

### Step 2: Install with Windows-compatible requirements
```bash
pip install -r requirements-windows.txt
```

This uses pre-built wheels that don't need compilation!

---

## Solution 2: Install Packages Individually

If Solution 1 doesn't work, install packages one by one:

```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install numpy and pandas with pre-built wheels
pip install numpy==1.26.2
pip install pandas==2.1.4

# Install other packages
pip install openpyxl==3.1.2
pip install xlrd==2.0.1
pip install selenium==4.16.0
pip install webdriver-manager==4.0.1
pip install Flask==3.0.0
pip install Flask-SocketIO==5.3.5
pip install python-socketio==5.10.0
pip install python-engineio==4.8.0
pip install eventlet==0.33.3
```

---

## Solution 3: Use Anaconda/Miniconda (RECOMMENDED for Windows)

Anaconda has pre-compiled packages for Windows:

### Step 1: Install Miniconda
Download from: https://docs.conda.io/en/latest/miniconda.html

### Step 2: Create environment
```bash
conda create -n arrear python=3.11
conda activate arrear
```

### Step 3: Install packages
```bash
# Install scientific packages via conda
conda install pandas numpy openpyxl xlrd

# Install web packages via pip
pip install Flask==3.0.0
pip install Flask-SocketIO==5.3.5
pip install selenium==4.16.0
pip install webdriver-manager==4.0.1
pip install python-socketio==5.10.0
pip install eventlet==0.33.3
```

---

## Solution 4: Install Visual Studio Build Tools (If you need to compile)

Only if you need to compile packages yourself:

### Step 1: Download Build Tools
https://visualstudio.microsoft.com/visual-cpp-build-tools/

### Step 2: Install with C++ components
- Check "Desktop development with C++"
- Install

### Step 3: Install requirements normally
```bash
pip install -r requirements.txt
```

---

## Test Installation

After installing, test if it worked:

```bash
# Test imports
python -c "import pandas; print('pandas:', pandas.__version__)"
python -c "import numpy; print('numpy:', numpy.__version__)"
python -c "import flask; print('flask:', flask.__version__)"
python -c "import selenium; print('selenium:', selenium.__version__)"
python -c "import openpyxl; print('openpyxl:', openpyxl.__version__)"
```

All should print version numbers without errors!

---

## Quick Test After Installation

```bash
# Test Excel formatting (most important!)
python test_excel_format.py
```

If this works, you're ready to continue!

---

## Troubleshooting

### Error: "No module named 'numpy'"
```bash
pip install numpy==1.26.2 --force-reinstall
```

### Error: "No module named 'pandas'"
```bash
pip install pandas==2.1.4 --force-reinstall
```

### Error: Still compilation issues
Use Solution 3 (Anaconda) - it's the most reliable for Windows

### Check Python version
```bash
python --version
```
Should be Python 3.8 or higher. If it's 3.12+, some packages might not have wheels yet. Use Python 3.11 instead.

---

## Recommended Approach for Your System

Based on your error, here's what I recommend:

### Option A: Quick Fix (Try this first!)
```bash
python -m pip install --upgrade pip
pip install -r requirements-windows.txt
python test_excel_format.py
```

### Option B: If Option A fails
Use Anaconda (Solution 3) - most reliable for Windows with scientific packages

---

## After Successful Installation

Once packages are installed:

```bash
# Test Excel formatting
python test_excel_format.py

# Start Flask
python run.py

# In new terminal, test API
python test_flask_api.py

# Open browser
# http://localhost:5000
```

Follow the workflow in `WORKFLOW_GUIDE.md`!
