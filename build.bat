@echo off
setlocal
echo ============================================
echo   Building Arrear List Maker Windows App
echo ============================================
echo.

:: Check if PyInstaller is installed
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo.
echo Building .exe file...
echo.

set "TEMP_BUILD_ROOT=%TEMP%\arrear_list_maker_build"
set "OUTPUT_DIR=%~dp0single_exe"

if exist "%TEMP_BUILD_ROOT%" rmdir /s /q "%TEMP_BUILD_ROOT%"
if exist "%OUTPUT_DIR%" rmdir /s /q "%OUTPUT_DIR%"

mkdir "%TEMP_BUILD_ROOT%"

python -m PyInstaller --clean --noconfirm --onefile --console ^
    --distpath "%TEMP_BUILD_ROOT%\dist" ^
    --workpath "%TEMP_BUILD_ROOT%\build" ^
    --name ArrearListMaker ^
    --collect-all customtkinter ^
    --hidden-import customtkinter ^
    --hidden-import webdriver_manager ^
    --hidden-import selenium ^
    --hidden-import pandas ^
    --hidden-import openpyxl ^
    --hidden-import xlrd ^
    --exclude-module torch ^
    --exclude-module tensorflow ^
    --exclude-module cv2 ^
    --exclude-module matplotlib ^
    --exclude-module scipy ^
    --exclude-module pytest ^
    --exclude-module pyarrow ^
    --exclude-module numba ^
    --exclude-module llvmlite ^
    --exclude-module imageio ^
    --exclude-module imageio_ffmpeg ^
    --exclude-module sympy ^
    --exclude-module IPython ^
    --exclude-module jedi ^
    --exclude-module pygments ^
    launcher.py

if %errorlevel% neq 0 (
    echo.
    echo BUILD FAILED! Check errors above.
    pause
    exit /b 1
)

mkdir "%OUTPUT_DIR%"
copy /y "%TEMP_BUILD_ROOT%\dist\ArrearListMaker.exe" "%OUTPUT_DIR%\ArrearListMaker.exe" >nul

if %errorlevel% neq 0 (
    echo.
    echo BUILD COPY FAILED! Package was built in temp but could not be copied back.
    echo Temp dist: %TEMP_BUILD_ROOT%\dist
    pause
    exit /b 1
)

echo.
echo ============================================
echo   BUILD SUCCESSFUL!
echo ============================================
echo.
echo Output folder: single_exe\
echo Run: single_exe\ArrearListMaker.exe
echo.
pause
