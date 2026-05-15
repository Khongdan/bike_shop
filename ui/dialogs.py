# ui/dialogs.py – Reusable form dialogs
import sys
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox,
    QTextEdit, QPushButton, QMessageBox, QGroupBox, QFrame
)
from PyQt6.QtCore import Qt
from helpers import format_vnd


def _separator():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet("color:#DFE4EC;")
    return line


class _BaseDialog(QDialog):
    def __init__(self, parent=None, title="", width=480):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.setModal(True)
        self._layout = QVBoxLayout(self)
        self._layout.setSpacing(10)
        heading = QLabel(title)
        heading.setStyleSheet(
            "font-size:13pt;font-weight:bold;color:#1B3A6B;padding-bottom:4px;")
        self._layout.addWidget(heading)
        self._layout.addWidget(_separator())

    def _button_row(self, save_text="💾  Lưu"):
        row = QHBoxLayout()
        row.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton(save_text)
        btn_save.setObjectName("btn_success")
        btn_save.clicked.connect(self._on_save)
        row.addWidget(btn_cancel)
        row.addWidget(btn_save)
        return row

    def _on_save(self):
        raise NotImplementedError


# ─── Product Dialog ───────────────────────────────────────────────────────────
class ProductDialog(_BaseDialog):
    """Thêm / sửa sản phẩm — có ảnh minh họa."""

    def __init__(self, db, parent=None, product=None):
        title = "Sửa sản phẩm" if product else "Thêm sản phẩm mới"
        super().__init__(parent, title, 760)
        self.db      = db
        self.product = product
        self._build()

    def _build(self):
        body = QHBoxLayout()
        body.setSpacing(14)

        # ── Cột trái: thông tin sản phẩm ─────────────────────────
        left_grp = QGroupBox("Thông tin sản phẩm")
        form = QFormLayout(left_grp)
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText("Tự động tạo nếu để trống")
        form.addRow("Mã SP:", self.txt_code)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Tên sản phẩm *")
        form.addRow("Tên sản phẩm *:", self.txt_name)

        self.cmb_cat = QComboBox()
        self.cmb_cat.addItem("-- Chọn danh mục --", None)
        for row in self.db.get_categories():
            self.cmb_cat.addItem(row['name'], row['id'])
        form.addRow("Danh mục:", self.cmb_cat)

        self.cmb_unit = QComboBox()
        self.cmb_unit.setEditable(True)
        for u in ["cái", "bộ", "chiếc", "hộp", "kg", "lít", "m", "đôi"]:
            self.cmb_unit.addItem(u)
        form.addRow("Đơn vị:", self.cmb_unit)

        self.spn_buy = QDoubleSpinBox()
        self.spn_buy.setRange(0, 999_999_999)
        self.spn_buy.setSuffix("  ₫")
        self.spn_buy.setSingleStep(1000)
        self.spn_buy.setGroupSeparatorShown(True)
        form.addRow("Giá nhập:", self.spn_buy)

        self.spn_sell = QDoubleSpinBox()
        self.spn_sell.setRange(0, 999_999_999)
        self.spn_sell.setSuffix("  ₫")
        self.spn_sell.setSingleStep(1000)
        self.spn_sell.setGroupSeparatorShown(True)
        form.addRow("Giá bán *:", self.spn_sell)

        self.cmb_sup = QComboBox()
        self.cmb_sup.addItem("-- Không có --", None)
        for row in self.db.get_suppliers():
            self.cmb_sup.addItem(row['name'], row['id'])
        form.addRow("Nhà cung cấp:", self.cmb_sup)

        self.spn_qty = QDoubleSpinBox()
        self.spn_qty.setRange(0, 999_999)
        self.spn_qty.setSingleStep(1)
        form.addRow("Tồn đầu kỳ:", self.spn_qty)
        if self.product:
            self.spn_qty.setEnabled(False)
            self.spn_qty.setToolTip(
                "Dùng chức năng 'Nhập kho' để điều chỉnh tồn kho")

        self.spn_min = QDoubleSpinBox()
        self.spn_min.setRange(0, 9999)
        self.spn_min.setSingleStep(1)
        self.spn_min.setValue(5)
        form.addRow("Tồn tối thiểu:", self.spn_min)

        self.txt_desc = QTextEdit()
        self.txt_desc.setMaximumHeight(65)
        self.txt_desc.setPlaceholderText("Mô tả (tuỳ chọn)")
        form.addRow("Mô tả:", self.txt_desc)

        body.addWidget(left_grp, 3)

        # ── Cột phải: ảnh minh họa ────────────────────────────────
        right_grp = QGroupBox("🖼️  Ảnh minh họa")
        right_lay = QVBoxLayout(right_grp)
        right_lay.setSpacing(8)

        from ui.image_picker import ImagePickerWidget
        code = self.product['code'] if self.product else ""
        name = self.product['name'] if self.product else ""
        self._img_picker = ImagePickerWidget(
            self, product_code=code, product_name=name)
        right_lay.addWidget(self._img_picker)
        right_lay.addStretch()
        body.addWidget(right_grp, 2)

        self._layout.addLayout(body)
        self._layout.addWidget(_separator())
        self._layout.addLayout(self._button_row())

        # Pre-fill nếu đang sửa
        if self.product:
            self.txt_code.setText(self.product['code'])
            self.txt_name.setText(self.product['name'])
            self._set_combo(self.cmb_cat, self.product['category_id'])
            idx = self.cmb_unit.findText(self.product['unit'])
            if idx >= 0:
                self.cmb_unit.setCurrentIndex(idx)
            else:
                self.cmb_unit.setCurrentText(self.product['unit'])
            self.spn_buy.setValue(self.product['purchase_price'])
            self.spn_sell.setValue(self.product['selling_price'])
            self._set_combo(self.cmb_sup, self.product['supplier_id'])
            self.spn_qty.setValue(self.product['stock_quantity'])
            self.spn_min.setValue(self.product['min_quantity'])
            self.txt_desc.setPlainText(self.product['description'] or "")
        else:
            self.txt_code.setText(self.db.generate_product_code())

    def _set_combo(self, combo, value):
        for i in range(combo.count()):
            if combo.itemData(i) == value:
                combo.setCurrentIndex(i)
                return

    def _on_save(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên sản phẩm.")
            self.txt_name.setFocus()
            return
        if self.spn_sell.value() <= 0:
            QMessageBox.warning(self, "Lỗi", "Giá bán phải lớn hơn 0.")
            return
        self.result_data = {
            'code':             self.txt_code.text().strip()
                                or self.db.generate_product_code(),
            'name':             name,
            'category_id':      self.cmb_cat.currentData(),
            'unit':             self.cmb_unit.currentText(),
            'purchase_price':   self.spn_buy.value(),
            'selling_price':    self.spn_sell.value(),
            'supplier_id':      self.cmb_sup.currentData(),
            'initial_quantity': self.spn_qty.value(),
            'min_quantity':     self.spn_min.value(),
            'description':      self.txt_desc.toPlainText().strip(),
        }
        self.accept()

    def commit_image(self, product_code: str):
        """Lưu ảnh vào disk sau khi sản phẩm đã được tạo/cập nhật."""
        self._img_picker.commit_image(product_code)


# ─── Customer Dialog ──────────────────────────────────────────────────────────
class CustomerDialog(_BaseDialog):
    def __init__(self, parent=None, customer=None):
        title = "Sửa khách hàng" if customer else "Thêm khách hàng mới"
        super().__init__(parent, title, 440)
        self.customer = customer
        self._build()

    def _build(self):
        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_name    = QLineEdit(); self.txt_name.setPlaceholderText("Họ và tên *")
        self.txt_phone   = QLineEdit(); self.txt_phone.setPlaceholderText("Số điện thoại")
        self.txt_email   = QLineEdit(); self.txt_email.setPlaceholderText("Email")
        self.txt_address = QLineEdit(); self.txt_address.setPlaceholderText("Địa chỉ")
        self.txt_notes   = QTextEdit(); self.txt_notes.setMaximumHeight(60)

        form.addRow("Tên KH *:", self.txt_name)
        form.addRow("Điện thoại:", self.txt_phone)
        form.addRow("Email:", self.txt_email)
        form.addRow("Địa chỉ:", self.txt_address)
        form.addRow("Ghi chú:", self.txt_notes)

        self._layout.addLayout(form)
        self._layout.addStretch()
        self._layout.addWidget(_separator())
        self._layout.addLayout(self._button_row())

        if self.customer:
            self.txt_name.setText(self.customer['name'])
            self.txt_phone.setText(self.customer['phone'] or "")
            self.txt_email.setText(self.customer['email'] or "")
            self.txt_address.setText(self.customer['address'] or "")
            self.txt_notes.setPlainText(self.customer['notes'] or "")

    def _on_save(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên khách hàng.")
            return
        self.result_data = {
            'name':    name,
            'phone':   self.txt_phone.text().strip(),
            'email':   self.txt_email.text().strip(),
            'address': self.txt_address.text().strip(),
            'notes':   self.txt_notes.toPlainText().strip(),
        }
        self.accept()


# ─── Supplier Dialog ──────────────────────────────────────────────────────────
class SupplierDialog(_BaseDialog):
    def __init__(self, parent=None, supplier=None):
        title = "Sửa nhà cung cấp" if supplier else "Thêm nhà cung cấp mới"
        super().__init__(parent, title, 460)
        self.supplier = supplier
        self._build()

    def _build(self):
        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_name    = QLineEdit(); self.txt_name.setPlaceholderText("Tên công ty / nhà cung cấp *")
        self.txt_contact = QLineEdit(); self.txt_contact.setPlaceholderText("Người liên hệ")
        self.txt_phone   = QLineEdit(); self.txt_phone.setPlaceholderText("Số điện thoại")
        self.txt_email   = QLineEdit()
        self.txt_address = QLineEdit()
        self.txt_tax     = QLineEdit(); self.txt_tax.setPlaceholderText("Mã số thuế")
        self.txt_notes   = QTextEdit(); self.txt_notes.setMaximumHeight(60)

        form.addRow("Tên NCC *:", self.txt_name)
        form.addRow("Người LH:", self.txt_contact)
        form.addRow("Điện thoại:", self.txt_phone)
        form.addRow("Email:", self.txt_email)
        form.addRow("Địa chỉ:", self.txt_address)
        form.addRow("Mã số thuế:", self.txt_tax)
        form.addRow("Ghi chú:", self.txt_notes)

        self._layout.addLayout(form)
        self._layout.addStretch()
        self._layout.addWidget(_separator())
        self._layout.addLayout(self._button_row())

        if self.supplier:
            self.txt_name.setText(self.supplier['name'])
            self.txt_contact.setText(self.supplier['contact_person'] or "")
            self.txt_phone.setText(self.supplier['phone'] or "")
            self.txt_email.setText(self.supplier['email'] or "")
            self.txt_address.setText(self.supplier['address'] or "")
            self.txt_tax.setText(self.supplier['tax_code'] or "")
            self.txt_notes.setPlainText(self.supplier['notes'] or "")

    def _on_save(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên nhà cung cấp.")
            return
        self.result_data = {
            'name':           name,
            'contact_person': self.txt_contact.text().strip(),
            'phone':          self.txt_phone.text().strip(),
            'email':          self.txt_email.text().strip(),
            'address':        self.txt_address.text().strip(),
            'tax_code':       self.txt_tax.text().strip(),
            'notes':          self.txt_notes.toPlainText().strip(),
        }
        self.accept()


# ─── Inventory Adjust Dialog ──────────────────────────────────────────────────
class InventoryAdjustDialog(_BaseDialog):
    def __init__(self, parent=None, product=None, mode="import"):
        titles = {"import": "📦  Nhập kho", "adjust": "⚙️  Điều chỉnh tồn kho"}
        super().__init__(parent, titles.get(mode, "Điều chỉnh"), 400)
        self.product = product
        self.mode = mode
        self._build()

    def _build(self):
        if self.product:
            info = QLabel(
                f"<b>{self.product['name']}</b>  |  Tồn hiện tại: "
                f"<span style='color:#1B6FC8;font-weight:bold;'>"
                f"{self.product['quantity']:,.0f} {self.product['unit']}</span>"
            )
            info.setWordWrap(True)
            self._layout.addWidget(info)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        if self.mode == "import":
            self.spn_qty = QDoubleSpinBox()
            self.spn_qty.setRange(0.01, 999_999)
            self.spn_qty.setSingleStep(1)
            self.spn_qty.setValue(1)
            form.addRow("Số lượng nhập:", self.spn_qty)

            self.spn_price = QDoubleSpinBox()
            self.spn_price.setRange(0, 999_999_999)
            self.spn_price.setSuffix("  ₫")
            self.spn_price.setSingleStep(1000)
            self.spn_price.setGroupSeparatorShown(True)
            if self.product:
                self.spn_price.setValue(self.product['purchase_price'])
            form.addRow("Giá nhập:", self.spn_price)
        else:
            self.spn_qty = QDoubleSpinBox()
            self.spn_qty.setRange(-999_999, 999_999)
            self.spn_qty.setSingleStep(1)
            form.addRow("Thay đổi SL (+ / -):", self.spn_qty)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText("Lý do / ghi chú")
        form.addRow("Ghi chú:", self.txt_notes)

        self._layout.addLayout(form)
        self._layout.addStretch()
        self._layout.addWidget(_separator())
        label = "💾  Nhập kho" if self.mode == "import" else "💾  Cập nhật"
        self._layout.addLayout(self._button_row(label))

    def _on_save(self):
        qty = self.spn_qty.value()
        if qty == 0:
            QMessageBox.warning(self, "Lỗi", "Số lượng phải khác 0.")
            return
        self.result_data = {
            'quantity': qty,
            'price':    self.spn_price.value() if self.mode == "import" else 0,
            'notes':    self.txt_notes.text().strip(),
        }
        self.accept()


# ─── Quantity Input Dialog ────────────────────────────────────────────────────
class QuantityDialog(QDialog):
    def __init__(self, parent=None, product_name="", max_qty=9999, unit="cái"):
        super().__init__(parent)
        self.setWindowTitle("Nhập số lượng")
        self.setModal(True)
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        lbl = QLabel(f"<b>{product_name}</b>")
        lbl.setWordWrap(True)
        layout.addWidget(lbl)

        form = QFormLayout()
        self.spn_qty = QDoubleSpinBox()
        self.spn_qty.setRange(0.01, max_qty)
        self.spn_qty.setSingleStep(1)
        self.spn_qty.setValue(1)
        self.spn_qty.setSuffix(f"  {unit}")
        form.addRow("Số lượng:", self.spn_qty)

        self.spn_price = QDoubleSpinBox()
        self.spn_price.setRange(0, 999_999_999)
        self.spn_price.setSuffix("  ₫")
        self.spn_price.setSingleStep(1000)
        self.spn_price.setGroupSeparatorShown(True)
        form.addRow("Đơn giá:", self.spn_price)

        layout.addLayout(form)

        btns = QHBoxLayout()
        btns.addStretch()
        btn_cancel = QPushButton("Hủy"); btn_cancel.setObjectName("btn_secondary")
        btn_ok     = QPushButton("✅  Thêm vào giỏ"); btn_ok.setObjectName("btn_success")
        btn_cancel.clicked.connect(self.reject)
        btn_ok.clicked.connect(self.accept)
        btns.addWidget(btn_cancel); btns.addWidget(btn_ok)
        layout.addLayout(btns)

    def get_values(self):
        return self.spn_qty.value(), self.spn_price.value()
