# main.py – BikeShop Pro (v5 – Final)
import sys
import os

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QLabel, QPushButton, QFrame,
    QScrollArea, QStackedWidget, QStatusBar, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

from database.db_manager      import DatabaseManager
from settings_engine          import SettingsEngine
from backup_engine            import BackupEngine
from ui.styles                import STYLE
from ui.login_dialog          import LoginDialog
from ui.dashboard             import DashboardWidget
from ui.products_widget       import ProductsWidget
from ui.inventory_widget      import InventoryWidget
from ui.invoice_widget        import InvoiceWidget
from ui.contacts_widget       import CustomersWidget, SuppliersWidget
from ui.repair_widget         import RepairWidget
from ui.repair_service_widget import RepairServiceWidget
from ui.report_widget         import ReportWidget
from ui.user_widget           import UserWidget
from ui.backup_widget         import BackupWidget
from ui.settings_widget       import SettingsWidget
from ui.qr_widget             import QRWidget


class MainWindow(QMainWindow):
    def __init__(self, db, settings, backup_engine, current_user):
        super().__init__()
        self.db            = db
        self.settings      = settings
        self.backup_engine = backup_engine
        self.current_user  = current_user
        self._is_admin     = current_user.get('role') == 'admin'

        shop_name = settings.get("shop_name", "Cua hang xe dap")
        self.setWindowTitle(f"{shop_name} -- Quan ly ban hang")
        self.resize(1360, 820)
        self.setMinimumSize(1100, 680)
        if settings.get("window_maximized"):
            self.showMaximized()

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._sidebar = self._build_sidebar()
        root.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        root.addWidget(self._stack, 1)

        # ── Đăng ký tất cả trang ────────────────────────────────
        self._pages = {}
        self._add_page("dashboard",       DashboardWidget(self.db))
        self._add_page("invoices",        InvoiceWidget(self.db))
        self._add_page("repairs",         RepairWidget(self.db))
        self._add_page("repair_services", RepairServiceWidget(self.db))
        self._add_page("products",        ProductsWidget(self.db))
        self._add_page("inventory",       InventoryWidget(self.db))
        self._add_page("qrcodes",         QRWidget(self.db))
        self._add_page("customers",       CustomersWidget(self.db))
        self._add_page("suppliers",       SuppliersWidget(self.db))
        if self._is_admin:
            self._add_page("reports",  ReportWidget(self.db))
            self._add_page("backup",   BackupWidget(self.db, backup_engine, settings))
            self._add_page("settings", SettingsWidget(self.db, settings))
            self._add_page("users",    UserWidget(self.db, current_user))

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._update_clock)
        self._clock.start(1000)
        self._update_clock()

        self._nav_buttons['dashboard'].setChecked(True)
        self._switch_page("dashboard")

    # ─── Sidebar ─────────────────────────────────────────────────
    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        layout  = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(0)

        # Tên ứng dụng (tránh emoji trên Windows bằng cách dùng text thuần)
        shop_name = self.settings.get("shop_name", "BikeShop Pro")
        lbl_title = QLabel(f"  {shop_name}")
        lbl_title.setObjectName("app_title")
        lbl_title.setWordWrap(True)
        layout.addWidget(lbl_title)

        role_txt = "Quan tri vien" if self._is_admin else "Nhan vien"
        full_name = self.current_user.get('full_name', '')
        lbl_user = QLabel(f"  {full_name}\n  [{role_txt}]")
        lbl_user.setStyleSheet(
            "color:#8FB8DC; font-size:8.5pt; padding:2px 14px 12px 14px;")
        layout.addWidget(lbl_user)

        div = QFrame()
        div.setObjectName("sidebar_divider")
        div.setFixedHeight(1)
        layout.addWidget(div)

        # ── Định nghĩa menu ──────────────────────────────────────
        # Dùng text thuần ASCII / Latin để tránh lỗi font Windows
        # Thay thế emoji bằng ký tự đặc biệt an toàn
        nav_sections = [
            ("TONG QUAN", [
                ("dashboard",       "  Tong quan"),
            ]),
            ("BAN HANG", [
                ("invoices",        "  Ban hang / Hoa don"),
            ]),
            ("SUA CHUA", [
                ("repairs",         "  Phieu sua chua"),
                ("repair_services", "  Danh muc dich vu"),
            ]),
            ("HANG HOA", [
                ("products",        "  San pham"),
                ("inventory",       "  Kho hang"),
                ("qrcodes",         "  Ma QR san pham"),
            ]),
            ("DOI TAC", [
                ("customers",       "  Khach hang"),
                ("suppliers",       "  Nha cung cap"),
            ]),
        ]
        if self._is_admin:
            nav_sections.append(("QUAN TRI", [
                ("reports",  "  Bao cao va Thong ke"),
                ("backup",   "  Sao luu du lieu"),
                ("settings", "  Cai dat"),
                ("users",    "  Nguoi dung va Quyen"),
            ]))

        self._nav_buttons = {}
        for section_label, items in nav_sections:
            sec = QLabel(section_label)
            sec.setObjectName("section_label")
            layout.addWidget(sec)
            for key, text in items:
                btn = QPushButton(text)
                btn.setObjectName("nav_btn")
                btn.setCheckable(True)
                btn.setFixedHeight(40)
                btn.clicked.connect(lambda _, k=key: self._switch_page(k))
                layout.addWidget(btn)
                self._nav_buttons[key] = btn

        layout.addStretch()

        btn_logout = QPushButton("  Dang xuat")
        btn_logout.setStyleSheet(
            "QPushButton{background:transparent; color:#8FB8DC; border:none;"
            "text-align:left; padding:10px 14px 10px 18px; font-size:10pt;}"
            "QPushButton:hover{background:#B91C1C; color:white;}")
        btn_logout.clicked.connect(self._logout)
        layout.addWidget(btn_logout)

        ver = QLabel("  v5.0.0")
        ver.setStyleSheet("color:#3D5A88; font-size:8pt; padding:2px 14px;")
        layout.addWidget(ver)
        return sidebar

    # ─── Chuyển trang ────────────────────────────────────────────
    def _add_page(self, key, widget):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(widget)
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.addWidget(scroll)
        self._stack.addWidget(container)
        self._pages[key] = (container, widget)

    def _switch_page(self, key):
        if key not in self._pages:
            return
        container, widget = self._pages[key]
        self._stack.setCurrentWidget(container)
        for k, btn in self._nav_buttons.items():
            btn.setChecked(k == key)

        # Làm mới dữ liệu khi chuyển trang
        from ui.inventory_widget import InventoryWidget
        from ui.invoice_widget   import InvoiceWidget
        from ui.repair_widget    import RepairWidget
        from ui.user_widget      import UserWidget
        from ui.backup_widget    import BackupWidget

        refresh_map = {
            "dashboard": lambda w: w.refresh()
                         if isinstance(w, DashboardWidget) else None,
            "inventory": lambda w: w.load_data()
                         if isinstance(w, InventoryWidget) else None,
            "invoices":  lambda w: w.load_history()
                         if isinstance(w, InvoiceWidget) else None,
            "repairs":   lambda w: w.load_data()
                         if isinstance(w, RepairWidget) else None,
            "users":     lambda w: w.load_data()
                         if isinstance(w, UserWidget) else None,
            "backup":    lambda w: w.load_data()
                         if isinstance(w, BackupWidget) else None,
        }
        if key in refresh_map:
            refresh_map[key](widget)

    def _update_clock(self):
        from datetime import datetime
        now      = datetime.now().strftime("%H:%M:%S   %d/%m/%Y")
        role_txt = "Admin" if self._is_admin else "Nhan vien"
        full     = self.current_user.get('full_name', '')
        self.status.showMessage(
            f"  {now}   |   {full} ({role_txt})", 0)

    # ─── Đăng xuất / Thoát ───────────────────────────────────────
    def _logout(self):
        reply = QMessageBox.question(
            self, "Dang xuat",
            "Ban co chac muon dang xuat?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._clock.stop()
            self.backup_engine.stop_auto_backup()
            self.settings.set("window_maximized", self.isMaximized())
            self.db.close()
            self.close()
            _run_app()

    def closeEvent(self, event):
        reply = QMessageBox.question(
            self, "Thoat chuong trinh",
            "Ban co chac muon thoat?\n"
            "Chuong trinh se tu sao luu du lieu truoc khi dong.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.backup_engine.backup_now("on_exit")
            except Exception:
                pass
            self.backup_engine.stop_auto_backup()
            self.settings.set("window_maximized", self.isMaximized())
            self.db.close()
            event.accept()
        else:
            event.ignore()


# ─── Khởi động ────────────────────────────────────────────────────────────────
_app = None


def _run_app():
    global _app
    db = DatabaseManager()
    db.initialize()
    db.init_users()

    settings = SettingsEngine()
    backup   = BackupEngine(
        db_path=db.db_path,
        max_backups=int(settings.get("backup_max_count", 30))
    )

    login = LoginDialog(db)
    if login.exec() != LoginDialog.DialogCode.Accepted:
        if _app:
            _app.quit()
        return

    if settings.get("auto_backup_enabled", True):
        backup.start_auto_backup(
            int(settings.get("backup_interval_minutes", 60)))

    win = MainWindow(db, settings, backup, login.current_user)
    win.show()
    _run_app._win = win


def main():
    global _app
    _app = QApplication(sys.argv)
    _app.setApplicationName("BikeShop Pro")
    _app.setOrganizationName("BikeShop")

    # Font an toàn cho cả Windows lẫn Linux
    for fname in ("Segoe UI", "Noto Sans", "Liberation Sans", "Arial"):
        f = QFont(fname, 10)
        if f.exactMatch() or fname == "Arial":
            _app.setFont(f)
            break

    _app.setStyleSheet(STYLE)
    _run_app()
    sys.exit(_app.exec())


if __name__ == "__main__":
    main()
