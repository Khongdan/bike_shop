# 🚲 BikeShop Pro — Phần mềm Quản Lý Bán Hàng

> Dành cho cửa hàng xe đạp, linh kiện xe đạp & xe máy, dịch vụ sửa chữa.

---

## 📁 Cấu trúc thư mục

```
bike_shop/
├── main.py                  ← Điểm khởi động chương trình
├── helpers.py               ← Hàm tiện ích (format tiền, ngày...)
├── requirements.txt         ← Danh sách thư viện Python
│
├── database/
│   ├── __init__.py
│   └── db_manager.py        ← Toàn bộ thao tác SQLite
│
├── ui/
│   ├── __init__.py
│   ├── styles.py            ← Giao diện (QSS stylesheet)
│   ├── dialogs.py           ← Hộp thoại thêm/sửa dùng chung
│   ├── dashboard.py         ← Trang tổng quan
│   ├── products_widget.py   ← Quản lý sản phẩm
│   ├── inventory_widget.py  ← Quản lý kho hàng
│   ├── invoice_widget.py    ← Bán hàng & hóa đơn
│   └── contacts_widget.py   ← Khách hàng & Nhà cung cấp
│
├── setup_windows.bat        ← Cài đặt trên Windows
├── run_windows.bat          ← Chạy trên Windows
├── setup_linux.sh           ← Cài đặt trên Linux
└── run_linux.sh             ← Chạy trên Linux
```

---

## ⚙️ Yêu cầu hệ thống

| Yêu cầu      | Windows              | Linux (Ubuntu/Debian)    |
|--------------|----------------------|--------------------------|
| Python       | 3.10+                | 3.10+                    |
| Giao diện    | PyQt6 ≥ 6.4          | PyQt6 ≥ 6.4              |
| Màn hình     | 1024 × 768 trở lên   | 1024 × 768 trở lên       |
| Dung lượng   | ~150 MB (với venv)   | ~150 MB (với venv)       |

---

## 🚀 Hướng dẫn cài đặt & chạy

### Windows

```bat
:: Bước 1: Cài đặt (chỉ làm 1 lần)
setup_windows.bat

:: Bước 2: Chạy chương trình
run_windows.bat
```

### Linux (Ubuntu / Debian / Fedora)

```bash
# Bước 1: Cấp quyền thực thi
chmod +x setup_linux.sh run_linux.sh

# Bước 2: Cài đặt (chỉ làm 1 lần)
./setup_linux.sh

# Bước 3: Chạy chương trình
./run_linux.sh
```

### Chạy thủ công (cả hai hệ điều hành)

```bash
# Tạo môi trường ảo
python -m venv venv

# Kích hoạt (Windows)
venv\Scripts\activate

# Kích hoạt (Linux/macOS)
source venv/bin/activate

# Cài thư viện
pip install PyQt6

# Chạy
python main.py
```

---

## 📦 Dữ liệu lưu ở đâu?

Database SQLite được lưu tự động tại:
- **Windows:** `C:\Users\<TênUser>\.bike_shop\bike_shop.db`
- **Linux:** `/home/<username>/.bike_shop/bike_shop.db`

> 💡 Sao lưu định kỳ file `bike_shop.db` để bảo toàn dữ liệu.

---

## 🗂️ Các chức năng — Giai đoạn 1

| Module              | Chức năng                                               |
|---------------------|---------------------------------------------------------|
| 📊 Tổng quan        | Doanh thu hôm nay/tháng, hóa đơn gần đây, cảnh báo kho |
| 🧾 Bán hàng         | Tạo hóa đơn, giỏ hàng, giảm giá, VAT, lịch sử           |
| 📦 Sản phẩm         | Thêm/sửa/ẩn sản phẩm, danh mục, giá nhập/bán            |
| 🗄️ Kho hàng         | Tồn kho thực tế, nhập kho, điều chỉnh, cảnh báo hết hàng |
| 👥 Khách hàng       | Hồ sơ khách, lịch sử mua hàng, tìm kiếm                 |
| 🏭 Nhà cung cấp     | Thông tin NCC, người liên hệ, mã số thuế                 |

---

## 🔮 Lộ trình — Giai đoạn 2 & 3

- [ ] Module **sửa chữa xe** (phiếu tiếp nhận, trạng thái, bàn giao)
- [ ] **Nhập hàng** từ nhà cung cấp (tạo đơn nhập, cập nhật kho tự động)
- [ ] **Báo cáo & thống kê** (xuất Excel, PDF)
- [ ] **Phân quyền** người dùng (chủ / nhân viên)
- [ ] **Sao lưu tự động** theo lịch

---

## 🐞 Xử lý sự cố thường gặp

**Linux — Lỗi `xcb platform plugin`:**
```bash
sudo apt-get install -y libxcb-xinerama0 libxkbcommon-x11-0
export QT_QPA_PLATFORM=xcb
./run_linux.sh
```

**Lỗi font chữ bị vỡ (Linux):**
```bash
sudo apt-get install -y fonts-noto fonts-liberation
```

**Mất dữ liệu khi chuyển máy:**
Sao chép file `~/.bike_shop/bike_shop.db` sang máy mới trước khi chạy.
