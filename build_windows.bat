@echo off
title BikeShop Pro - Build Windows EXE

echo ============================================
echo   BikeShop Pro - Build .exe for Windows
echo ============================================
echo.

:: Check venv
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found.
    echo Please run setup_windows.bat first.
    pause & exit /b 1
)

call venv\Scripts\activate.bat

:: Install build deps
echo [..] Installing build dependencies...
pip install pyinstaller qrcode[pil] Pillow --quiet
echo [OK] Build dependencies ready.

echo.
echo [..] Building BikeShopPro.exe ...
echo      This may take 2-5 minutes. Please wait.
echo.

:: Run PyInstaller
pyinstaller bikeshop.spec --clean --noconfirm

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Build failed. See messages above.
    pause & exit /b 1
)

echo.
echo ============================================
echo   BUILD SUCCESSFUL!
echo.
echo   Output: dist\BikeShopPro.exe
echo   Size:   (check the dist folder)
echo.
echo   You can now copy dist\BikeShopPro.exe
echo   to any Windows PC and run it directly
echo   without installing Python.
echo ============================================
echo.

:: Open the dist folder
if exist "dist\BikeShopPro.exe" (
    echo Opening dist folder...
    start explorer dist
)
pause
