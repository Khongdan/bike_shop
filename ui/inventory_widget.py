# ui/inventory_widget.py – Inventory management with import & adjust
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from helpers import format_vnd, format_quantity, format_date
from ui.dialogs import InventoryAdjustDialog


class InventoryWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("🗄️  Quản lý kho hàng")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_import = QPushButton("📥  Nhập kho")
        btn_import.setObjectName("btn_success")
        btn_import.clicked.connect(self._on_import)

        btn_adjust = QPushButton("⚙️  Điều chỉnh")
        btn_adjust.setObjectName("btn_warning")
        btn_adjust.clicked.connect(self._on_adjust)

        hdr.addWidget(btn_import)
        hdr.addWidget(btn_adjust)
        root.addLayout(hdr)

        # Search bar
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm sản phẩm…")
        self.txt_search.textChanged.connect(self.load_data)
        root.addWidget(self.txt_search)

        # Tabs: All inventory + Low stock alert
        self._tabs = QTabWidget()

        # Tab 1: All inventory
        tab_all = QWidget()
        lay_all = QVBoxLayout(tab_all)
        lay_all.setContentsMargins(0, 8, 0, 0)
        self._tbl_all = self._make_table()
        lay_all.addWidget(self._tbl_all)
        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#546E7A;font-size:9pt;")
        lay_all.addWidget(self._lbl_count)
        self._tabs.addTab(tab_all, "📋  Tất cả hàng hóa")

        # Tab 2: Low stock
        tab_low = QWidget()
        lay_low = QVBoxLayout(tab_low)
        lay_low.setContentsMargins(0, 8, 0, 0)
        self._tbl_low = QTableWidget()
        self._tbl_low.setColumnCount(5)
        self._tbl_low.setHorizontalHeaderLabels([
            "Mã SP", "Tên sản phẩm", "Danh mục", "Tồn kho", "Tồn tối thiểu"
        ])
        self._tbl_low.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_low.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_low.setAlternatingRowColors(True)
        self._tbl_low.verticalHeader().setVisible(False)
        h = self._tbl_low.horizontalHeader()
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        lay_low.addWidget(self._tbl_low)
        self._tabs.addTab(tab_low, "⚠️  Hàng sắp hết")

        root.addWidget(self._tabs)

    def _make_table(self):
        tbl = QTableWidget()
        tbl.setColumnCount(8)
        tbl.setHorizontalHeaderLabels([
            "Mã SP", "Tên sản phẩm", "Danh mục",
            "ĐVT", "Giá nhập", "Giá bán", "Tồn kho", "Cập nhật lần cuối"
        ])
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tbl.setAlternatingRowColors(True)
        tbl.verticalHeader().setVisible(False)
        h = tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        return tbl

    def load_data(self):
        search = self.txt_search.text().strip() or None
        rows   = self.db.get_inventory(search=search)
        self._product_rows = list(rows)

        self._tbl_all.setRowCount(len(rows))
        for r, row in enumerate(rows):
            qty     = row['quantity']
            min_qty = row['min_quantity']
            cells = [
                row['code'],
                row['name'],
                row['category_name'] or "",
                row['unit'] or "",
                format_vnd(row['purchase_price']),
                format_vnd(row['selling_price']),
                format_quantity(qty),
                format_date(row['last_updated']) if row['last_updated'] else "",
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (4, 5, 6):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c == 6 and qty <= min_qty:
                    item.setForeground(QColor("#B71C1C"))
                    item.setToolTip(f"⚠️ Tồn tối thiểu: {format_quantity(min_qty)}")
                self._tbl_all.setItem(r, c, item)

        self._lbl_count.setText(f"Tổng {len(rows)} mặt hàng")

        # Low-stock tab
        low_rows = self.db.get_low_stock()
        self._tbl_low.setRowCount(len(low_rows))
        for r, row in enumerate(low_rows):
            cells = [
                row['code'],
                row['name'],
                row['category_name'] or "",
                format_quantity(row['quantity']),
                format_quantity(row['min_quantity']),
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setForeground(QColor("#B71C1C"))
                if c in (3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_low.setItem(r, c, item)

        # Update tab label
        self._tabs.setTabText(1, f"⚠️  Hàng sắp hết ({len(low_rows)})")

    def _selected_product(self):
        """Return the db row for the currently selected product."""
        row_idx = self._tbl_all.currentRow()
        if row_idx < 0 or row_idx >= len(self._product_rows):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn một sản phẩm.")
            return None
        return self._product_rows[row_idx]

    def _on_import(self):
        product = self._selected_product()
        if not product:
            return
        dlg = InventoryAdjustDialog(self, product=product, mode="import")
        if dlg.exec() == InventoryAdjustDialog.DialogCode.Accepted:
            d = dlg.result_data
            self.db.adjust_inventory(
                product['id'], d['quantity'], 'import',
                notes=d['notes'], price=d['price']
            )
            QMessageBox.information(self, "Thành công",
                f"Đã nhập {format_quantity(d['quantity'])} {product['unit']} vào kho.")
            self.load_data()

    def _on_adjust(self):
        product = self._selected_product()
        if not product:
            return
        dlg = InventoryAdjustDialog(self, product=product, mode="adjust")
        if dlg.exec() == InventoryAdjustDialog.DialogCode.Accepted:
            d = dlg.result_data
            self.db.adjust_inventory(
                product['id'], d['quantity'], 'adjust', notes=d['notes']
            )
            QMessageBox.information(self, "Thành công", "Đã điều chỉnh tồn kho.")
            self.load_data()
