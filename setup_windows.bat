@echo off
title BikeShop Pro - Setup

echo ============================================
echo   BikeShop Pro - Environment Setup
echo ============================================
echo.

:: ---- Check Python ----
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found.
    echo Please install Python 3.10+ from https://python.org
    echo Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do set PY_VER=%%i
echo [OK] Found: %PY_VER%

:: ---- Create virtual environment ----
echo.
if not exist "venv\" (
    echo [..] Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [OK] Virtual environment already exists - skipping.
)

:: ---- Activate venv ----
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERROR] Cannot activate virtual environment.
    pause
    exit /b 1
)

:: ---- Upgrade pip ----
echo.
echo [..] Upgrading pip...
python -m pip install --upgrade pip --quiet

:: ---- Install PyQt6 ----
echo [..] Installing PyQt6 (may take 1-2 minutes)...
pip install PyQt6 openpyxl reportlab --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install PyQt6. Check internet connection.
    pause
    exit /b 1
)
echo [OK] PyQt6 installed.

echo.
echo ============================================
echo   Setup complete!
echo   Run  run_windows.bat  to start the app.
echo ============================================
echo.
pause
