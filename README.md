# Arrear List Maker

Desktop Windows application for collecting Odisha land revenue data and generating final arrear workbooks.

This repository contains only the desktop implementation:
- `launcher.py` starts the app and checks Chrome and ChromeDriver readiness.
- `gui.py` provides the CustomTkinter desktop interface.
- `scraper_backend.py` handles Selenium scraping, session folders, and final Excel generation.

## What The App Does

The workflow is:
1. Login to the Odisha Land Revenue portal.
2. Fetch villages for the selected financial year.
3. Scrape demand check-list data as CSV.
4. Download unpaid khatiyan files as XLS.
5. Login to Bhulekh and scrape tenant details as CSV.
6. Generate one final Excel workbook with:
   - one sheet per village,
   - `INTEREST` columns for each revenue head,
   - a final `Total` column including arrear, current, and interest values.

## Requirements

- Windows 10 or 11
- Python 3.11+
- Google Chrome installed
- Internet access for first-time ChromeDriver download
- Excel is optional for opening the final workbook, but not required for generation

## Local Run

Install dependencies:

```powershell
pip install -r requirements-desktop.txt
```

Start the app:

```powershell
python launcher.py
```

You can also run the GUI directly:

```powershell
python gui.py
```

`launcher.py` is the recommended entrypoint because it checks Chrome and ChromeDriver before opening the UI.

## Windows Package Build

Build the single-file executable:

```powershell
build.bat
```

Equivalent direct command:

```powershell
python -m PyInstaller --clean --noconfirm ArrearListMaker.spec
```

Build output:
- `single_exe\ArrearListMaker.exe`

## Runtime Notes

- Revenue and Bhulekh logins still require manual CAPTCHA completion in the opened Chrome window.
- The app creates one session folder per run under the selected output folder.
- Saved credentials are written only to `config.local.json`, which is ignored by git.
- The generated final workbook is saved in the session's `Final Reports` folder as `Final Reports.xlsx`.

## Repository Layout

```text
.
|-- launcher.py
|-- gui.py
|-- scraper_backend.py
|-- requirements-desktop.txt
|-- ArrearListMaker.spec
|-- build.bat
|-- config.example.json
|-- README.md
|-- docs/
|-- archive/                 # old material kept out of the minimal repo push
```

## Documentation

- [User Guide](/D:/ARREAR%20LIST%20WITH%20INTREST/docs/USER_GUIDE.md)
- [Windows Build Guide](/D:/ARREAR%20LIST%20WITH%20INTREST/docs/WINDOWS_BUILD.md)
- [Architecture Notes](/D:/ARREAR%20LIST%20WITH%20INTREST/docs/ARCHITECTURE.md)
- [Minimal GitHub Push Guide](/D:/ARREAR%20LIST%20WITH%20INTREST/docs/REPOSITORY_MINIMAL.md)

## GitHub

Target repository:

```text
https://github.com/sks623/arrear-list-maker-.git
```

The intended push is source-only:
- application code,
- packaging files,
- README,
- new `docs/`,
- no archive material,
- no build output,
- no sample spreadsheets,
- no local credential file.
