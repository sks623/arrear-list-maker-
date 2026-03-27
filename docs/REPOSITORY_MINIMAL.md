# Minimal GitHub Push Guide

## Goal

Push only the source files required to:
- understand the project,
- run it locally,
- build the Windows package,
- maintain it later.

The target remote is:

```text
https://github.com/sks623/arrear-list-maker-.git
```

## What Should Be In The Repo

Keep these files and folders in the push:
- `launcher.py`
- `gui.py`
- `scraper_backend.py`
- `requirements-desktop.txt`
- `ArrearListMaker.spec`
- `build.bat`
- `.gitignore`
- `README.md`
- `docs/`
- `config.example.json`

## What Should Not Be Pushed

Do not push:
- `archive/`
- `build/`
- `dist/`
- `windows_dist/`
- `single_exe/`
- `__pycache__/`
- `tmp_report_check/`
- `config.local.json`
- any real credential file
- generated CSV, XLS, or XLSX output
- sample spreadsheets created during testing
- local IDE folders such as `.vscode/` and `.idea/`

## Current Ignore Strategy

The root `.gitignore` now excludes:
- build output,
- archive material,
- local config,
- session data and spreadsheet exports,
- temp validation folders,
- editor metadata.

That means `git add .` is much less risky than before, but you should still review the staged set before pushing.

## Recommended Push Flow

### 1. Review working tree

```powershell
git status --short
```

### 2. Stage the desktop-only repo state

First stage tracked deletions from the old web-version files:

```powershell
git add -u
```

Then stage the minimum desktop files:

```powershell
git add .gitignore README.md docs launcher.py gui.py scraper_backend.py requirements-desktop.txt ArrearListMaker.spec build.bat config.example.json
```

### 3. Verify the staged diff

```powershell
git diff --cached --stat
git diff --cached
```

### 4. Commit

```powershell
git commit -m "Prepare desktop build and documentation"
```

### 5. Set remote if needed

```powershell
git remote add origin https://github.com/sks623/arrear-list-maker-.git
```

### 6. Push

```powershell
git branch -M main
git push -u origin main
```

## Pre-Push Checklist

Before you push, confirm:
- `README.md` describes the desktop app, not the old web app.
- `docs/` is present and current.
- `config.local.json` is not staged.
- no password or user ID is present in tracked files.
- `archive/` is not staged.
- `build/` and `dist/` are not staged.
- sample `.csv`, `.xls`, and `.xlsx` files are not staged.

## If You Need To Share A Build

Do not push the built `dist/` folder to GitHub unless you explicitly want to version binary releases.

Preferred approach:
1. Keep source in GitHub.
2. Build locally with `build.bat`.
3. Zip `dist\ArrearListMaker\` separately for distribution.
