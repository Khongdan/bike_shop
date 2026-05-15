# ui/repair_order_dialog.py – Dialog to create / edit a repair order
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDoubleSpinBox,
    QTextEdit, QFrame, QGroupBox, QTabWidget, QWidget,
    QDateTimeEdit, QSplitter, QAbstractItemView
)
from PyQt6.QtCore import Qt, QDateTime
from PyQt6.QtGui import QColor
from helpers import format_vnd, format_quantity
from ui.dialogs import QuantityDialog

VEHICLE_LABELS = {
    "bicycle":   "🚲 Xe đạp",
    "motorbike": "🛵 Xe máy",
}
STATUS_LABELS = {
    "received":    "Đã tiếp nhận",
    "diagnosing":  "Đang chẩn đoán",
    "repairing":   "Đang sửa chữa",
    "waiting_parts": "Chờ linh kiện",
    "completed":   "Hoàn thành",
    "delivered":   "Đã bàn giao",
    "cancelled":   "Đã hủy",
}

def _sep():
    f = QFrame(); f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet("color:#DDE1E7;"); return f


class RepairOrderDialog(QDialog):
    """Create or edit a repair order (phiếu sửa chữa)."""

    def __init__(self, db, parent=None, order=None, order_services=None, order_parts=None):
        super().__init__(parent)
        self.db             = db
        self.order          = order          # existing row or None
        self.order_services = list(order_services or [])
        self.order_parts    = list(order_parts    or [])
        self._services_cart = []   # list of dicts
        self._parts_cart    = []   # list of dicts

        title = "Sửa phiếu sửa chữa" if order else "Tạo phiếu sửa chữa mới"
        self.setWindowTitle(title)
        self.setMinimumSize(860, 680)
        self.setModal(True)

        self._build()
        if order:
            self._prefill()

    # ─── BUILD UI ────────────────────────────────────────────────
    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        heading = QLabel(self.windowTitle())
        heading.setStyleSheet("font-size:13pt;font-weight:bold;color:#0F2D57;")
        root.addWidget(heading)
        root.addWidget(_sep())

        # Main content in tabs
        tabs = QTabWidget()
        tabs.addTab(self._build_info_tab(),     "📋  Thông tin xe & khách")
        tabs.addTab(self._build_services_tab(), "🔧  Dịch vụ sửa chữa")
        tabs.addTab(self._build_parts_tab(),    "⚙️   Linh kiện thay thế")
        root.addWidget(tabs, 1)

        # Summary bar
        summary = QHBoxLayout()
        summary.addWidget(QLabel("💰  Tổng công:"))
        self._lbl_labor = QLabel("0 ₫")
        self._lbl_labor.setStyleSheet("font-weight:bold;color:#1565C0;")
        summary.addWidget(self._lbl_labor)
        summary.addSpacing(20)
        summary.addWidget(QLabel("⚙️  Tổng linh kiện:"))
        self._lbl_parts = QLabel("0 ₫")
        self._lbl_parts.setStyleSheet("font-weight:bold;color:#E65100;")
        summary.addWidget(self._lbl_parts)
        summary.addSpacing(20)
        summary.addWidget(QLabel("📦  TỔNG CỘNG:"))
        self._lbl_total = QLabel("0 ₫")
        self._lbl_total.setStyleSheet(
            "font-size:13pt;font-weight:bold;color:#2E7D32;")
        summary.addWidget(self._lbl_total)
        summary.addStretch()
        root.addLayout(summary)

        root.addWidget(_sep())
        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Hủy bỏ")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾  Lưu phiếu sửa chữa")
        btn_save.setObjectName("btn_success")
        btn_save.setMinimumWidth(180)
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        root.addLayout(btn_row)

    # ── Tab 1: Customer & vehicle info ────────────────────────────
    def _build_info_tab(self):
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setSpacing(14)

        # Left: customer
        grp_cust = QGroupBox("👤  Thông tin khách hàng")
        f = QFormLayout(grp_cust)
        f.setSpacing(9)
        f.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.cmb_customer = QComboBox()
        self.cmb_customer.setEditable(True)
        self.cmb_customer.addItem("-- Khách vãng lai --", None)
        for c in self.db.get_customers():
            self.cmb_customer.addItem(
                f"{c['name']}  {c['phone'] or ''}".strip(), c['id'])
        self.cmb_customer.currentIndexChanged.connect(self._on_customer_change)
        f.addRow("Khách hàng:", self.cmb_customer)

        self.txt_cust_name  = QLineEdit(); self.txt_cust_name.setPlaceholderText("Họ và tên *")
        self.txt_cust_phone = QLineEdit(); self.txt_cust_phone.setPlaceholderText("Số điện thoại")
        f.addRow("Tên khách *:", self.txt_cust_name)
        f.addRow("Điện thoại:", self.txt_cust_phone)
        layout.addWidget(grp_cust)

        # Right: vehicle + order meta
        grp_veh = QGroupBox("🚲  Thông tin xe & phiếu")
        g = QFormLayout(grp_veh)
        g.setSpacing(9)
        g.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_order_no = QLineEdit()
        self.txt_order_no.setText(self.db.generate_repair_number())
        self.txt_order_no.setReadOnly(True)
        self.txt_order_no.setStyleSheet("background:#F5F5F5;color:#555;")
        g.addRow("Số phiếu:", self.txt_order_no)

        self.cmb_vehicle = QComboBox()
        self.cmb_vehicle.addItem("🚲  Xe đạp",  "bicycle")
        self.cmb_vehicle.addItem("🛵  Xe máy", "motorbike")
        g.addRow("Loại xe:", self.cmb_vehicle)

        self.txt_vehicle_desc  = QLineEdit()
        self.txt_vehicle_desc.setPlaceholderText("VD: Xe đạp thể thao màu đỏ, Giant ATX 610")
        self.txt_vehicle_color = QLineEdit()
        self.txt_vehicle_color.setPlaceholderText("VD: Đỏ, Đen, Xanh lá…")
        g.addRow("Mô tả xe:", self.txt_vehicle_desc)
        g.addRow("Màu xe:", self.txt_vehicle_color)

        self.txt_issue = QTextEdit()
        self.txt_issue.setMaximumHeight(70)
        self.txt_issue.setPlaceholderText("Mô tả lỗi / yêu cầu của khách hàng…")
        g.addRow("Triệu chứng lỗi:", self.txt_issue)

        self.txt_technician = QLineEdit()
        self.txt_technician.setPlaceholderText("Tên thợ phụ trách")
        g.addRow("Kỹ thuật viên:", self.txt_technician)

        self.dt_estimated = QDateTimeEdit()
        self.dt_estimated.setDateTime(
            QDateTime.currentDateTime().addSecs(3 * 3600))
        self.dt_estimated.setCalendarPopup(True)
        self.dt_estimated.setDisplayFormat("dd/MM/yyyy  HH:mm")
        g.addRow("Dự kiến xong:", self.dt_estimated)

        self.spn_deposit = QDoubleSpinBox()
        self.spn_deposit.setRange(0, 99_999_999)
        self.spn_deposit.setSuffix("  ₫")
        self.spn_deposit.setSingleStep(10_000)
        self.spn_deposit.setGroupSeparatorShown(True)
        g.addRow("Tiền đặt cọc:", self.spn_deposit)

        self.cmb_payment = QComboBox()
        self.cmb_payment.addItems(["Tiền mặt", "Chuyển khoản", "Thẻ"])
        g.addRow("Hình thức TT:", self.cmb_payment)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText("Ghi chú thêm (tuỳ chọn)")
        g.addRow("Ghi chú:", self.txt_notes)

        layout.addWidget(grp_veh)
        return w

    # ── Tab 2: Services ───────────────────────────────────────────
    def _build_services_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)

        # Service picker
        grp_pick = QGroupBox("Chọn dịch vụ từ danh mục")
        pick_lay = QVBoxLayout(grp_pick)

        fbar = QHBoxLayout()
        self.txt_svc_search = QLineEdit()
        self.txt_svc_search.setPlaceholderText("🔍  Tìm dịch vụ…")
        self.txt_svc_search.textChanged.connect(self._load_services_list)
        self.cmb_svc_vehicle = QComboBox()
        self.cmb_svc_vehicle.addItem("Tất cả", "all")
        self.cmb_svc_vehicle.addItem("🚲 Xe đạp",  "bicycle")
        self.cmb_svc_vehicle.addItem("🛵 Xe máy", "motorbike")
        self.cmb_svc_vehicle.currentIndexChanged.connect(self._load_services_list)
        fbar.addWidget(self.txt_svc_search, 1)
        fbar.addWidget(self.cmb_svc_vehicle)
        pick_lay.addLayout(fbar)

        self._tbl_svc_catalog = QTableWidget()
        self._tbl_svc_catalog.setColumnCount(4)
        self._tbl_svc_catalog.setHorizontalHeaderLabels(
            ["Mã", "Tên dịch vụ", "Loại xe", "Giá mặc định"])
        self._tbl_svc_catalog.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_svc_catalog.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_svc_catalog.setAlternatingRowColors(True)
        self._tbl_svc_catalog.verticalHeader().setVisible(False)
        self._tbl_svc_catalog.setMaximumHeight(180)
        self._tbl_svc_catalog.doubleClicked.connect(self._add_service_from_catalog)
        h = self._tbl_svc_catalog.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        pick_lay.addWidget(self._tbl_svc_catalog)

        btn_add_svc = QPushButton("➕  Thêm vào phiếu  (hoặc nhấp đúp)")
        btn_add_svc.setObjectName("btn_success")
        btn_add_svc.clicked.connect(self._add_service_from_catalog)
        pick_lay.addWidget(btn_add_svc)
        layout.addWidget(grp_pick)

        # Also allow manual service entry
        grp_manual = QGroupBox("Hoặc nhập dịch vụ thủ công")
        man_lay = QHBoxLayout(grp_manual)
        self.txt_manual_svc  = QLineEdit(); self.txt_manual_svc.setPlaceholderText("Tên dịch vụ")
        self.spn_manual_price = QDoubleSpinBox()
        self.spn_manual_price.setRange(0, 99_999_999)
        self.spn_manual_price.setSuffix(" ₫"); self.spn_manual_price.setSingleStep(5_000)
        self.spn_manual_price.setGroupSeparatorShown(True)
        btn_manual = QPushButton("➕  Thêm")
        btn_manual.setObjectName("btn_warning")
        btn_manual.clicked.connect(self._add_manual_service)
        man_lay.addWidget(QLabel("Dịch vụ:"))
        man_lay.addWidget(self.txt_manual_svc, 2)
        man_lay.addWidget(QLabel("Giá:"))
        man_lay.addWidget(self.spn_manual_price, 1)
        man_lay.addWidget(btn_manual)
        layout.addWidget(grp_manual)

        # Services in order
        grp_sel = QGroupBox("Dịch vụ đã chọn")
        sel_lay = QVBoxLayout(grp_sel)
        self._tbl_svc_selected = QTableWidget()
        self._tbl_svc_selected.setColumnCount(3)
        self._tbl_svc_selected.setHorizontalHeaderLabels(["Tên dịch vụ", "Giá công", ""])
        self._tbl_svc_selected.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_svc_selected.verticalHeader().setVisible(False)
        self._tbl_svc_selected.setAlternatingRowColors(True)
        h2 = self._tbl_svc_selected.horizontalHeader()
        h2.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h2.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self._tbl_svc_selected.setColumnWidth(2, 50)
        sel_lay.addWidget(self._tbl_svc_selected)
        layout.addWidget(grp_sel)

        self._load_services_list()
        return w

    # ── Tab 3: Parts ──────────────────────────────────────────────
    def _build_parts_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)

        grp_pick = QGroupBox("Chọn linh kiện từ kho")
        pick_lay = QVBoxLayout(grp_pick)

        fbar = QHBoxLayout()
        self.txt_part_search = QLineEdit()
        self.txt_part_search.setPlaceholderText("🔍  Tìm linh kiện trong kho…")
        self.txt_part_search.textChanged.connect(self._load_parts_list)
        fbar.addWidget(self.txt_part_search, 1)
        pick_lay.addLayout(fbar)

        self._tbl_parts_catalog = QTableWidget()
        self._tbl_parts_catalog.setColumnCount(5)
        self._tbl_parts_catalog.setHorizontalHeaderLabels(
            ["Mã", "Tên sản phẩm", "ĐVT", "Giá bán", "Tồn kho"])
        self._tbl_parts_catalog.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_parts_catalog.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_parts_catalog.setAlternatingRowColors(True)
        self._tbl_parts_catalog.verticalHeader().setVisible(False)
        self._tbl_parts_catalog.setMaximumHeight(180)
        self._tbl_parts_catalog.doubleClicked.connect(self._add_part_from_catalog)
        h = self._tbl_parts_catalog.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        pick_lay.addWidget(self._tbl_parts_catalog)

        btn_add_part = QPushButton("➕  Thêm vào phiếu  (hoặc nhấp đúp)")
        btn_add_part.setObjectName("btn_success")
        btn_add_part.clicked.connect(self._add_part_from_catalog)
        pick_lay.addWidget(btn_add_part)
        layout.addWidget(grp_pick)

        # Manual part
        grp_manual = QGroupBox("Hoặc nhập linh kiện thủ công (không trừ kho)")
        man_lay = QHBoxLayout(grp_manual)
        self.txt_manual_part  = QLineEdit(); self.txt_manual_part.setPlaceholderText("Tên linh kiện")
        self.spn_manual_qty   = QDoubleSpinBox()
        self.spn_manual_qty.setRange(0.01, 999); self.spn_manual_qty.setValue(1)
        self.spn_manual_price2 = QDoubleSpinBox()
        self.spn_manual_price2.setRange(0, 99_999_999)
        self.spn_manual_price2.setSuffix(" ₫"); self.spn_manual_price2.setSingleStep(1_000)
        self.spn_manual_price2.setGroupSeparatorShown(True)
        btn_mp = QPushButton("➕  Thêm")
        btn_mp.setObjectName("btn_warning")
        btn_mp.clicked.connect(self._add_manual_part)
        man_lay.addWidget(QLabel("Linh kiện:"))
        man_lay.addWidget(self.txt_manual_part, 2)
        man_lay.addWidget(QLabel("SL:"))
        man_lay.addWidget(self.spn_manual_qty)
        man_lay.addWidget(QLabel("Đơn giá:"))
        man_lay.addWidget(self.spn_manual_price2, 1)
        man_lay.addWidget(btn_mp)
        layout.addWidget(grp_manual)

        # Parts in order
        grp_sel = QGroupBox("Linh kiện đã chọn")
        sel_lay = QVBoxLayout(grp_sel)
        self._tbl_parts_selected = QTableWidget()
        self._tbl_parts_selected.setColumnCount(5)
        self._tbl_parts_selected.setHorizontalHeaderLabels(
            ["Tên linh kiện", "SL", "Đơn giá", "Thành tiền", ""])
        self._tbl_parts_selected.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_parts_selected.verticalHeader().setVisible(False)
        self._tbl_parts_selected.setAlternatingRowColors(True)
        h2 = self._tbl_parts_selected.horizontalHeader()
        h2.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h2.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self._tbl_parts_selected.setColumnWidth(4, 50)
        sel_lay.addWidget(self._tbl_parts_selected)
        layout.addWidget(grp_sel)

        self._load_parts_list()
        return w

    # ─── DATA LOADERS ────────────────────────────────────────────
    def _load_services_list(self):
        search = self.txt_svc_search.text().strip() or None
        vtype  = self.cmb_svc_vehicle.currentData()
        rows   = self.db.get_repair_services(
            search=search,
            vehicle_type=None if vtype == "all" else vtype
        )
        self._svc_catalog = list(rows)
        self._tbl_svc_catalog.setRowCount(len(rows))
        VLABELS = {"bicycle": "🚲 Xe đạp", "motorbike": "🛵 Xe máy", "both": "🚲🛵 Cả hai"}
        for r, row in enumerate(rows):
            cells = [row['code'], row['name'],
                     VLABELS.get(row['vehicle_type'], ""), format_vnd(row['default_price'])]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 3:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_svc_catalog.setItem(r, c, item)

    def _load_parts_list(self):
        search = self.txt_part_search.text().strip() or None
        rows   = self.db.get_products(search=search)
        self._parts_catalog = list(rows)
        self._tbl_parts_catalog.setRowCount(len(rows))
        for r, row in enumerate(rows):
            qty = row['stock_quantity']
            cells = [row['code'], row['name'], row['unit'] or "",
                     format_vnd(row['selling_price']), format_quantity(qty)]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c == 4 and qty <= 0:
                    item.setForeground(QColor("#B71C1C"))
                self._tbl_parts_catalog.setItem(r, c, item)

    # ─── SERVICES CART ────────────────────────────────────────────
    def _add_service_from_catalog(self):
        idx = self._tbl_svc_catalog.currentRow()
        if idx < 0 or idx >= len(self._svc_catalog):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn dịch vụ.")
            return
        svc = self._svc_catalog[idx]
        # Ask for custom price
        from PyQt6.QtWidgets import QInputDialog
        price, ok = QInputDialog.getDouble(
            self, "Xác nhận giá công",
            f"Giá công cho '{svc['name']}':",
            svc['default_price'], 0, 99_999_999, 0
        )
        if not ok:
            return
        self._services_cart.append({
            'service_id':   svc['id'],
            'service_name': svc['name'],
            'price':        price,
            'notes':        '',
        })
        self._refresh_services()

    def _add_manual_service(self):
        name  = self.txt_manual_svc.text().strip()
        price = self.spn_manual_price.value()
        if not name:
            QMessageBox.warning(self, "Thiếu tên", "Vui lòng nhập tên dịch vụ.")
            return
        self._services_cart.append({
            'service_id':   None,
            'service_name': name,
            'price':        price,
            'notes':        '',
        })
        self.txt_manual_svc.clear()
        self.spn_manual_price.setValue(0)
        self._refresh_services()

    def _refresh_services(self):
        self._tbl_svc_selected.setRowCount(len(self._services_cart))
        for r, item in enumerate(self._services_cart):
            cells = [item['service_name'], format_vnd(item['price'])]
            for c, text in enumerate(cells):
                ti = QTableWidgetItem(text)
                ti.setFlags(ti.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 1:
                    ti.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_svc_selected.setItem(r, c, ti)
            btn = QPushButton("✕")
            btn.setFixedSize(30, 24)
            btn.setStyleSheet("background:#B71C1C;color:white;border-radius:3px;font-weight:bold;")
            btn.clicked.connect(lambda _, i=r: self._remove_service(i))
            self._tbl_svc_selected.setCellWidget(r, 2, btn)
        self._update_totals()

    def _remove_service(self, idx):
        if 0 <= idx < len(self._services_cart):
            self._services_cart.pop(idx)
            self._refresh_services()

    # ─── PARTS CART ───────────────────────────────────────────────
    def _add_part_from_catalog(self):
        idx = self._tbl_parts_catalog.currentRow()
        if idx < 0 or idx >= len(self._parts_catalog):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn linh kiện.")
            return
        product = self._parts_catalog[idx]
        if product['stock_quantity'] <= 0:
            QMessageBox.warning(self, "Hết hàng",
                f"'{product['name']}' hiện không còn tồn kho.")
            return
        dlg = QuantityDialog(
            self, product['name'],
            max_qty=product['stock_quantity'],
            unit=product['unit'] or "cái"
        )
        dlg.spn_price.setValue(product['selling_price'])
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        qty, price = dlg.get_values()
        self._parts_cart.append({
            'product_id': product['id'],
            'part_name':  product['name'],
            'quantity':   qty,
            'unit_price': price,
            'subtotal':   qty * price,
        })
        self._refresh_parts()

    def _add_manual_part(self):
        name  = self.txt_manual_part.text().strip()
        qty   = self.spn_manual_qty.value()
        price = self.spn_manual_price2.value()
        if not name:
            QMessageBox.warning(self, "Thiếu tên", "Vui lòng nhập tên linh kiện.")
            return
        self._parts_cart.append({
            'product_id': None,
            'part_name':  name,
            'quantity':   qty,
            'unit_price': price,
            'subtotal':   qty * price,
        })
        self.txt_manual_part.clear()
        self.spn_manual_qty.setValue(1)
        self.spn_manual_price2.setValue(0)
        self._refresh_parts()

    def _refresh_parts(self):
        self._tbl_parts_selected.setRowCount(len(self._parts_cart))
        for r, item in enumerate(self._parts_cart):
            cells = [
                item['part_name'],
                format_quantity(item['quantity']),
                format_vnd(item['unit_price']),
                format_vnd(item['subtotal']),
            ]
            for c, text in enumerate(cells):
                ti = QTableWidgetItem(text)
                ti.setFlags(ti.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (1, 2, 3):
                    ti.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_parts_selected.setItem(r, c, ti)
            btn = QPushButton("✕")
            btn.setFixedSize(30, 24)
            btn.setStyleSheet("background:#B71C1C;color:white;border-radius:3px;font-weight:bold;")
            btn.clicked.connect(lambda _, i=r: self._remove_part(i))
            self._tbl_parts_selected.setCellWidget(r, 4, btn)
        self._update_totals()

    def _remove_part(self, idx):
        if 0 <= idx < len(self._parts_cart):
            self._parts_cart.pop(idx)
            self._refresh_parts()

    # ─── TOTALS ───────────────────────────────────────────────────
    def _update_totals(self):
        labor = sum(s['price']   for s in self._services_cart)
        parts = sum(p['subtotal'] for p in self._parts_cart)
        self._lbl_labor.setText(format_vnd(labor))
        self._lbl_parts.setText(format_vnd(parts))
        self._lbl_total.setText(format_vnd(labor + parts))

    # ─── CUSTOMER CHANGE ─────────────────────────────────────────
    def _on_customer_change(self):
        cid = self.cmb_customer.currentData()
        if cid is None:
            return
        customers = self.db.get_customers()
        for c in customers:
            if c['id'] == cid:
                self.txt_cust_name.setText(c['name'])
                self.txt_cust_phone.setText(c['phone'] or "")
                break

    # ─── PRE-FILL (edit mode) ─────────────────────────────────────
    def _prefill(self):
        o = self.order
        # Customer
        self.txt_cust_name.setText(o['cust_name']  or o['customer_name']  or "")
        self.txt_cust_phone.setText(o['cust_phone'] or o['customer_phone'] or "")
        if o['customer_id']:
            for i in range(self.cmb_customer.count()):
                if self.cmb_customer.itemData(i) == o['customer_id']:
                    self.cmb_customer.setCurrentIndex(i)
                    break

        # Vehicle
        vt = o['vehicle_type']
        self.cmb_vehicle.setCurrentIndex(0 if vt == 'bicycle' else 1)
        self.txt_vehicle_desc.setText(o['vehicle_desc']  or "")
        self.txt_vehicle_color.setText(o['vehicle_color'] or "")
        self.txt_issue.setPlainText(o['issue_desc'] or "")
        self.txt_technician.setText(o['technician'] or "")
        self.txt_order_no.setText(o['order_number'])
        self.spn_deposit.setValue(o['deposit_amount'] or 0)
        self.txt_notes.setText(o['notes'] or "")

        # Pre-load carts from existing order
        for svc in self.order_services:
            self._services_cart.append({
                'service_id':   svc['service_id'],
                'service_name': svc['service_name'],
                'price':        svc['price'],
                'notes':        svc['notes'] or '',
            })
        for part in self.order_parts:
            self._parts_cart.append({
                'product_id': part['product_id'],
                'part_name':  part['part_name'],
                'quantity':   part['quantity'],
                'unit_price': part['unit_price'],
                'subtotal':   part['subtotal'],
            })
        self._refresh_services()
        self._refresh_parts()

    # ─── SAVE ─────────────────────────────────────────────────────
    def _on_save(self):
        cust_name = self.txt_cust_name.text().strip()
        if not cust_name:
            QMessageBox.warning(self, "Thiếu thông tin",
                "Vui lòng nhập tên khách hàng.")
            return
        if not self._services_cart and not self._parts_cart:
            QMessageBox.warning(self, "Phiếu trống",
                "Vui lòng thêm ít nhất một dịch vụ hoặc linh kiện.")
            return

        payment_map = {"Tiền mặt": "cash", "Chuyển khoản": "bank_transfer", "Thẻ": "card"}
        self.result_data = {
            'order_number':   self.txt_order_no.text(),
            'customer_id':    self.cmb_customer.currentData(),
            'customer_name':  cust_name,
            'customer_phone': self.txt_cust_phone.text().strip(),
            'vehicle_type':   self.cmb_vehicle.currentData(),
            'vehicle_desc':   self.txt_vehicle_desc.text().strip(),
            'vehicle_color':  self.txt_vehicle_color.text().strip(),
            'issue_desc':     self.txt_issue.toPlainText().strip(),
            'technician':     self.txt_technician.text().strip(),
            'estimated_done': self.dt_estimated.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
            'deposit_amount': self.spn_deposit.value(),
            'payment_method': payment_map.get(self.cmb_payment.currentText(), "cash"),
            'notes':          self.txt_notes.text().strip(),
            'status':         self.order['status'] if self.order else 'received',
        }
        self.result_services = self._services_cart
        self.result_parts    = self._parts_cart
        self.accept()
