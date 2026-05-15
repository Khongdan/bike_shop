#!/usr/bin/env bash
# setup_linux.sh — BikeShop Pro setup for Linux (Ubuntu/Debian/Fedora/Arch)
set -e

echo "============================================"
echo "  BikeShop Pro - Linux Setup"
echo "============================================"
echo ""

# ---- Detect package manager ----
if command -v apt-get &>/dev/null; then
    PKG_MGR="apt"
elif command -v dnf &>/dev/null; then
    PKG_MGR="dnf"
elif command -v pacman &>/dev/null; then
    PKG_MGR="pacman"
else
    PKG_MGR="unknown"
    echo "[WARN] Unknown package manager. Skipping system packages."
fi

# ---- Install system dependencies ----
echo "[..] Installing system dependencies ($PKG_MGR)..."
if [ "$PKG_MGR" = "apt" ]; then
    sudo apt-get update -qq
    sudo apt-get install -y \
        python3 python3-pip python3-venv \
        libxcb-xinerama0 libxcb-icccm4 libxcb-image0 \
        libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
        libxcb-xkb1 libxkbcommon-x11-0 libglib2.0-0 \
        fonts-noto fonts-liberation 2>/dev/null || true
elif [ "$PKG_MGR" = "dnf" ]; then
    sudo dnf install -y \
        python3 python3-pip \
        xcb-util-wm xcb-util-image xcb-util-keysyms \
        xcb-util-renderutil libxkbcommon-x11 \
        google-noto-sans-fonts 2>/dev/null || true
elif [ "$PKG_MGR" = "pacman" ]; then
    sudo pacman -S --noconfirm --needed \
        python python-pip \
        xcb-util-wm xcb-util-image xcb-util-keysyms \
        xcb-util-renderutil libxkbcommon-x11 \
        noto-fonts 2>/dev/null || true
fi
echo "[OK] System dependencies done."

# ---- Create virtual environment ----
echo ""
if [ ! -d "venv" ]; then
    echo "[..] Creating Python virtual environment..."
    python3 -m venv venv
    echo "[OK] Virtual environment created."
else
    echo "[OK] Virtual environment already exists - skipping."
fi

# ---- Install PyQt6 ----
echo ""
echo "[..] Installing PyQt6 (may take 1-2 minutes)..."
source venv/bin/activate
pip install --upgrade pip --quiet
pip install PyQt6 openpyxl reportlab --quiet
echo "[OK] PyQt6 installed."

# ---- Make run script executable ----
chmod +x run_linux.sh 2>/dev/null || true

echo ""
echo "============================================"
echo "  Setup complete!"
echo "  Run:  ./run_linux.sh  to start the app."
echo "============================================"
