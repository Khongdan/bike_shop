@echo off
title BikeShop Pro

:: ---- Check venv ----
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found.
    echo Please run setup_windows.bat first.
    echo.
    pause
    exit /b 1
)

:: ---- Check main.py ----
if not exist "main.py" (
    echo [ERROR] main.py not found.
    echo Make sure you are running this from the bike_shop folder.
    echo.
    pause
    exit /b 1
)

:: ---- Activate and run ----
call venv\Scripts\activate.bat

echo Starting BikeShop Pro...
echo.
python main.py

:: ---- If crashed ----
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application exited with an error.
    echo See the message above for details.
    echo.
    pause
)
