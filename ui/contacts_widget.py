# ui/contacts_widget.py – Customer & Supplier management
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QTabWidget
)
from PyQt6.QtCore import Qt
from helpers import format_vnd, format_date
from ui.dialogs import CustomerDialog, SupplierDialog


# ─── Customer Widget ──────────────────────────────────────────────────────────
class CustomersWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._rows = []
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("👥  Quản lý khách hàng")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_add = QPushButton("➕  Thêm khách hàng")
        btn_add.setObjectName("btn_success")
        btn_add.clicked.connect(self._on_add)
        hdr.addWidget(btn_add)
        root.addLayout(hdr)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm theo tên, điện thoại hoặc mã KH…")
        self.txt_search.textChanged.connect(self.load_data)
        root.addWidget(self.txt_search)

        self._tbl = QTableWidget()
        self._tbl.setColumnCount(7)
        self._tbl.setHorizontalHeaderLabels([
            "Mã KH", "Tên khách hàng", "Điện thoại",
            "Email", "Địa chỉ", "Tổng mua hàng", "Thao tác"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(6, 150)
        root.addWidget(self._tbl)

        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#546E7A;font-size:9pt;")
        root.addWidget(self._lbl_count)

    def load_data(self):
        search = self.txt_search.text().strip() or None
        self._rows = list(self.db.get_customers(search=search))
        self._tbl.setRowCount(len(self._rows))
        for r, row in enumerate(self._rows):
            cells = [
                row['code'] or "",
                row['name'],
                row['phone'] or "",
                row['email'] or "",
                row['address'] or "",
                format_vnd(row['total_purchases']),
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 5:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl.setItem(r, c, item)

            # Action buttons
            btn_edit = QPushButton("✏️ Sửa")
            btn_edit.setObjectName("btn_small")
            btn_del  = QPushButton("🗑️ Xóa")
            btn_del.setObjectName("btn_small")
            btn_del.setStyleSheet("QPushButton{background:#B71C1C;color:white;"
                                  "border-radius:4px;padding:3px 8px;font-size:9pt;}"
                                  "QPushButton:hover{background:#C62828;}")
            btn_edit.clicked.connect(lambda _, cid=row['id']: self._on_edit(cid))
            btn_del.clicked.connect(lambda _, cid=row['id'], nm=row['name']: self._on_delete(cid, nm))

            cell_w = QWidget()
            cl = QHBoxLayout(cell_w)
            cl.setContentsMargins(4, 2, 4, 2)
            cl.setSpacing(4)
            cl.addWidget(btn_edit)
            cl.addWidget(btn_del)
            self._tbl.setCellWidget(r, 6, cell_w)

        self._lbl_count.setText(f"Tổng {len(self._rows)} khách hàng")

    def _on_add(self):
        dlg = CustomerDialog(self)
        if dlg.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                self.db.add_customer(dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_edit(self, cid):
        customer = next((r for r in self._rows if r['id'] == cid), None)
        if not customer:
            return
        dlg = CustomerDialog(self, customer=customer)
        if dlg.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                self.db.update_customer(cid, dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_delete(self, cid, name):
        reply = QMessageBox.question(
            self, "Xác nhận", f"Xóa khách hàng '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_customer(cid)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))


# ─── Supplier Widget ──────────────────────────────────────────────────────────
class SuppliersWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._rows = []
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("🏭  Quản lý nhà cung cấp")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_add = QPushButton("➕  Thêm nhà cung cấp")
        btn_add.setObjectName("btn_success")
        btn_add.clicked.connect(self._on_add)
        hdr.addWidget(btn_add)
        root.addLayout(hdr)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm theo tên hoặc điện thoại…")
        self.txt_search.textChanged.connect(self.load_data)
        root.addWidget(self.txt_search)

        self._tbl = QTableWidget()
        self._tbl.setColumnCount(7)
        self._tbl.setHorizontalHeaderLabels([
            "Tên nhà cung cấp", "Người LH", "Điện thoại",
            "Email", "Địa chỉ", "Mã số thuế", "Thao tác"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(6, 150)
        root.addWidget(self._tbl)

        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#546E7A;font-size:9pt;")
        root.addWidget(self._lbl_count)

    def load_data(self):
        search = self.txt_search.text().strip() or None
        self._rows = list(self.db.get_suppliers(search=search))
        self._tbl.setRowCount(len(self._rows))
        for r, row in enumerate(self._rows):
            cells = [
                row['name'],
                row['contact_person'] or "",
                row['phone'] or "",
                row['email'] or "",
                row['address'] or "",
                row['tax_code'] or "",
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self._tbl.setItem(r, c, item)

            btn_edit = QPushButton("✏️ Sửa")
            btn_edit.setObjectName("btn_small")
            btn_del  = QPushButton("🗑️ Xóa")
            btn_del.setObjectName("btn_small")
            btn_del.setStyleSheet("QPushButton{background:#B71C1C;color:white;"
                                  "border-radius:4px;padding:3px 8px;font-size:9pt;}"
                                  "QPushButton:hover{background:#C62828;}")
            btn_edit.clicked.connect(lambda _, sid=row['id']: self._on_edit(sid))
            btn_del.clicked.connect(lambda _, sid=row['id'], nm=row['name']: self._on_delete(sid, nm))

            cell_w = QWidget()
            cl = QHBoxLayout(cell_w)
            cl.setContentsMargins(4, 2, 4, 2)
            cl.setSpacing(4)
            cl.addWidget(btn_edit)
            cl.addWidget(btn_del)
            self._tbl.setCellWidget(r, 6, cell_w)

        self._lbl_count.setText(f"Tổng {len(self._rows)} nhà cung cấp")

    def _on_add(self):
        dlg = SupplierDialog(self)
        if dlg.exec() == SupplierDialog.DialogCode.Accepted:
            try:
                self.db.add_supplier(dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_edit(self, sid):
        supplier = next((r for r in self._rows if r['id'] == sid), None)
        if not supplier:
            return
        dlg = SupplierDialog(self, supplier=supplier)
        if dlg.exec() == SupplierDialog.DialogCode.Accepted:
            try:
                self.db.update_supplier(sid, dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_delete(self, sid, name):
        reply = QMessageBox.question(
            self, "Xác nhận", f"Xóa nhà cung cấp '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_supplier(sid)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))
