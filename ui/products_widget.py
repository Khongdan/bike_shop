# ui/products_widget.py – Product management (CRUD)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QColor, QPixmap
from helpers import format_vnd, format_quantity
from ui.dialogs import ProductDialog


class ProductsWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # ── Title & toolbar ─────────────────────────────────────
        hdr = QHBoxLayout()
        title = QLabel("📦  Quản lý sản phẩm")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_add = QPushButton("➕  Thêm sản phẩm")
        btn_add.setObjectName("btn_success")
        btn_add.clicked.connect(self._on_add)
        hdr.addWidget(btn_add)
        root.addLayout(hdr)

        # ── Filter bar ───────────────────────────────────────────
        fbar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm theo tên hoặc mã sản phẩm…")
        self.txt_search.textChanged.connect(self.load_data)

        self.cmb_cat = QComboBox()
        self.cmb_cat.setMinimumWidth(170)
        self.cmb_cat.addItem("Tất cả danh mục", None)
        for row in self.db.get_categories():
            self.cmb_cat.addItem(row['name'], row['id'])
        self.cmb_cat.currentIndexChanged.connect(self.load_data)

        fbar.addWidget(QLabel("Danh mục:"))
        fbar.addWidget(self.cmb_cat)
        fbar.addSpacing(8)
        fbar.addWidget(self.txt_search, 1)
        root.addLayout(fbar)

        # ── Table ────────────────────────────────────────────────
        self._tbl = QTableWidget()
        self._tbl.setColumnCount(10)
        self._tbl.setHorizontalHeaderLabels([
            "Ảnh", "Mã SP", "Tên sản phẩm", "Danh mục",
            "ĐVT", "Giá nhập", "Giá bán",
            "Tồn kho", "Tồn tối thiểu", "Thao tác"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        self._tbl.setShowGrid(True)
        self._tbl.setIconSize(QSize(56, 56))
        self._tbl.verticalHeader().setDefaultSectionSize(64)

        hdr = self._tbl.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(0, 70)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(9, 160)

        root.addWidget(self._tbl)

        # ── Footer count ─────────────────────────────────────────
        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#546E7A; font-size:9pt;")
        root.addWidget(self._lbl_count)

    # ── Data loading ─────────────────────────────────────────────
    def load_data(self):
        search = self.txt_search.text().strip() or None
        cat_id = self.cmb_cat.currentData()
        rows   = self.db.get_products(search=search, category_id=cat_id)

        self._tbl.setRowCount(len(rows))
        self._product_ids = []

        for r, row in enumerate(rows):
            self._product_ids.append(row['id'])
            qty     = row['stock_quantity']
            min_qty = row['min_quantity']

            # Cột 0: Thumbnail ảnh sản phẩm
            from image_engine import load_thumbnail_pixmap
            lbl_img = QLabel()
            lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            px = load_thumbnail_pixmap(row['code'], (58, 58))
            lbl_img.setPixmap(px)
            lbl_img.setToolTip("Nhấp đúp để xem ảnh lớn")
            self._tbl.setCellWidget(r, 0, lbl_img)

            cells = [
                row['code'],
                row['name'],
                row['category_name'] or "",
                row['unit'] or "",
                format_vnd(row['purchase_price']),
                format_vnd(row['selling_price']),
                format_quantity(qty),
                format_quantity(min_qty),
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                if c in (4, 5, 6, 7):
                    item.setTextAlignment(align)
                if c == 6 and qty <= min_qty:
                    item.setForeground(QColor("#B71C1C"))
                self._tbl.setItem(r, c + 1, item)   # +1 vì cột 0 là ảnh

            # Nút thao tác ở cột 9
            btn_edit = QPushButton("✏️ Sửa")
            btn_edit.setObjectName("btn_small")
            btn_del  = QPushButton("🗑️ Xóa")
            btn_del.setObjectName("btn_small")
            btn_del.setStyleSheet(
                "QPushButton{background-color:#C0392B;color:white;"
                "border-radius:4px;padding:3px 8px;font-size:9pt;border:none;}"
                "QPushButton:hover{background-color:#D44232;}")

            btn_edit.clicked.connect(lambda _, rid=row['id']: self._on_edit(rid))
            btn_del.clicked.connect(
                lambda _, rid=row['id'], nm=row['name']: self._on_delete(rid, nm))

            cell_w = QWidget()
            cell_l = QHBoxLayout(cell_w)
            cell_l.setContentsMargins(4, 2, 4, 2)
            cell_l.setSpacing(4)
            cell_l.addWidget(btn_edit)
            cell_l.addWidget(btn_del)
            self._tbl.setCellWidget(r, 9, cell_w)

        self._lbl_count.setText(f"Hiển thị {len(rows)} sản phẩm")

    # ── Actions ──────────────────────────────────────────────────
    def _on_add(self):
        dlg = ProductDialog(self.db, self)
        if dlg.exec() == ProductDialog.DialogCode.Accepted:
            try:
                pid = self.db.add_product(dlg.result_data)
                # Lưu ảnh sau khi sản phẩm đã được tạo thành công
                dlg.commit_image(dlg.result_data['code'])
                QMessageBox.information(self, "Thành công", "Đã thêm sản phẩm mới.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể thêm sản phẩm:\n{e}")

    def _on_edit(self, product_id):
        product = self.db.get_product(product_id)
        dlg = ProductDialog(self.db, self, product=product)
        if dlg.exec() == ProductDialog.DialogCode.Accepted:
            try:
                self.db.update_product(product_id, dlg.result_data)
                # Lưu ảnh nếu có thay đổi
                dlg.commit_image(dlg.result_data['code'])
                QMessageBox.information(self, "Thành công", "Đã cập nhật sản phẩm.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể cập nhật:\n{e}")

    def _on_delete(self, product_id, name):
        reply = QMessageBox.question(
            self, "Xác nhận xóa",
            f"Ẩn sản phẩm '{name}' khỏi danh sách?\n"
            "(Dữ liệu lịch sử vẫn được giữ lại)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.deactivate_product(product_id)
            self.load_data()
