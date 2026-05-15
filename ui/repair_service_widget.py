# ui/repair_service_widget.py – Manage repair service catalog
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDoubleSpinBox,
    QSpinBox, QTextEdit, QDialog, QFrame
)
from PyQt6.QtCore import Qt
from helpers import format_vnd


VEHICLE_LABELS = {
    "bicycle":   "🚲 Xe đạp",
    "motorbike": "🛵 Xe máy",
    "both":      "🚲🛵 Cả hai",
}
VEHICLE_VALUES = ["both", "bicycle", "motorbike"]


# ─── Service Dialog ───────────────────────────────────────────────────────────
class RepairServiceDialog(QDialog):
    def __init__(self, db, parent=None, service=None):
        super().__init__(parent)
        self.db      = db
        self.service = service
        self.setWindowTitle("Sửa dịch vụ" if service else "Thêm dịch vụ sửa chữa")
        self.setMinimumWidth(440)
        self.setModal(True)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        heading = QLabel(self.windowTitle())
        heading.setStyleSheet("font-size:13pt;font-weight:bold;color:#0F2D57;")
        layout.addWidget(heading)

        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color:#DDE1E7;"); layout.addWidget(line)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText("Tự động tạo nếu để trống")
        form.addRow("Mã dịch vụ:", self.txt_code)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Tên dịch vụ *")
        form.addRow("Tên dịch vụ *:", self.txt_name)

        self.cmb_vehicle = QComboBox()
        for val in VEHICLE_VALUES:
            self.cmb_vehicle.addItem(VEHICLE_LABELS[val], val)
        form.addRow("Loại xe:", self.cmb_vehicle)

        self.spn_price = QDoubleSpinBox()
        self.spn_price.setRange(0, 99_999_999)
        self.spn_price.setSuffix("  ₫")
        self.spn_price.setSingleStep(5_000)
        self.spn_price.setGroupSeparatorShown(True)
        form.addRow("Giá mặc định:", self.spn_price)

        self.spn_duration = QSpinBox()
        self.spn_duration.setRange(5, 480)
        self.spn_duration.setSuffix(" phút")
        self.spn_duration.setSingleStep(5)
        self.spn_duration.setValue(30)
        form.addRow("Thời gian ước tính:", self.spn_duration)

        self.txt_desc = QTextEdit()
        self.txt_desc.setMaximumHeight(65)
        self.txt_desc.setPlaceholderText("Mô tả chi tiết (tuỳ chọn)")
        form.addRow("Mô tả:", self.txt_desc)

        layout.addLayout(form)
        layout.addStretch()

        line2 = QFrame(); line2.setFrameShape(QFrame.Shape.HLine)
        line2.setStyleSheet("color:#DDE1E7;"); layout.addWidget(line2)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾  Lưu")
        btn_save.setObjectName("btn_success")
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

        # Pre-fill
        if self.service:
            self.txt_code.setText(self.service['code'])
            self.txt_name.setText(self.service['name'])
            idx = VEHICLE_VALUES.index(self.service['vehicle_type']) \
                  if self.service['vehicle_type'] in VEHICLE_VALUES else 0
            self.cmb_vehicle.setCurrentIndex(idx)
            self.spn_price.setValue(self.service['default_price'])
            self.spn_duration.setValue(self.service['duration_minutes'])
            self.txt_desc.setPlainText(self.service['description'] or "")
        else:
            self.txt_code.setText(self.db.generate_service_code())

    def _on_save(self):
        name = self.txt_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên dịch vụ.")
            return
        self.result_data = {
            'code':             self.txt_code.text().strip() or self.db.generate_service_code(),
            'name':             name,
            'vehicle_type':     self.cmb_vehicle.currentData(),
            'default_price':    self.spn_price.value(),
            'duration_minutes': self.spn_duration.value(),
            'description':      self.txt_desc.toPlainText().strip(),
        }
        self.accept()


