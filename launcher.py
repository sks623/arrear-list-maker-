"""
Arrear List Maker - Launcher
Checks Chrome installation, downloads ChromeDriver if needed, then launches the GUI.
"""
import os
import subprocess
import winreg

def get_chrome_path():
    """Find Chrome executable on Windows."""
    # Check common paths
    common_paths = [
        os.path.join(os.environ.get('PROGRAMFILES', ''), 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(os.environ.get('PROGRAMFILES(X86)', ''), 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Google', 'Chrome', 'Application', 'chrome.exe'),
    ]
    for p in common_paths:
        if p and os.path.exists(p):
            return p

    # Check registry
    reg_paths = [
        (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe'),
        (winreg.HKEY_CURRENT_USER, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe'),
    ]
    for hive, key_path in reg_paths:
        try:
            key = winreg.OpenKey(hive, key_path)
            val, _ = winreg.QueryValueEx(key, '')
            winreg.CloseKey(key)
            if os.path.exists(val):
                return val
        except (FileNotFoundError, OSError):
            continue

    return None


def get_chrome_version(chrome_path):
    """Get installed Chrome version."""
    try:
        result = subprocess.run(
            ['wmic', 'datafile', 'where', f'name="{chrome_path.replace(os.sep, os.sep + os.sep)}"', 'get', 'Version', '/value'],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stdout.strip().split('\n'):
            if line.startswith('Version='):
                return line.split('=')[1].strip()
    except Exception:
        pass

    # Fallback: read version from file version info
    try:
        dir_path = os.path.dirname(chrome_path)
        for item in os.listdir(dir_path):
            if item[0].isdigit() and os.path.isdir(os.path.join(dir_path, item)):
                return item
    except Exception:
        pass

    return "Unknown"


def check_and_setup_chromedriver():
    """Check ChromeDriver availability. webdriver-manager handles download automatically."""
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium.webdriver.chrome.service import Service

        print("  Checking ChromeDriver...")
        driver_path = ChromeDriverManager().install()
        print(f"  ChromeDriver ready: {driver_path}")
        return True
    except Exception as e:
        print(f"  ChromeDriver setup failed: {e}")
        return False


def show_splash():
    """Print startup banner."""
    print("=" * 55)
    print("       ARREAR LIST MAKER - Starting Up")
    print("=" * 55)
    print()


def main():
    show_splash()

    # Step 1: Check Chrome
    print("[1/2] Checking for Google Chrome...")
    chrome_path = get_chrome_path()

    if not chrome_path:
        print()
        print("  WARNING: Google Chrome is NOT installed!")
        print("  You can still use the app, but browser features")
        print("  (Login, Scraping) will not work until Chrome is installed.")
        print("  Download Chrome from: https://www.google.com/chrome/")
        print()
    else:
        version = get_chrome_version(chrome_path)
        print(f"  Chrome found: {chrome_path}")
        print(f"  Version: {version}")
        print()

        # Step 2: Check/Download ChromeDriver
        print("      Checking ChromeDriver (auto-download if needed)...")
        if not check_and_setup_chromedriver():
            print()
            print("  WARNING: Could not setup ChromeDriver!")
            print("  Browser features will attempt to download it when needed.")
            print("  Please check your internet connection if Login fails.")
            print()
        else:
            print()

    # Step 3: Launch GUI
    print("[2/2] Launching application...")
    print()
    print("=" * 55)
    print("  Application is starting. This window will stay open")
    print("  to show logs. Do NOT close this window.")
    print("=" * 55)
    print()

    # Import and run GUI
    from gui import App
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
