# ui/repair_widget.py – Repair order management (main list + status control)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDialog,
    QGroupBox, QFormLayout, QDoubleSpinBox, QFrame, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from helpers import format_vnd, format_date, format_quantity
from ui.repair_order_dialog import RepairOrderDialog

# Status display config: (label, bg_color, text_color)
STATUS_DISPLAY = {
    "received":      ("📥 Tiếp nhận",    "#E3F2FD", "#0D47A1"),
    "diagnosing":    ("🔍 Chẩn đoán",    "#FFF8E1", "#F57F17"),
    "repairing":     ("🔧 Đang sửa",     "#E8F5E9", "#1B5E20"),
    "waiting_parts": ("⏳ Chờ linh kiện","#FCE4EC", "#880E4F"),
    "completed":     ("✅ Hoàn thành",   "#E8F5E9", "#2E7D32"),
    "delivered":     ("🚲 Đã bàn giao",  "#F3E5F5", "#4A148C"),
    "cancelled":     ("❌ Đã hủy",       "#ECEFF1", "#546E7A"),
}
STATUS_ORDER = list(STATUS_DISPLAY.keys())

PAYMENT_MAP = {
    "Tiền mặt": "cash", "Chuyển khoản": "bank_transfer", "Thẻ": "card"
}


class RepairWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db    = db
        self._rows = []
        self._build()
        self.load_data()

    # ─── BUILD ───────────────────────────────────────────────────
    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("🔧  Quản lý sửa chữa")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_new = QPushButton("➕  Tạo phiếu sửa chữa")
        btn_new.setObjectName("btn_success")
        btn_new.clicked.connect(self._on_new)
        hdr.addWidget(btn_new)
        root.addLayout(hdr)

        # Filter bar
        fbar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm số phiếu, tên khách, SĐT, mô tả xe…")
        self.txt_search.textChanged.connect(self.load_data)

        self.cmb_status = QComboBox()
        self.cmb_status.setMinimumWidth(180)
        self.cmb_status.addItem("Tất cả trạng thái", "all")
        self.cmb_status.addItem("⚡ Đang xử lý", "_active")
        for key, (label, *_) in STATUS_DISPLAY.items():
            self.cmb_status.addItem(label, key)
        self.cmb_status.currentIndexChanged.connect(self.load_data)

        fbar.addWidget(QLabel("Trạng thái:"))
        fbar.addWidget(self.cmb_status)
        fbar.addSpacing(8)
        fbar.addWidget(self.txt_search, 1)
        root.addLayout(fbar)

        # Table
        self._tbl = QTableWidget()
        self._tbl.setColumnCount(10)
        self._tbl.setHorizontalHeaderLabels([
            "Số phiếu", "Khách hàng", "SĐT",
            "Loại xe", "Mô tả xe",
            "Tổng tiền", "Đã trả", "Trạng thái",
            "Ngày tiếp nhận", "Thao tác"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        self._tbl.setWordWrap(False)

        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(9, 230)
        root.addWidget(self._tbl)

        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#546E7A;font-size:9pt;")
        root.addWidget(self._lbl_count)

    # ─── DATA ────────────────────────────────────────────────────
    def load_data(self):
        search     = self.txt_search.text().strip() or None
        status_val = self.cmb_status.currentData()

        if status_val == "_active":
            # Special: show all non-terminal statuses
            all_rows = self.db.get_repair_orders(search=search)
            active_statuses = {"received", "diagnosing", "repairing", "waiting_parts", "completed"}
            self._rows = [r for r in all_rows if r['status'] in active_statuses]
        else:
            status = None if status_val == "all" else status_val
            self._rows = list(self.db.get_repair_orders(search=search, status=status))

        self._tbl.setRowCount(len(self._rows))

        VEHICLE_LABELS = {"bicycle": "🚲 Xe đạp", "motorbike": "🛵 Xe máy"}

        for r, row in enumerate(self._rows):
            status      = row['status']
            label, bg, fg = STATUS_DISPLAY.get(status, (status, "#FFFFFF", "#000000"))
            paid        = row['paid_amount'] or 0
            total       = row['total_amount'] or 0

            cells = [
                (row['order_number'],                           "#1A1A2E"),
                (row['cust_name']   or row['customer_name'] or "", "#1A1A2E"),
                (row['cust_phone']  or row['customer_phone'] or "","#546E7A"),
                (VEHICLE_LABELS.get(row['vehicle_type'], ""),   "#1A1A2E"),
                (row['vehicle_desc'] or "",                     "#546E7A"),
                (format_vnd(total),                             "#0D47A1"),
                (format_vnd(paid),                              "#2E7D32" if paid >= total else "#B71C1C"),
                (label,                                         fg),
                (format_date(row['received_date']),             "#546E7A"),
            ]

            for c, (text, color) in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setForeground(QColor(color))
                if c in (5, 6):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c == 7:
                    item.setBackground(QColor(bg))
                    item.setForeground(QColor(fg))
                self._tbl.setItem(r, c, item)

            # Action buttons
            cell_w = QWidget()
            cl = QHBoxLayout(cell_w)
            cl.setContentsMargins(3, 2, 3, 2)
            cl.setSpacing(3)

            btn_view   = self._small_btn("🔍", "#1565C0", row['id'], self._on_view)
            btn_status = self._small_btn("🔄", "#E65100", row['id'], self._on_change_status)
            btn_pay    = self._small_btn("💰", "#2E7D32", row['id'], self._on_payment)
            btn_edit   = self._small_btn("✏️", "#546E7A", row['id'], self._on_edit)
            btn_cancel = self._small_btn("❌", "#B71C1C", row['id'], self._on_cancel)

            for btn in (btn_view, btn_status, btn_pay, btn_edit, btn_cancel):
                cl.addWidget(btn)

            if status in ("delivered", "cancelled"):
                btn_status.setEnabled(False)
                btn_pay.setEnabled(False)
                btn_edit.setEnabled(False)
                btn_cancel.setEnabled(False)

            self._tbl.setCellWidget(r, 9, cell_w)

        active = sum(1 for r in self._rows
                     if r['status'] not in ('delivered', 'cancelled'))
        self._lbl_count.setText(
            f"Tổng {len(self._rows)} phiếu  |  Đang xử lý: {active}")

    def _small_btn(self, icon, color, row_id, handler):
        btn = QPushButton(icon)
        btn.setFixedSize(34, 26)
        btn.setToolTip({"🔍": "Xem chi tiết", "🔄": "Đổi trạng thái",
                        "💰": "Thanh toán", "✏️": "Chỉnh sửa",
                        "❌": "Hủy phiếu"}.get(icon, ""))
        btn.setStyleSheet(
            f"QPushButton{{background:{color};color:white;border-radius:4px;"
            f"font-size:12pt;border:none;}}"
            f"QPushButton:hover{{opacity:0.85;}}"
            f"QPushButton:disabled{{background:#B0BEC5;}}")
        btn.clicked.connect(lambda _, rid=row_id: handler(rid))
        return btn

    def _get_row(self, order_id):
        return next((r for r in self._rows if r['id'] == order_id), None)

    # ─── ACTIONS ─────────────────────────────────────────────────
    def _on_new(self):
        dlg = RepairOrderDialog(self.db, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.create_repair_order(
                    dlg.result_data, dlg.result_services, dlg.result_parts)
                QMessageBox.information(
                    self, "Thành công",
                    f"✅  Đã tạo phiếu {dlg.result_data['order_number']}")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể tạo phiếu:\n{e}")

    def _on_edit(self, order_id):
        order, svcs, parts = self.db.get_repair_order(order_id)
        if not order:
            return
        dlg = RepairOrderDialog(
            self.db, self,
            order=order, order_services=svcs, order_parts=parts)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.update_repair_order(
                    order_id, dlg.result_data,
                    dlg.result_services, dlg.result_parts)
                QMessageBox.information(self, "Thành công", "Đã cập nhật phiếu sửa chữa.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể cập nhật:\n{e}")

    def _on_change_status(self, order_id):
        row = self._get_row(order_id)
        if not row:
            return
        current = row['status']
        dlg = StatusChangeDialog(self, current_status=current)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.db.update_repair_status(order_id, dlg.chosen_status)
            self.load_data()

    def _on_payment(self, order_id):
        order, _, _ = self.db.get_repair_order(order_id)
        if not order:
            return
        dlg = PaymentDialog(self, order=order)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.db.update_repair_payment(
                order_id, dlg.paid_amount, dlg.payment_method)
            # Auto-mark delivered if fully paid
            if dlg.paid_amount >= (order['total_amount'] or 0):
                self.db.update_repair_status(order_id, "delivered")
            self.load_data()

    def _on_view(self, order_id):
        order, svcs, parts = self.db.get_repair_order(order_id)
        if not order:
            return
        dlg = RepairDetailDialog(self, order, svcs, parts)
        dlg.exec()

    def _on_cancel(self, order_id):
        row = self._get_row(order_id)
        if not row:
            return
        reply = QMessageBox.question(
            self, "Hủy phiếu sửa chữa",
            f"Hủy phiếu '{row['order_number']}'?\n"
            "Linh kiện đã xuất kho sẽ được hoàn lại tồn kho.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.cancel_repair_order(order_id)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))


# ─── Status Change Dialog ─────────────────────────────────────────────────────
class StatusChangeDialog(QDialog):
    def __init__(self, parent, current_status):
        super().__init__(parent)
        self.setWindowTitle("Cập nhật trạng thái phiếu")
        self.setModal(True)
        self.setMinimumWidth(340)
        self.chosen_status = current_status

        TRANSITIONS = {
            "received":      ["diagnosing", "repairing", "cancelled"],
            "diagnosing":    ["repairing", "waiting_parts", "cancelled"],
            "repairing":     ["waiting_parts", "completed", "cancelled"],
            "waiting_parts": ["repairing", "completed", "cancelled"],
            "completed":     ["delivered"],
        }
        allowed = TRANSITIONS.get(current_status, [])

        layout = QVBoxLayout(self)
        cur_label, cur_bg, cur_fg = STATUS_DISPLAY.get(
            current_status, (current_status, "#FFF", "#000"))
        info = QLabel(f"Trạng thái hiện tại:  <b>{cur_label}</b>")
        info.setStyleSheet(f"background:{cur_bg};color:{cur_fg};"
                           "padding:8px;border-radius:5px;")
        layout.addWidget(info)

        layout.addWidget(QLabel("Chuyển sang trạng thái:"))
        self.cmb = QComboBox()
        for key in allowed:
            lbl = STATUS_DISPLAY[key][0]
            self.cmb.addItem(lbl, key)
        layout.addWidget(self.cmb)

        if not allowed:
            self.cmb.setEnabled(False)
            layout.addWidget(QLabel("Không có trạng thái tiếp theo khả dụng."))

        row = QHBoxLayout(); row.addStretch()
        btn_cancel = QPushButton("Hủy"); btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("✅  Cập nhật"); btn_ok.setObjectName("btn_success")
        btn_ok.clicked.connect(self._save)
        if not allowed:
            btn_ok.setEnabled(False)
        row.addWidget(btn_cancel); row.addWidget(btn_ok)
        layout.addLayout(row)

    def _save(self):
        self.chosen_status = self.cmb.currentData()
        self.accept()


# ─── Payment Dialog ───────────────────────────────────────────────────────────
class PaymentDialog(QDialog):
    def __init__(self, parent, order):
        super().__init__(parent)
        self.setWindowTitle("Thanh toán phiếu sửa chữa")
        self.setModal(True)
        self.setMinimumWidth(380)
        self.paid_amount    = 0
        self.payment_method = "cash"

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        heading = QLabel("💰  Thanh toán phiếu sửa chữa")
        heading.setStyleSheet("font-size:12pt;font-weight:bold;color:#0F2D57;")
        layout.addWidget(heading)

        f = QFrame(); f.setFrameShape(QFrame.Shape.HLine)
        f.setStyleSheet("color:#DDE1E7;"); layout.addWidget(f)

        total   = order['total_amount']  or 0
        deposit = order['deposit_amount'] or 0
        paid    = order['paid_amount']   or 0
        remaining = max(0, total - paid)

        info_txt = (
            f"<table style='width:100%;font-size:10pt;'>"
            f"<tr><td>Số phiếu:</td><td align='right'><b>{order['order_number']}</b></td></tr>"
            f"<tr><td>Khách hàng:</td><td align='right'>{order['cust_name'] or order['customer_name'] or ''}</td></tr>"
            f"<tr><td>Tổng tiền:</td><td align='right'><b>{format_vnd(total)}</b></td></tr>"
            f"<tr><td>Đặt cọc:</td><td align='right'>{format_vnd(deposit)}</td></tr>"
            f"<tr><td>Đã thanh toán:</td><td align='right'>{format_vnd(paid)}</td></tr>"
            f"<tr><td><b>Còn lại:</b></td>"
            f"<td align='right'><b style='color:#B71C1C;'>{format_vnd(remaining)}</b></td></tr>"
            f"</table>"
        )
        lbl_info = QLabel(info_txt)
        lbl_info.setStyleSheet("background:#F5F5F5;padding:10px;border-radius:5px;")
        layout.addWidget(lbl_info)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.spn_paid = QDoubleSpinBox()
        self.spn_paid.setRange(0, 99_999_999)
        self.spn_paid.setSuffix("  ₫")
        self.spn_paid.setSingleStep(10_000)
        self.spn_paid.setGroupSeparatorShown(True)
        self.spn_paid.setValue(remaining)
        form.addRow("Số tiền nhận:", self.spn_paid)

        self.cmb_method = QComboBox()
        self.cmb_method.addItems(["Tiền mặt", "Chuyển khoản", "Thẻ"])
        form.addRow("Hình thức TT:", self.cmb_method)
        layout.addLayout(form)

        f2 = QFrame(); f2.setFrameShape(QFrame.Shape.HLine)
        f2.setStyleSheet("color:#DDE1E7;"); layout.addWidget(f2)

        btn_row = QHBoxLayout(); btn_row.addStretch()
        btn_cancel = QPushButton("Hủy"); btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("💾  Xác nhận thanh toán")
        btn_ok.setObjectName("btn_success")
        btn_ok.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel); btn_row.addWidget(btn_ok)
        layout.addLayout(btn_row)

    def _save(self):
        pm_map = {"Tiền mặt": "cash", "Chuyển khoản": "bank_transfer", "Thẻ": "card"}
        self.paid_amount    = self.spn_paid.value()
        self.payment_method = pm_map.get(self.cmb_method.currentText(), "cash")
        self.accept()


# ─── Detail View Dialog ───────────────────────────────────────────────────────
class RepairDetailDialog(QDialog):
    def __init__(self, parent, order, services, parts):
        super().__init__(parent)
        self.setWindowTitle(f"Chi tiết phiếu — {order['order_number']}")
        self.setMinimumSize(560, 560)
        self.setModal(True)

        layout = QVBoxLayout(self)
        VEHICLE_LABELS = {"bicycle": "🚲 Xe đạp", "motorbike": "🛵 Xe máy"}
        status_label = STATUS_DISPLAY.get(order['status'], (order['status'], "#FFF", "#000"))[0]

        # Header
        info = (
            f"<table style='width:100%;font-size:10pt;'>"
            f"<tr><td><b>Số phiếu:</b></td><td>{order['order_number']}</td>"
            f"<td><b>Trạng thái:</b></td><td>{status_label}</td></tr>"
            f"<tr><td><b>Khách hàng:</b></td>"
            f"<td>{order['cust_name'] or order['customer_name'] or ''}</td>"
            f"<td><b>SĐT:</b></td>"
            f"<td>{order['cust_phone'] or order['customer_phone'] or ''}</td></tr>"
            f"<tr><td><b>Loại xe:</b></td>"
            f"<td>{VEHICLE_LABELS.get(order['vehicle_type'], '')}</td>"
            f"<td><b>Màu:</b></td><td>{order['vehicle_color'] or ''}</td></tr>"
            f"<tr><td><b>Mô tả xe:</b></td><td colspan='3'>{order['vehicle_desc'] or ''}</td></tr>"
            f"<tr><td><b>Triệu chứng:</b></td><td colspan='3'>{order['issue_desc'] or ''}</td></tr>"
            f"<tr><td><b>KTV phụ trách:</b></td><td>{order['technician'] or ''}</td>"
            f"<td><b>Tiếp nhận:</b></td><td>{format_date(order['received_date'])}</td></tr>"
            f"</table>"
        )
        lbl_info = QLabel(info)
        lbl_info.setStyleSheet("background:#EEF2F7;padding:10px;border-radius:5px;")
        lbl_info.setWordWrap(True)
        layout.addWidget(lbl_info)

        # Services
        lbl_svc = QLabel("🔧  Dịch vụ sửa chữa")
        lbl_svc.setStyleSheet("font-weight:bold;color:#0F2D57;margin-top:6px;")
        layout.addWidget(lbl_svc)
        tbl_svc = QTableWidget()
        tbl_svc.setColumnCount(2)
        tbl_svc.setHorizontalHeaderLabels(["Dịch vụ", "Giá công"])
        tbl_svc.setRowCount(len(services))
        tbl_svc.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl_svc.verticalHeader().setVisible(False)
        tbl_svc.setMaximumHeight(120)
        tbl_svc.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for r, svc in enumerate(services):
            tbl_svc.setItem(r, 0, QTableWidgetItem(svc['service_name']))
            item = QTableWidgetItem(format_vnd(svc['price']))
            item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            tbl_svc.setItem(r, 1, item)
        layout.addWidget(tbl_svc)

        # Parts
        lbl_parts = QLabel("⚙️  Linh kiện thay thế")
        lbl_parts.setStyleSheet("font-weight:bold;color:#0F2D57;margin-top:6px;")
        layout.addWidget(lbl_parts)
        tbl_parts = QTableWidget()
        tbl_parts.setColumnCount(4)
        tbl_parts.setHorizontalHeaderLabels(["Linh kiện", "SL", "Đơn giá", "Thành tiền"])
        tbl_parts.setRowCount(len(parts))
        tbl_parts.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl_parts.verticalHeader().setVisible(False)
        tbl_parts.setMaximumHeight(130)
        tbl_parts.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for r, p in enumerate(parts):
            tbl_parts.setItem(r, 0, QTableWidgetItem(p['part_name']))
            for c, txt in enumerate([format_quantity(p['quantity']),
                                      format_vnd(p['unit_price']),
                                      format_vnd(p['subtotal'])], 1):
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                tbl_parts.setItem(r, c, item)
        layout.addWidget(tbl_parts)

        # Totals
        totals = (
            f"<table style='width:100%;'>"
            f"<tr><td>Tiền công:</td><td align='right'>{format_vnd(order['labor_cost'])}</td></tr>"
            f"<tr><td>Tiền linh kiện:</td><td align='right'>{format_vnd(order['parts_cost'])}</td></tr>"
            f"<tr><td><b>Tổng cộng:</b></td><td align='right'><b>{format_vnd(order['total_amount'])}</b></td></tr>"
            f"<tr><td>Đặt cọc:</td><td align='right'>{format_vnd(order['deposit_amount'] or 0)}</td></tr>"
            f"<tr><td>Đã thanh toán:</td><td align='right'>{format_vnd(order['paid_amount'] or 0)}</td></tr>"
            f"<tr><td><b>Còn lại:</b></td><td align='right'>"
            f"<b style='color:#B71C1C;'>"
            f"{format_vnd(max(0,(order['total_amount'] or 0)-(order['paid_amount'] or 0)))}"
            f"</b></td></tr>"
            f"</table>"
        )
        lbl_totals = QLabel(totals)
        lbl_totals.setStyleSheet("background:#EEF2F7;padding:8px;border-radius:5px;")
        layout.addWidget(lbl_totals)

        btn_close = QPushButton("Đóng")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)
