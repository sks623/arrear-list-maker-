# Windows Build Guide

## Build Goal

The Windows packaging target is a single-file PyInstaller executable that produces:

```text
single_exe\ArrearListMaker.exe
```

This package includes the Python runtime and application code. It does not bundle Google Chrome.

## Build Prerequisites

- Windows 10 or 11
- Python 3.11+
- `pip`
- Google Chrome installed for runtime testing

Install dependencies:

```powershell
pip install -r requirements-desktop.txt
```

## Build Commands

Preferred command:

```powershell
build.bat
```

Direct PyInstaller command:

```powershell
python -m PyInstaller --clean --noconfirm --onefile --console --name ArrearListMaker launcher.py
```

`build.bat` builds in the system temp folder first and then copies the finished EXE back into the repo. This avoids the Windows file-lock issue seen when PyInstaller writes the EXE directly inside the workspace.

## What The Build Uses

- Entry point: `launcher.py`
- Spec file: `ArrearListMaker.spec`
- Build helper: `build.bat`
- Dependency list: `requirements-desktop.txt`

Why `launcher.py` is packaged instead of `gui.py`:
- it checks Chrome installation,
- it verifies ChromeDriver readiness,
- it prints startup diagnostics before the GUI opens.

## Output Layout

After a successful build:

```text
single_exe/
`-- single_exe/ArrearListMaker.exe
```

Run the packaged app from:

```powershell
single_exe\ArrearListMaker.exe
```

## Smoke Test After Build

Use this checklist before distributing the package:

1. Launch `ArrearListMaker.exe`.
2. Confirm the console window prints Chrome detection status.
3. Confirm the GUI window opens.
4. Verify the top branding mark is visible.
5. Check that the `Reports` tab opens without errors.
6. If Chrome is installed, confirm the launcher reports its version.

## Distribution Notes

The generated `single_exe\ArrearListMaker.exe` file is the deliverable.

For sharing with another user:
1. Share `single_exe\ArrearListMaker.exe`.
2. Tell the user that Google Chrome must be installed on the target machine.
3. Tell the user that the first run may download ChromeDriver and therefore needs internet access.

## Common Build Problems

### PyInstaller not found

Install it with the desktop requirements:

```powershell
pip install -r requirements-desktop.txt
```

### App builds but exits immediately on another machine

Check:
- Chrome is installed.
- The machine allows ChromeDriver download on first run.
- The EXE was copied completely and is not being run from a blocked temporary path.

### Selenium or pandas modules missing in the packaged app

Rebuild with the spec file, not a custom ad-hoc command. The spec already includes the hidden imports and collected package data needed by the app.

### Antivirus quarantines the build output

This can happen with unsigned PyInstaller binaries. If distribution is internal-only, share the zipped folder and add local allow-list rules if required.

## Release Checklist

Before marking a build ready:
- `python launcher.py` runs in the source checkout.
- `build.bat` completes successfully.
- `single_exe\ArrearListMaker.exe` opens.
- README and `docs/` reflect the current desktop workflow.
- No local credentials remain in tracked files.
- `archive/`, `build/`, `dist/`, sample spreadsheets, and local config are excluded from the push.