# ─── Main Widget ──────────────────────────────────────────────────────────────
class RepairServiceWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db   = db
        self._rows = []
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("🔧  Danh mục dịch vụ sửa chữa")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_add = QPushButton("➕  Thêm dịch vụ")
        btn_add.setObjectName("btn_success")
        btn_add.clicked.connect(self._on_add)
        hdr.addWidget(btn_add)
        root.addLayout(hdr)

        # Filters
        fbar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm theo tên hoặc mã dịch vụ…")
        self.txt_search.textChanged.connect(self.load_data)

        self.cmb_vehicle = QComboBox()
        self.cmb_vehicle.setMinimumWidth(150)
        self.cmb_vehicle.addItem("🚲🛵 Tất cả loại xe", "all")
        for val in VEHICLE_VALUES:
            self.cmb_vehicle.addItem(VEHICLE_LABELS[val], val)
        self.cmb_vehicle.currentIndexChanged.connect(self.load_data)

        fbar.addWidget(QLabel("Loại xe:"))
        fbar.addWidget(self.cmb_vehicle)
        fbar.addSpacing(8)
        fbar.addWidget(self.txt_search, 1)
        root.addLayout(fbar)

        # Table
        self._tbl = QTableWidget()
        self._tbl.setColumnCount(7)
        self._tbl.setHorizontalHeaderLabels([
            "Mã DV", "Tên dịch vụ", "Loại xe",
            "Giá mặc định", "Thời gian", "Mô tả", "Thao tác"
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
        search   = self.txt_search.text().strip() or None
        vtype    = self.cmb_vehicle.currentData()
        self._rows = list(self.db.get_repair_services(
            search=search,
            vehicle_type=None if vtype == "all" else vtype
        ))
        self._tbl.setRowCount(len(self._rows))

        for r, row in enumerate(self._rows):
            dur_txt = f"{row['duration_minutes']} phút"
            cells = [
                row['code'],
                row['name'],
                VEHICLE_LABELS.get(row['vehicle_type'], row['vehicle_type']),
                format_vnd(row['default_price']),
                dur_txt,
                row['description'] or "",
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 3:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl.setItem(r, c, item)

            # Action buttons
            btn_edit = QPushButton("✏️ Sửa")
            btn_edit.setObjectName("btn_small")
            btn_del  = QPushButton("🗑️ Ẩn")
            btn_del.setObjectName("btn_small")
            btn_del.setStyleSheet(
                "QPushButton{background:#B71C1C;color:white;border-radius:4px;"
                "padding:3px 8px;font-size:9pt;}"
                "QPushButton:hover{background:#C62828;}")
            btn_edit.clicked.connect(lambda _, sid=row['id']: self._on_edit(sid))
            btn_del.clicked.connect(
                lambda _, sid=row['id'], nm=row['name']: self._on_delete(sid, nm))

            cell_w = QWidget()
            cl = QHBoxLayout(cell_w)
            cl.setContentsMargins(4, 2, 4, 2); cl.setSpacing(4)
            cl.addWidget(btn_edit); cl.addWidget(btn_del)
            self._tbl.setCellWidget(r, 6, cell_w)

        self._lbl_count.setText(f"Tổng {len(self._rows)} dịch vụ")

    def _on_add(self):
        dlg = RepairServiceDialog(self.db, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.add_repair_service(dlg.result_data)
                QMessageBox.information(self, "Thành công", "Đã thêm dịch vụ mới.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_edit(self, sid):
        svc = next((r for r in self._rows if r['id'] == sid), None)
        if not svc:
            return
        dlg = RepairServiceDialog(self.db, self, service=svc)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.update_repair_service(sid, dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_delete(self, sid, name):
        reply = QMessageBox.question(
            self, "Ẩn dịch vụ",
            f"Ẩn dịch vụ '{name}' khỏi danh mục?\n"
            "(Dữ liệu lịch sử phiếu sửa vẫn được giữ lại)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.deactivate_repair_service(sid)
            self.load_data()
