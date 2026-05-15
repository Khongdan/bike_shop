# ui/settings_widget.py – Cài đặt chương trình (chỉ Admin)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QGroupBox,
    QDoubleSpinBox, QCheckBox, QMessageBox, QFrame, QTabWidget
)
from PyQt6.QtCore import Qt


class SettingsWidget(QWidget):
    """Cài đặt thông tin cửa hàng và tùy chọn hệ thống (chỉ Admin)."""

    def __init__(self, db, settings_engine, parent=None):
        super().__init__(parent)
        self.db       = db
        self.settings = settings_engine
        self._build()
        self._load_values()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)

        title = QLabel("⚙️  Cài đặt chương trình")
        title.setObjectName("page_title")
        root.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_shop_tab(),   "🏪  Thông tin cửa hàng")
        tabs.addTab(self._build_system_tab(), "🔧  Hệ thống")
        root.addWidget(tabs)

    # ── Tab 1: Thông tin cửa hàng ─────────────────────────────────
    def _build_shop_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        grp = QGroupBox("Thông tin cửa hàng")
        form = QFormLayout(grp)
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_name    = QLineEdit()
        self.txt_name.setPlaceholderText("Tên cửa hàng hiển thị trên hóa đơn")
        self.txt_address = QLineEdit()
        self.txt_address.setPlaceholderText("Địa chỉ cửa hàng")
        self.txt_phone   = QLineEdit()
        self.txt_phone.setPlaceholderText("Số điện thoại liên hệ")
        self.txt_tax     = QLineEdit()
        self.txt_tax.setPlaceholderText("Mã số thuế (nếu có)")

        form.addRow("Tên cửa hàng *:", self.txt_name)
        form.addRow("Địa chỉ:", self.txt_address)
        form.addRow("Điện thoại:", self.txt_phone)
        form.addRow("Mã số thuế:", self.txt_tax)
        lay.addWidget(grp)

        grp2 = QGroupBox("Cài đặt hóa đơn & sửa chữa")
        form2 = QFormLayout(grp2)
        form2.setSpacing(10)
        form2.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_inv_prefix = QLineEdit()
        self.txt_inv_prefix.setMaximumWidth(100)
        self.txt_inv_prefix.setPlaceholderText("VD: HD")
        self.txt_rep_prefix = QLineEdit()
        self.txt_rep_prefix.setMaximumWidth(100)
        self.txt_rep_prefix.setPlaceholderText("VD: SC")

        self.spn_tax = QDoubleSpinBox()
        self.spn_tax.setRange(0, 30)
        self.spn_tax.setSuffix(" %")
        self.spn_tax.setSingleStep(0.5)
        self.spn_tax.setMaximumWidth(130)

        form2.addRow("Tiền tố hóa đơn:", self.txt_inv_prefix)
        form2.addRow("Tiền tố phiếu SC:", self.txt_rep_prefix)
        form2.addRow("Thuế VAT mặc định:", self.spn_tax)
        lay.addWidget(grp2)
        lay.addStretch()

        # Nút lưu
        btn_row = QHBoxLayout(); btn_row.addStretch()
        btn_save = QPushButton("💾  Lưu cài đặt cửa hàng")
        btn_save.setObjectName("btn_success")
        btn_save.clicked.connect(self._save_shop)
        btn_row.addWidget(btn_save)
        lay.addLayout(btn_row)
        return w

    # ── Tab 2: Hệ thống ────────────────────────────────────────────
    def _build_system_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        grp_warn = QGroupBox("Cảnh báo & Thông báo")
        form_w   = QFormLayout(grp_warn)
        form_w.setSpacing(10)
        form_w.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.chk_low_stock = QCheckBox("Hiển thị cảnh báo khi tồn kho dưới mức tối thiểu")
        self.chk_low_stock.setChecked(True)
        form_w.addRow("Cảnh báo tồn kho:", self.chk_low_stock)
        lay.addWidget(grp_warn)

        grp_db = QGroupBox("Thông tin hệ thống")
        db_lay = QFormLayout(grp_db)
        db_lay.setSpacing(10)
        db_lay.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        # Thống kê DB
        self._lbl_db_path    = QLabel()
        self._lbl_db_path.setWordWrap(True)
        self._lbl_db_path.setStyleSheet("color:#5D6D7E;font-size:9pt;")
        self._lbl_db_size    = QLabel()
        self._lbl_db_size.setStyleSheet("color:#5D6D7E;font-size:9pt;")
        self._lbl_db_records = QLabel()
        self._lbl_db_records.setStyleSheet("color:#5D6D7E;font-size:9pt;")

        db_lay.addRow("Đường dẫn DB:", self._lbl_db_path)
        db_lay.addRow("Kích thước DB:", self._lbl_db_size)
        db_lay.addRow("Tổng bản ghi:", self._lbl_db_records)
        lay.addWidget(grp_db)

        grp_opt = QGroupBox("Tối ưu hóa Database")
        opt_lay = QHBoxLayout(grp_opt)
        lbl_opt = QLabel(
            "Dọn dẹp và nén database để tăng tốc độ truy vấn.\n"
            "Thực hiện khi chương trình chậm sau nhiều tháng sử dụng.")
        lbl_opt.setWordWrap(True)
        lbl_opt.setStyleSheet("color:#5D6D7E;font-size:9pt;")
        opt_lay.addWidget(lbl_opt, 1)
        btn_opt = QPushButton("🔧  Tối ưu ngay")
        btn_opt.setObjectName("btn_warning")
        btn_opt.clicked.connect(self._optimize_db)
        opt_lay.addWidget(btn_opt)
        lay.addWidget(grp_opt)
        lay.addStretch()

        btn_row = QHBoxLayout(); btn_row.addStretch()
        btn_save = QPushButton("💾  Lưu cài đặt hệ thống")
        btn_save.setObjectName("btn_success")
        btn_save.clicked.connect(self._save_system)
        btn_row.addWidget(btn_save)
        lay.addLayout(btn_row)
        return w

    # ─── Tải giá trị ─────────────────────────────────────────────
    def _load_values(self):
        s = self.settings
        self.txt_name.setText(s.get("shop_name", ""))
        self.txt_address.setText(s.get("shop_address", ""))
        self.txt_phone.setText(s.get("shop_phone", ""))
        self.txt_tax.setText(s.get("shop_tax_code", ""))
        self.txt_inv_prefix.setText(s.get("invoice_prefix", "HD"))
        self.txt_rep_prefix.setText(s.get("repair_prefix", "SC"))
        self.spn_tax.setValue(float(s.get("default_tax_pct", 0)))
        self.chk_low_stock.setChecked(bool(s.get("low_stock_warning", True)))
        self._refresh_db_stats()

    def _refresh_db_stats(self):
        from pathlib import Path
        db_path = self.db.db_path
        p = Path(db_path)
        self._lbl_db_path.setText(db_path)
        if p.exists():
            size_kb = p.stat().st_size // 1024
            self._lbl_db_size.setText(
                f"{size_kb} KB" if size_kb < 1024
                else f"{size_kb/1024:.1f} MB")
        else:
            self._lbl_db_size.setText("—")
        try:
            conn = self.db.get_connection()
            c = conn.cursor()
            c.execute("""
                SELECT
                    (SELECT COUNT(*) FROM products)  +
                    (SELECT COUNT(*) FROM invoices)  +
                    (SELECT COUNT(*) FROM repair_orders) +
                    (SELECT COUNT(*) FROM customers)
            """)
            total = c.fetchone()[0]
            self._lbl_db_records.setText(f"{total:,} bản ghi")
        except Exception:
            self._lbl_db_records.setText("—")

    # ─── Lưu ─────────────────────────────────────────────────────
    def _save_shop(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Lỗi", "Tên cửa hàng không được để trống.")
            return
        self.settings.set_many({
            "shop_name":        name,
            "shop_address":     self.txt_address.text().strip(),
            "shop_phone":       self.txt_phone.text().strip(),
            "shop_tax_code":    self.txt_tax.text().strip(),
            "invoice_prefix":   self.txt_inv_prefix.text().strip() or "HD",
            "repair_prefix":    self.txt_rep_prefix.text().strip() or "SC",
            "default_tax_pct":  self.spn_tax.value(),
        })
        QMessageBox.information(self, "Đã lưu",
            "✅  Thông tin cửa hàng đã được cập nhật.")

    def _save_system(self):
        self.settings.set_many({
            "low_stock_warning": self.chk_low_stock.isChecked(),
        })
        QMessageBox.information(self, "Đã lưu",
            "✅  Cài đặt hệ thống đã được cập nhật.")

    def _optimize_db(self):
        reply = QMessageBox.question(
            self, "Tối ưu hóa database",
            "Thực hiện VACUUM và ANALYZE trên database?\n"
            "Quá trình này có thể mất vài giây.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            conn = self.db.get_connection()
            conn.execute("PRAGMA analysis_limit=400")
            conn.execute("PRAGMA optimize")
            conn.execute("VACUUM")
            self._refresh_db_stats()
            QMessageBox.information(self, "Hoàn thành",
                "✅  Database đã được tối ưu hóa thành công.")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", str(e))
