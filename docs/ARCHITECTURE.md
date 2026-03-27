# Architecture Notes

## Overview

This codebase is intentionally small. The desktop app has three main runtime parts:
- `launcher.py`
- `gui.py`
- `scraper_backend.py`

## Module Responsibilities

### `launcher.py`

Responsibilities:
- detect Google Chrome,
- read Chrome version when possible,
- warm up ChromeDriver through `webdriver-manager`,
- start the GUI.

This file is also the packaged executable entrypoint.

### `gui.py`

Responsibilities:
- render the desktop interface with CustomTkinter,
- gather credentials, year, and output-folder settings,
- manage session paths,
- start scraping and report-generation tasks in worker threads,
- display live logs from the backend.

Key UI areas:
- top credentials and output-folder section,
- tabs for demand, khatiyan, tenant, and reports,
- right-side log panel,
- bottom stop button.

### `scraper_backend.py`

Responsibilities:
- open and control Chrome with Selenium,
- navigate Revenue and Bhulekh portals,
- scrape demand data,
- download unpaid khatiyan files,
- scrape tenant detail tables,
- merge all inputs into the final workbook.

## Data Flow

### Demand data
- source: Revenue portal
- format saved locally: CSV
- destination folder: session `demand/`

### Unpaid khatiyan data
- source: Revenue portal
- format saved locally: XLS
- destination folder: session `unpaid khatiyan/`

### Tenant data
- source: Bhulekh portal
- format saved locally: CSV
- destination folder: session `tenant details/`

### Final report
- source: merged output of all three datasets
- format saved locally: XLSX
- destination folder: session `Final Reports/`
- filename: `Final Reports.xlsx`

## Session Model

A session starts when the Revenue login succeeds or when Bhulekh login creates the folder structure for the current run.

The session folder contains:
- `demand/`
- `unpaid khatiyan/`
- `tenant details/`
- `Final Reports/`

The GUI keeps these paths in memory and reuses them across tabs.

## Report Generation Logic

The report pipeline does the following for each village:
1. Load khata numbers from the village `.xls` unpaid khatiyan file.
2. Build a tenant map from the village tenant CSV.
3. Load the demand CSV and aggregate by khata and revenue type.
4. Normalize khata values to improve matching across files.
5. Produce one row per khata.
6. Add a `TOTAL` row.
7. Write each village to its own worksheet.

Current revenue groups in the final workbook:
- `RENT`
- `FWR`
- `CBWR`
- `CESS`
- `N.CESS`

Each group has:
- `ARREAR`
- `CURRENT`
- `INTEREST`

## Important Behavior

### CAPTCHA handling

The app does not solve CAPTCHAs automatically. Users must complete them manually in the Chrome window.

### ChromeDriver handling

The app uses `webdriver-manager` and may download the correct driver during startup or the first browser launch.

### Sheet naming

Village names are sanitized for Excel sheet-name rules and length limits before worksheet creation.

## Packaging Decisions

The Windows package is built from `launcher.py` rather than `gui.py` so startup validation happens before the GUI opens. The PyInstaller spec keeps packaging reproducible and easier to maintain than a long inline build command.
