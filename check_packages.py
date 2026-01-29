"""
Check which packages are installed
"""
print("=" * 60)
print("Checking Required Packages")
print("=" * 60)

packages_to_check = [
    ('pandas', 'Data processing'),
    ('numpy', 'Numerical operations'),
    ('openpyxl', 'Excel file handling'),
    ('xlrd', 'Excel file reading'),
    ('selenium', 'Browser automation'),
    ('flask', 'Web framework'),
    ('flask_socketio', 'WebSocket support'),
    ('eventlet', 'Async support'),
]

installed = []
missing = []

for pkg, description in packages_to_check:
    try:
        mod = __import__(pkg)
        try:
            version = mod.__version__
        except:
            try:
                import importlib.metadata
                version = importlib.metadata.version(pkg.replace('_', '-'))
            except:
                version = 'installed (version unknown)'

        print(f"[OK] {pkg:20} - {description:30} ({version})")
        installed.append(pkg)
    except ImportError:
        print(f"[MISSING] {pkg:20} - {description}")
        missing.append(pkg)

print("\n" + "=" * 60)
print(f"Installed: {len(installed)}/{len(packages_to_check)}")
print("=" * 60)

if missing:
    print("\nMissing packages:")
    for pkg in missing:
        print(f"  - {pkg}")
    print("\nInstall with:")
    print(f"  pip install {' '.join(missing)}")
else:
    print("\n[SUCCESS] All required packages are installed!")
    print("\nYou can now:")
    print("  1. Test Excel formatting: python test_excel_format.py")
    print("  2. Start Flask: python run.py")
    print("  3. Test API: python test_flask_api.py")

print("=" * 60)
