#!/usr/bin/env bash
# run_linux.sh — Start BikeShop Pro on Linux

# ---- Check venv ----
if [ ! -d "venv" ]; then
    echo "[ERROR] Virtual environment not found."
    echo "Please run ./setup_linux.sh first."
    exit 1
fi

# ---- Check main.py ----
if [ ! -f "main.py" ]; then
    echo "[ERROR] main.py not found."
    echo "Make sure you are running this from the bike_shop/ folder."
    exit 1
fi

# ---- Qt platform settings ----
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
export QT_XCB_GL_INTEGRATION=none

# ---- Run ----
source venv/bin/activate
echo "Starting BikeShop Pro..."
echo ""
python main.py
