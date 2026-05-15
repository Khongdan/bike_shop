# ui/invoice_widget.py – Sales invoice creation & history
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDoubleSpinBox,
    QGroupBox, QFrame, QSplitter, QTabWidget, QTextEdit,
    QDialog, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QFont
from helpers import format_vnd, format_quantity, format_date, parse_number
from ui.dialogs import QuantityDialog


class InvoiceWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._cart = []          # list of dicts
        self._build()
        self.load_history()

    # ─────────────────────────────────────────────────────────────
    # UI BUILD
    # ─────────────────────────────────────────────────────────────
    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        title = QLabel("🧾  Bán hàng & hóa đơn")
        title.setObjectName("page_title")
        title.setContentsMargins(0, 0, 0, 8)
        root.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_new_invoice_tab(), "➕  Tạo hóa đơn mới")
        tabs.addTab(self._build_history_tab(),     "📋  Lịch sử hóa đơn")
        root.addWidget(tabs)

    # ── Tab 1: New Invoice ────────────────────────────────────────
    def _build_new_invoice_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(10)

        # LEFT: product search + cart
        left = QVBoxLayout()

        # Product search
        grp_search = QGroupBox("Tìm & thêm sản phẩm")
        gs_layout  = QVBoxLayout(grp_search)

        # ── Ô quét QR / mã vạch ──────────────────────────────────
        qr_row = QHBoxLayout()
        lbl_qr = QLabel("📷  Quét QR:")
        lbl_qr.setStyleSheet("font-weight:bold;color:#1B3A6B;")
        self.txt_qr_scan = QLineEdit()
        self.txt_qr_scan.setPlaceholderText(
            "Đặt con trỏ vào đây rồi quét mã QR bằng điện thoại hoặc máy quét…")
        self.txt_qr_scan.setStyleSheet(
            "border:2px solid #1B6FC8;border-radius:6px;padding:6px 10px;"
            "background:#EBF4FF;font-size:10pt;")
        self.txt_qr_scan.returnPressed.connect(self._on_qr_scan)
        self._qr_timer = QTimer()
        self._qr_timer.setSingleShot(True)
        self._qr_timer.timeout.connect(self._on_qr_scan)
        # Tự động xử lý sau 300ms (máy quét USB gửi Enter, điện thoại thì không)
        self.txt_qr_scan.textChanged.connect(
            lambda: self._qr_timer.start(400))

        btn_qr_help = QPushButton("❓")
        btn_qr_help.setFixedSize(32, 32)
        btn_qr_help.setObjectName("btn_secondary")
        btn_qr_help.setToolTip(
            "Cách dùng:\n"
            "• Máy quét QR USB: cắm vào máy tính, đặt con trỏ vào ô này, quét QR trên nhãn sản phẩm\n"
            "• Điện thoại: dùng app quét QR, copy kết quả rồi paste vào ô này\n"
            "• Sản phẩm sẽ tự động thêm vào giỏ hàng sau khi quét thành công")
        btn_qr_help.clicked.connect(self._show_qr_help)
        qr_row.addWidget(lbl_qr)
        qr_row.addWidget(self.txt_qr_scan, 1)
        qr_row.addWidget(btn_qr_help)
        gs_layout.addLayout(qr_row)

        # Dải phân cách
        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color:#DFE4EC;"); gs_layout.addWidget(sep)

        # ── Tìm kiếm thông thường ─────────────────────────────────
        search_row = QHBoxLayout()
        self.txt_product_search = QLineEdit()
        self.txt_product_search.setPlaceholderText("🔍  Hoặc nhập tên / mã sản phẩm để tìm…")
        self.txt_product_search.textChanged.connect(self._search_products)
        search_row.addWidget(self.txt_product_search)

        self.cmb_cat_filter = QComboBox()
        self.cmb_cat_filter.setMinimumWidth(150)
        self.cmb_cat_filter.addItem("Tất cả", None)
        for row in self.db.get_categories():
            self.cmb_cat_filter.addItem(row['name'], row['id'])
        self.cmb_cat_filter.currentIndexChanged.connect(self._search_products)
        search_row.addWidget(self.cmb_cat_filter)
        gs_layout.addLayout(search_row)

        self._tbl_products = QTableWidget()
        self._tbl_products.setColumnCount(5)
        self._tbl_products.setHorizontalHeaderLabels(
            ["Mã", "Tên sản phẩm", "Giá bán", "Tồn", "ĐVT"])
        self._tbl_products.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_products.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_products.setAlternatingRowColors(True)
        self._tbl_products.verticalHeader().setVisible(False)
        self._tbl_products.setMaximumHeight(220)
        self._tbl_products.doubleClicked.connect(self._add_to_cart_dbl)
        h = self._tbl_products.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        gs_layout.addWidget(self._tbl_products)

        btn_add_cart = QPushButton("➕  Thêm vào giỏ  (hoặc nhấp đúp)")
        btn_add_cart.setObjectName("btn_success")
        btn_add_cart.clicked.connect(self._add_to_cart_btn)
        gs_layout.addWidget(btn_add_cart)
        left.addWidget(grp_search)

        # Cart
        grp_cart = QGroupBox("🛒  Giỏ hàng")
        gc_layout = QVBoxLayout(grp_cart)

        self._tbl_cart = QTableWidget()
        self._tbl_cart.setColumnCount(6)
        self._tbl_cart.setHorizontalHeaderLabels(
            ["Sản phẩm", "ĐVT", "SL", "Đơn giá", "Thành tiền", ""])
        self._tbl_cart.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_cart.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_cart.verticalHeader().setVisible(False)
        self._tbl_cart.setAlternatingRowColors(True)
        h2 = self._tbl_cart.horizontalHeader()
        h2.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h2.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h2.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self._tbl_cart.setColumnWidth(5, 60)
        gc_layout.addWidget(self._tbl_cart)

        btn_clear = QPushButton("🗑️  Xóa giỏ hàng")
        btn_clear.setObjectName("btn_danger")
        btn_clear.setObjectName("btn_small")
        btn_clear.clicked.connect(self._clear_cart)
        gc_layout.addWidget(btn_clear, alignment=Qt.AlignmentFlag.AlignRight)
        left.addWidget(grp_cart)

        layout.addLayout(left, 3)

        # RIGHT: invoice info + payment
        right = QVBoxLayout()

        # Invoice number
        grp_info = QGroupBox("Thông tin hóa đơn")
        gi_layout = QGridLayout(grp_info)
        gi_layout.setSpacing(8)

        gi_layout.addWidget(QLabel("Số HĐ:"), 0, 0)
        self.txt_inv_no = QLineEdit()
        self.txt_inv_no.setText(self.db.generate_invoice_number())
        self.txt_inv_no.setReadOnly(True)
        self.txt_inv_no.setStyleSheet("background:#F5F5F5;color:#555;")
        gi_layout.addWidget(self.txt_inv_no, 0, 1)

        gi_layout.addWidget(QLabel("Khách hàng:"), 1, 0)
        self.cmb_customer = QComboBox()
        self.cmb_customer.setEditable(True)
        self.cmb_customer.addItem("Khách lẻ (không lưu)", None)
        for c in self.db.get_customers():
            self.cmb_customer.addItem(f"{c['name']}  {c['phone'] or ''}".strip(), c['id'])
        gi_layout.addWidget(self.cmb_customer, 1, 1)

        gi_layout.addWidget(QLabel("Thanh toán:"), 2, 0)
        self.cmb_payment = QComboBox()
        self.cmb_payment.addItems(["Tiền mặt", "Chuyển khoản", "Thẻ", "Nợ"])
        gi_layout.addWidget(self.cmb_payment, 2, 1)

        gi_layout.addWidget(QLabel("Ghi chú:"), 3, 0)
        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText("Ghi chú hóa đơn (tuỳ chọn)")
        gi_layout.addWidget(self.txt_notes, 3, 1)
        right.addWidget(grp_info)

        # Totals
        grp_total = QGroupBox("💰  Thanh toán")
        gt_layout = QGridLayout(grp_total)
        gt_layout.setSpacing(8)

        gt_layout.addWidget(QLabel("Tạm tính:"), 0, 0)
        self._lbl_subtotal = QLabel("0 ₫")
        self._lbl_subtotal.setAlignment(Qt.AlignmentFlag.AlignRight)
        gt_layout.addWidget(self._lbl_subtotal, 0, 1)

        gt_layout.addWidget(QLabel("Giảm giá (%):"), 1, 0)
        self.spn_discount = QDoubleSpinBox()
        self.spn_discount.setRange(0, 100)
        self.spn_discount.setSuffix(" %")
        self.spn_discount.valueChanged.connect(self._update_totals)
        gt_layout.addWidget(self.spn_discount, 1, 1)

        gt_layout.addWidget(QLabel("Thuế VAT (%):"), 2, 0)
        self.spn_tax = QDoubleSpinBox()
        self.spn_tax.setRange(0, 100)
        self.spn_tax.setSuffix(" %")
        self.spn_tax.valueChanged.connect(self._update_totals)
        gt_layout.addWidget(self.spn_tax, 2, 1)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color:#DDE1E7;")
        gt_layout.addWidget(line, 3, 0, 1, 2)

        gt_layout.addWidget(QLabel("TỔNG CỘNG:"), 4, 0)
        self._lbl_total = QLabel("0 ₫")
        self._lbl_total.setObjectName("lbl_total")
        self._lbl_total.setAlignment(Qt.AlignmentFlag.AlignRight)
        gt_layout.addWidget(self._lbl_total, 4, 1)

        gt_layout.addWidget(QLabel("Khách trả:"), 5, 0)
        self.spn_paid = QDoubleSpinBox()
        self.spn_paid.setRange(0, 999_999_999)
        self.spn_paid.setSuffix(" ₫")
        self.spn_paid.setSingleStep(10000)
        self.spn_paid.setGroupSeparatorShown(True)
        self.spn_paid.valueChanged.connect(self._update_change)
        gt_layout.addWidget(self.spn_paid, 5, 1)

        gt_layout.addWidget(QLabel("Tiền thừa:"), 6, 0)
        self._lbl_change = QLabel("0 ₫")
        self._lbl_change.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._lbl_change.setStyleSheet("color:#2E7D32;font-weight:bold;font-size:11pt;")
        gt_layout.addWidget(self._lbl_change, 6, 1)

        right.addWidget(grp_total)
        right.addStretch()

        btn_save = QPushButton("💾  Lưu hóa đơn")
        btn_save.setObjectName("btn_success")
        btn_save.setMinimumHeight(42)
        btn_save.setStyleSheet("font-size:12pt;font-weight:bold;"
                               "background-color:#2E7D32;color:white;"
                               "border-radius:6px;")
        btn_save.clicked.connect(self._save_invoice)
        right.addWidget(btn_save)

        btn_new = QPushButton("🔄  Hóa đơn mới")
        btn_new.setObjectName("btn_secondary")
        btn_new.clicked.connect(self._new_invoice)
        right.addWidget(btn_new)

        layout.addLayout(right, 2)

        # Load products initially
        self._search_products()
        return widget

    # ── Tab 2: History ────────────────────────────────────────────
    def _build_history_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)

        toolbar = QHBoxLayout()
        self.txt_hist_search = QLineEdit()
        self.txt_hist_search.setPlaceholderText("🔍  Tìm số hóa đơn hoặc tên khách hàng…")
        self.txt_hist_search.textChanged.connect(self.load_history)
        toolbar.addWidget(self.txt_hist_search)

        btn_view = QPushButton("🔍  Xem chi tiết")
        btn_view.clicked.connect(self._view_invoice_detail)
        toolbar.addWidget(btn_view)
        layout.addLayout(toolbar)

        self._tbl_hist = QTableWidget()
        self._tbl_hist.setColumnCount(6)
        self._tbl_hist.setHorizontalHeaderLabels([
            "Số hóa đơn", "Khách hàng", "Tổng tiền",
            "Đã trả", "Thanh toán", "Ngày tạo"
        ])
        self._tbl_hist.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl_hist.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl_hist.setAlternatingRowColors(True)
        self._tbl_hist.verticalHeader().setVisible(False)
        self._tbl_hist.doubleClicked.connect(self._view_invoice_detail)
        h = self._tbl_hist.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self._tbl_hist)

        self._lbl_hist_count = QLabel()
        self._lbl_hist_count.setStyleSheet("color:#546E7A;font-size:9pt;")
        layout.addWidget(self._lbl_hist_count)
        return widget

    # ─────────────────────────────────────────────────────────────
    # QR SCANNER
    # ─────────────────────────────────────────────────────────────
    def _on_qr_scan(self):
        raw = self.txt_qr_scan.text().strip()
        if not raw:
            return
        self.txt_qr_scan.clear()
        self._qr_timer.stop()

        try:
            from qr_engine import parse_qr_data
            data = parse_qr_data(raw)
        except ImportError:
            data = {"code": raw}

        if not data:
            QMessageBox.warning(self, "QR không hợp lệ",
                f"Không nhận ra định dạng QR:\n{raw}")
            return

        # Tìm sản phẩm theo id hoặc code
        products = self.db.get_products()
        found    = None
        pid      = data.get("id", 0)
        code     = data.get("code", "").strip()

        for p in products:
            if (pid and p['id'] == pid) or \
               (code and p['code'].upper() == code.upper()):
                found = p
                break

        if not found:
            QMessageBox.warning(
                self, "Không tìm thấy",
                f"Không có sản phẩm với mã: {code or pid}\n\n"
                "Hãy kiểm tra lại mã QR hoặc tìm thủ công.")
            return

        # Thêm vào giỏ hàng trực tiếp (số lượng 1, giá bán mặc định)
        if found['stock_quantity'] <= 0:
            QMessageBox.warning(
                self, "Hết hàng",
                f"'{found['name']}' hiện không còn tồn kho.")
            return

        # Kiểm tra đã có trong giỏ chưa
        for item in self._cart:
            if item['product_id'] == found['id']:
                item['quantity'] += 1
                item['subtotal']  = item['quantity'] * item['unit_price']
                self._refresh_cart()
                self._flash_qr_success(found['name'])
                return

        self._cart.append({
            'product_id':   found['id'],
            'product_name': found['name'],
            'unit':         found['unit'] or 'cái',
            'quantity':     1,
            'unit_price':   found['selling_price'],
            'discount_pct': 0,
            'subtotal':     found['selling_price'],
        })
        self._refresh_cart()
        self._flash_qr_success(found['name'])

    def _flash_qr_success(self, name):
        """Hiển thị thông báo ngắn khi quét QR thành công."""
        self.txt_qr_scan.setStyleSheet(
            "border:2px solid #1E8449;border-radius:6px;padding:6px 10px;"
            "background:#E8F5E9;font-size:10pt;")
        self.txt_qr_scan.setPlaceholderText(f"✅  Đã thêm: {name}")
        QTimer.singleShot(1500, self._reset_qr_style)

    def _reset_qr_style(self):
        self.txt_qr_scan.setStyleSheet(
            "border:2px solid #1B6FC8;border-radius:6px;padding:6px 10px;"
            "background:#EBF4FF;font-size:10pt;")
        self.txt_qr_scan.setPlaceholderText(
            "Đặt con trỏ vào đây rồi quét mã QR bằng điện thoại hoặc máy quét…")

    def _show_qr_help(self):
        QMessageBox.information(
            self, "Hướng dẫn quét QR",
            "📷  CÁCH SỬ DỤNG MÃ QR KHI BÁN HÀNG\n\n"
            "🔌  Máy quét QR USB (khuyến nghị):\n"
            "   1. Cắm máy quét vào cổng USB máy tính\n"
            "   2. Đặt con trỏ chuột vào ô 'Quét QR'\n"
            "   3. Đưa mã QR trên sản phẩm vào máy quét\n"
            "   4. Sản phẩm tự động thêm vào giỏ hàng\n\n"
            "📱  Điện thoại:\n"
            "   1. Mở app quét QR (Camera iPhone / Google Lens / QR Scanner)\n"
            "   2. Quét QR trên nhãn sản phẩm\n"
            "   3. Copy chuỗi kết quả\n"
            "   4. Paste (Ctrl+V) vào ô 'Quét QR'\n\n"
            "💡  Mẹo: In nhãn QR từ mục 'Mã QR sản phẩm' trong sidebar\n"
            "   rồi dán lên sản phẩm hoặc kệ hàng.")

    # ─────────────────────────────────────────────────────────────
    # PRODUCT SEARCH
    # ─────────────────────────────────────────────────────────────
    def _search_products(self):
        search = self.txt_product_search.text().strip() or None
        cat_id = self.cmb_cat_filter.currentData()
        rows   = self.db.get_products(search=search, category_id=cat_id)
        self._search_results = list(rows)

        self._tbl_products.setRowCount(len(rows))
        for r, row in enumerate(rows):
            qty = row['stock_quantity']
            cells = [
                row['code'],
                row['name'],
                format_vnd(row['selling_price']),
                format_quantity(qty),
                row['unit'] or "",
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (2, 3):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if c == 3 and qty <= 0:
                    item.setForeground(QColor("#B71C1C"))
                self._tbl_products.setItem(r, c, item)

    # ─────────────────────────────────────────────────────────────
    # CART MANAGEMENT
    # ─────────────────────────────────────────────────────────────
    def _get_selected_product(self):
        row_idx = self._tbl_products.currentRow()
        if row_idx < 0 or row_idx >= len(self._search_results):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn sản phẩm.")
            return None
        return self._search_results[row_idx]

    def _add_to_cart_dbl(self):
        self._add_to_cart_btn()

    def _add_to_cart_btn(self):
        product = self._get_selected_product()
        if not product:
            return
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
        # Check if already in cart
        for item in self._cart:
            if item['product_id'] == product['id']:
                item['quantity'] += qty
                item['subtotal']  = item['quantity'] * item['unit_price']
                self._refresh_cart()
                return

        self._cart.append({
            'product_id':   product['id'],
            'product_name': product['name'],
            'unit':         product['unit'] or "cái",
            'quantity':     qty,
            'unit_price':   price,
            'discount_pct': 0,
            'subtotal':     qty * price,
        })
        self._refresh_cart()

    def _remove_from_cart(self, index):
        if 0 <= index < len(self._cart):
            self._cart.pop(index)
            self._refresh_cart()

    def _clear_cart(self):
        if not self._cart:
            return
        if QMessageBox.question(
            self, "Xóa giỏ hàng", "Xóa tất cả sản phẩm trong giỏ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes:
            self._cart.clear()
            self._refresh_cart()

    def _refresh_cart(self):
        self._tbl_cart.setRowCount(len(self._cart))
        for r, item in enumerate(self._cart):
            cells = [
                item['product_name'],
                item['unit'],
                format_quantity(item['quantity']),
                format_vnd(item['unit_price']),
                format_vnd(item['subtotal']),
            ]
            for c, text in enumerate(cells):
                ti = QTableWidgetItem(text)
                ti.setFlags(ti.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (2, 3, 4):
                    ti.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_cart.setItem(r, c, ti)

            btn_del = QPushButton("✕")
            btn_del.setObjectName("btn_danger")
            btn_del.setFixedSize(32, 26)
            btn_del.setStyleSheet("font-size:11pt;font-weight:bold;border-radius:4px;"
                                  "background-color:#B71C1C;color:white;")
            btn_del.clicked.connect(lambda _, idx=r: self._remove_from_cart(idx))
            self._tbl_cart.setCellWidget(r, 5, btn_del)

        self._update_totals()

    def _update_totals(self):
        subtotal = sum(i['subtotal'] for i in self._cart)
        disc_pct = self.spn_discount.value()
        tax_pct  = self.spn_tax.value()
        disc_amt = subtotal * disc_pct / 100
        after_disc = subtotal - disc_amt
        tax_amt  = after_disc * tax_pct / 100
        total    = after_disc + tax_amt

        self._subtotal = subtotal
        self._total    = total
        self._disc_amt = disc_amt
        self._tax_amt  = tax_amt

        self._lbl_subtotal.setText(format_vnd(subtotal))
        self._lbl_total.setText(format_vnd(total))
        self.spn_paid.setValue(total)
        self._update_change()

    def _update_change(self):
        change = self.spn_paid.value() - self._total
        self._lbl_change.setText(format_vnd(max(0, change)))
        color = "#2E7D32" if change >= 0 else "#B71C1C"
        self._lbl_change.setStyleSheet(
            f"color:{color};font-weight:bold;font-size:11pt;")

    # ─────────────────────────────────────────────────────────────
    # SAVE INVOICE
    # ─────────────────────────────────────────────────────────────
    def _save_invoice(self):
        if not self._cart:
            QMessageBox.warning(self, "Giỏ trống", "Vui lòng thêm sản phẩm vào giỏ hàng.")
            return

        payment_map = {
            "Tiền mặt": "cash",
            "Chuyển khoản": "bank_transfer",
            "Thẻ": "card",
            "Nợ": "debt"
        }
        inv_data = {
            'invoice_number': self.txt_inv_no.text(),
            'customer_id':    self.cmb_customer.currentData(),
            'subtotal':       self._subtotal,
            'discount_pct':   self.spn_discount.value(),
            'discount_amt':   self._disc_amt,
            'tax_pct':        self.spn_tax.value(),
            'tax_amt':        self._tax_amt,
            'total_amount':   self._total,
            'paid_amount':    self.spn_paid.value(),
            'payment_method': payment_map.get(self.cmb_payment.currentText(), "cash"),
            'notes':          self.txt_notes.text().strip(),
        }
        items = [{
            'product_id': i['product_id'],
            'quantity':   i['quantity'],
            'unit_price': i['unit_price'],
            'subtotal':   i['subtotal'],
        } for i in self._cart]

        try:
            self.db.create_invoice(inv_data, items)
            QMessageBox.information(
                self, "Thành công",
                f"✅  Đã lưu hóa đơn {inv_data['invoice_number']}\n"
                f"Tổng tiền: {format_vnd(self._total)}"
            )
            self._new_invoice()
            self.load_history()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu hóa đơn:\n{e}")

    def _new_invoice(self):
        self._cart.clear()
        self._refresh_cart()
        self.txt_inv_no.setText(self.db.generate_invoice_number())
        self.cmb_customer.setCurrentIndex(0)
        self.cmb_payment.setCurrentIndex(0)
        self.spn_discount.setValue(0)
        self.spn_tax.setValue(0)
        self.txt_notes.clear()
        self.txt_product_search.clear()
        self._subtotal = 0
        self._total    = 0
        self._disc_amt = 0
        self._tax_amt  = 0

    # ─────────────────────────────────────────────────────────────
    # HISTORY
    # ─────────────────────────────────────────────────────────────
    def load_history(self):
        search = self.txt_hist_search.text().strip() if hasattr(self, 'txt_hist_search') else None
        rows   = self.db.get_invoices(search=search or None)
        self._hist_rows = list(rows)

        self._tbl_hist.setRowCount(len(rows))
        payment_labels = {
            "cash": "Tiền mặt", "bank_transfer": "Chuyển khoản",
            "card": "Thẻ",      "debt": "Nợ"
        }
        for r, row in enumerate(rows):
            cells = [
                row['invoice_number'],
                row['customer_name'],
                format_vnd(row['total_amount']),
                format_vnd(row['paid_amount']),
                payment_labels.get(row['payment_method'], row['payment_method']),
                format_date(row['created_at']),
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (2, 3):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl_hist.setItem(r, c, item)

        if hasattr(self, '_lbl_hist_count'):
            self._lbl_hist_count.setText(f"Tổng {len(rows)} hóa đơn")

    def _view_invoice_detail(self):
        row_idx = self._tbl_hist.currentRow()
        if row_idx < 0 or row_idx >= len(self._hist_rows):
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn hóa đơn.")
            return
        inv_id = self._hist_rows[row_idx]['id']
        inv, items = self.db.get_invoice_detail(inv_id)
        if not inv:
            return

        dlg = InvoiceDetailDialog(self, inv, items)
        dlg.exec()


# ─── Invoice Detail Dialog ────────────────────────────────────────────────────
class InvoiceDetailDialog(QDialog):
    def __init__(self, parent, inv, items):
        super().__init__(parent)
        self.setWindowTitle(f"Chi tiết hóa đơn — {inv['invoice_number']}")
        self.setMinimumWidth(580)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # Header info
        payment_labels = {
            "cash": "Tiền mặt", "bank_transfer": "Chuyển khoản",
            "card": "Thẻ",      "debt": "Nợ"
        }
        info = (
            f"<b>Số HĐ:</b> {inv['invoice_number']}&nbsp;&nbsp;&nbsp;"
            f"<b>Ngày:</b> {format_date(inv['created_at'])}<br>"
            f"<b>Khách hàng:</b> {inv['customer_name']}"
            + (f"  —  {inv['customer_phone']}" if inv['customer_phone'] else "") + "<br>"
            f"<b>Thanh toán:</b> {payment_labels.get(inv['payment_method'], inv['payment_method'])}"
            + (f"&nbsp;&nbsp;<b>Ghi chú:</b> {inv['notes']}" if inv['notes'] else "")
        )
        lbl_info = QLabel(info)
        lbl_info.setWordWrap(True)
        lbl_info.setStyleSheet("background:#F5F5F5;padding:10px;border-radius:5px;")
        layout.addWidget(lbl_info)

        # Items table
        tbl = QTableWidget()
        tbl.setColumnCount(5)
        tbl.setHorizontalHeaderLabels(["Sản phẩm", "ĐVT", "SL", "Đơn giá", "Thành tiền"])
        tbl.setRowCount(len(items))
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.verticalHeader().setVisible(False)
        tbl.setAlternatingRowColors(True)
        h = tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        for r, item in enumerate(items):
            cells = [
                item['product_name'],
                item['unit'] or "",
                format_quantity(item['quantity']),
                format_vnd(item['unit_price']),
                format_vnd(item['subtotal']),
            ]
            for c, text in enumerate(cells):
                ti = QTableWidgetItem(text)
                ti.setFlags(ti.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c in (2, 3, 4):
                    ti.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                tbl.setItem(r, c, ti)
        layout.addWidget(tbl)

        # Totals
        totals_txt = (
            f"<table style='width:100%;'>"
            f"<tr><td>Tạm tính:</td><td align='right'>{format_vnd(inv['subtotal'])}</td></tr>"
            f"<tr><td>Giảm giá ({inv['discount_pct']:.0f}%):</td><td align='right'>-{format_vnd(inv['discount_amt'])}</td></tr>"
            f"<tr><td>Thuế VAT ({inv['tax_pct']:.0f}%):</td><td align='right'>{format_vnd(inv['tax_amt'])}</td></tr>"
            f"<tr><td><b>Tổng cộng:</b></td><td align='right'><b>{format_vnd(inv['total_amount'])}</b></td></tr>"
            f"<tr><td>Đã trả:</td><td align='right'>{format_vnd(inv['paid_amount'])}</td></tr>"
            f"</table>"
        )
        lbl_totals = QLabel(totals_txt)
        lbl_totals.setStyleSheet("background:#EEF2F7;padding:8px;border-radius:5px;")
        layout.addWidget(lbl_totals)

        btn_close = QPushButton("Đóng")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)
