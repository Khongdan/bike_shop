#!/usr/bin/env bash
# build_linux.sh – Build BikeShop Pro cho Linux
# Tạo: (1) file binary độc lập  (2) gói .deb cho Debian 13 / Ubuntu
set -e

APP_NAME="BikeShopPro"
APP_VERSION="4.0.0"
APP_DESC="Phan mem quan ly ban hang xe dap va linh kien"
MAINTAINER="BikeShop <admin@bikeshop.local>"
ARCH="amd64"

echo "============================================"
echo "  BikeShop Pro - Build Linux"
echo "  Version: $APP_VERSION"
echo "============================================"
echo ""

# ── Kiểm tra môi trường ──────────────────────────────────────────
if [ ! -d "venv" ]; then
    echo "[ERROR] Virtual environment not found."
    echo "Please run ./setup_linux.sh first."
    exit 1
fi

source venv/bin/activate

# ── Cài phụ thuộc build ──────────────────────────────────────────
echo "[..] Installing build dependencies..."
pip install pyinstaller "qrcode[pil]" Pillow --quiet
echo "[OK] Build dependencies installed."

# ── Build binary bằng PyInstaller ────────────────────────────────
echo ""
echo "[..] Building standalone binary with PyInstaller..."
echo "     (This may take 2-5 minutes)"

pyinstaller bikeshop.spec --clean --noconfirm \
    --distpath dist_linux \
    2>&1 | tail -20

BINARY="dist_linux/$APP_NAME"
if [ ! -f "$BINARY" ]; then
    echo "[ERROR] Build failed. Binary not found."
    exit 1
fi

chmod +x "$BINARY"
SIZE=$(du -sh "$BINARY" | cut -f1)
echo "[OK] Binary built: $BINARY  ($SIZE)"

# ── Tạo gói .deb cho Debian 13 / Ubuntu ─────────────────────────
echo ""
echo "[..] Creating .deb package..."

DEB_ROOT="deb_build/${APP_NAME}_${APP_VERSION}_${ARCH}"
rm -rf "$DEB_ROOT"

# Cấu trúc thư mục .deb
mkdir -p "$DEB_ROOT/DEBIAN"
mkdir -p "$DEB_ROOT/usr/local/bin"
mkdir -p "$DEB_ROOT/usr/share/applications"
mkdir -p "$DEB_ROOT/usr/share/pixmaps"
mkdir -p "$DEB_ROOT/usr/share/doc/$APP_NAME"

# Copy binary
cp "$BINARY" "$DEB_ROOT/usr/local/bin/$APP_NAME"
chmod 755 "$DEB_ROOT/usr/local/bin/$APP_NAME"

# File control (metadata gói .deb)
cat > "$DEB_ROOT/DEBIAN/control" << CTRL
Package: bikeshop-pro
Version: $APP_VERSION
Section: office
Priority: optional
Architecture: $ARCH
Depends: libxcb1, libxcb-xinerama0, libxkbcommon-x11-0, libgl1
Maintainer: $MAINTAINER
Description: $APP_DESC
 BikeShop Pro la phan mem quan ly ban hang danh cho
 cua hang xe dap, linh kien, va dich vu sua chua.
 .
 Tinh nang: Ban hang, Kho hang, Sua chua, Bao cao,
 Ma QR, Sao luu tu dong, Phan quyen nguoi dung.
CTRL

# Script cài đặt sau (post-install)
cat > "$DEB_ROOT/DEBIAN/postinst" << 'POSTINST'
#!/bin/bash
set -e
# Cập nhật database desktop entries
if command -v update-desktop-database &>/dev/null; then
    update-desktop-database /usr/share/applications/ 2>/dev/null || true
fi
echo "BikeShop Pro da duoc cai dat thanh cong."
echo "Chay bang lenh: BikeShopPro"
echo "Hoac tim trong menu ung dung: BikeShop Pro"
POSTINST
chmod 755 "$DEB_ROOT/DEBIAN/postinst"

# Script gỡ cài đặt (pre-remove)
cat > "$DEB_ROOT/DEBIAN/prerm" << 'PRERM'
#!/bin/bash
set -e
echo "Dang go cai dat BikeShop Pro..."
PRERM
chmod 755 "$DEB_ROOT/DEBIAN/prerm"

# Desktop entry (icon trong menu ứng dụng)
cat > "$DEB_ROOT/usr/share/applications/$APP_NAME.desktop" << DESKTOP
[Desktop Entry]
Version=1.0
Type=Application
Name=BikeShop Pro
GenericName=Quan ly ban hang xe dap
Comment=$APP_DESC
Exec=$APP_NAME
Icon=bikeshop
Categories=Office;Finance;
Keywords=ban hang;hoa don;xe dap;linh kien;sua chua;
StartupNotify=true
DESKTOP

# Tạo icon đơn giản (SVG text-based)
cat > "$DEB_ROOT/usr/share/pixmaps/bikeshop.svg" << 'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="12" fill="#1B3A6B"/>
  <text x="32" y="44" font-size="36" text-anchor="middle" fill="white">🚲</text>
</svg>
SVG

# Copyright
cat > "$DEB_ROOT/usr/share/doc/$APP_NAME/copyright" << DOC
BikeShop Pro v$APP_VERSION
Copyright (C) $(date +%Y) BikeShop
License: MIT
DOC

# ── Build .deb ────────────────────────────────────────────────────
DEB_FILE="${APP_NAME}_${APP_VERSION}_${ARCH}.deb"

if command -v dpkg-deb &>/dev/null; then
    dpkg-deb --build "$DEB_ROOT" "$DEB_FILE"
    DEB_SIZE=$(du -sh "$DEB_FILE" | cut -f1)
    echo "[OK] .deb package: $DEB_FILE  ($DEB_SIZE)"
else
    echo "[WARN] dpkg-deb not found. Skipping .deb creation."
    echo "       Install with: sudo apt install dpkg-dev"
fi

# ── Tóm tắt kết quả ──────────────────────────────────────────────
echo ""
echo "============================================"
echo "  BUILD COMPLETE!"
echo ""
echo "  Binary (chay truc tiep):"
echo "    $BINARY"
echo "    -> Sao chep file nay sang may Linux khac va chay truc tiep"
echo ""
if [ -f "$DEB_FILE" ]; then
echo "  Goi .deb (Debian 13 / Ubuntu):"
echo "    $DEB_FILE"
echo "    -> Cai dat: sudo dpkg -i $DEB_FILE"
echo "    -> Go cai:  sudo dpkg -r bikeshop-pro"
fi
echo "============================================"
