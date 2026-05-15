# bikeshop.spec – Cấu hình PyInstaller để đóng gói BikeShop Pro
# Dùng cho cả Windows (.exe) và Linux (.bin)
#
# Cách dùng:
#   pyinstaller bikeshop.spec
#
# Output:
#   dist/BikeShopPro.exe   (Windows)
#   dist/BikeShopPro       (Linux)

import sys
from pathlib import Path

block_cipher = None
APP_NAME     = "BikeShopPro"
MAIN_SCRIPT  = "main.py"

# Thu thập tất cả dữ liệu cần thiết
datas = [
    # Không cần thêm gì đặc biệt vì app dùng database ngoài (home dir)
]

# Các hidden imports mà PyInstaller hay bỏ sót
hiddenimports = [
    # PyQt6
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtWidgets",
    "PyQt6.QtPrintSupport",
    "PyQt6.sip",
    # Database
    "sqlite3",
    # Export
    "openpyxl",
    "openpyxl.styles",
    "openpyxl.utils",
    "openpyxl.utils.dataframe",
    "reportlab",
    "reportlab.lib",
    "reportlab.lib.pagesizes",
    "reportlab.lib.colors",
    "reportlab.lib.units",
    "reportlab.lib.styles",
    "reportlab.lib.enums",
    "reportlab.platypus",
    "reportlab.pdfbase",
    "reportlab.pdfbase.pdfmetrics",
    "reportlab.pdfbase.ttfonts",
    "reportlab.pdfbase.cidfonts",
    # QR
    "qrcode",
    "qrcode.image.pil",
    "qrcode.constants",
    "PIL",
    "PIL.Image",
    "PIL.ImageDraw",
    "PIL.ImageFont",
    # Stdlib
    "hashlib",
    "json",
    "threading",
    "subprocess",
    "shutil",
    "pathlib",
]

a = Analysis(
    [MAIN_SCRIPT],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        "test",
        "unittest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,            # Nén file nhỏ hơn (cần cài upx)
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,       # Không hiện cửa sổ console đen
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon="icon.ico",   # Bỏ comment và thêm file icon nếu có
)
