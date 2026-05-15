# ui/report_widget.py – Reports, charts and export (PDF / Excel)
import os
from datetime import datetime, date
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDateEdit,
    QTabWidget, QGroupBox, QFrame, QFileDialog, QSplitter,
    QScrollArea, QSpinBox
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QFont

from helpers import format_vnd, format_quantity, format_date

MONTH_VN = {
    "01": "Thang 1",  "02": "Thang 2",  "03": "Thang 3",
    "04": "Thang 4",  "05": "Thang 5",  "06": "Thang 6",
    "07": "Thang 7",  "08": "Thang 8",  "09": "Thang 9",
    "10": "Thang 10", "11": "Thang 11", "12": "Thang 12",
}


def _sep():
    f = QFrame(); f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet("color:#DDE1E7;"); return f


def _section(text):
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "font-size:11pt;font-weight:bold;color:#0F2D57;margin-top:8px;margin-bottom:2px;")
    return lbl


def _make_table(headers, col_modes=None):
    tbl = QTableWidget()
    tbl.setColumnCount(len(headers))
    tbl.setHorizontalHeaderLabels(headers)
    tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    tbl.setAlternatingRowColors(True)
    tbl.verticalHeader().setVisible(False)
    tbl.setShowGrid(True)
    h = tbl.horizontalHeader()
    modes = col_modes or {}
    for ci in range(len(headers)):
        mode = modes.get(ci, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(ci, mode)
    return tbl


# ─── Date-range picker bar ────────────────────────────────────────────────────
class _DateRangeBar(QWidget):
    def __init__(self, parent=None, on_change=None):
        super().__init__(parent)
        self._on_change = on_change
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        # Quick presets
        self.cmb_preset = QComboBox()
        self.cmb_preset.setMinimumWidth(160)
        self.cmb_preset.addItems([
            "Hôm nay", "7 ngày qua", "30 ngày qua",
            "Tháng này", "Tháng trước", "Năm nay", "Tùy chọn"
        ])
        self.cmb_preset.currentIndexChanged.connect(self._apply_preset)

        self.dt_from = QDateEdit(calendarPopup=True)
        self.dt_from.setDisplayFormat("dd/MM/yyyy")
        self.dt_from.setDate(QDate.currentDate().addDays(-30))

        self.dt_to = QDateEdit(calendarPopup=True)
        self.dt_to.setDisplayFormat("dd/MM/yyyy")
        self.dt_to.setDate(QDate.currentDate())

        btn_apply = QPushButton("🔍  Xem báo cáo")
        btn_apply.setObjectName("btn_success")
        btn_apply.clicked.connect(self._fire)

        lay.addWidget(QLabel("Khoảng thời gian:"))
        lay.addWidget(self.cmb_preset)
        lay.addWidget(QLabel("Từ:"))
        lay.addWidget(self.dt_from)
        lay.addWidget(QLabel("Đến:"))
        lay.addWidget(self.dt_to)
        lay.addWidget(btn_apply)
        lay.addStretch()

        self._apply_preset()

    def _apply_preset(self):
        today = QDate.currentDate()
        idx   = self.cmb_preset.currentIndex()
        if idx == 0:   # Today
            self.dt_from.setDate(today); self.dt_to.setDate(today)
        elif idx == 1: # 7 days
            self.dt_from.setDate(today.addDays(-6)); self.dt_to.setDate(today)
        elif idx == 2: # 30 days
            self.dt_from.setDate(today.addDays(-29)); self.dt_to.setDate(today)
        elif idx == 3: # This month
            self.dt_from.setDate(QDate(today.year(), today.month(), 1))
            self.dt_to.setDate(today)
        elif idx == 4: # Last month
            first = QDate(today.year(), today.month(), 1).addMonths(-1)
            last  = QDate(today.year(), today.month(), 1).addDays(-1)
            self.dt_from.setDate(first); self.dt_to.setDate(last)
        elif idx == 5: # This year
            self.dt_from.setDate(QDate(today.year(), 1, 1))
            self.dt_to.setDate(today)
        # idx == 6 → custom, don't auto-change dates
        enabled = idx == 6
        self.dt_from.setEnabled(enabled)
        self.dt_to.setEnabled(enabled)

    def _fire(self):
        if self._on_change:
            self._on_change()

    @property
    def from_date(self): return self.dt_from.date().toString("yyyy-MM-dd")
    @property
    def to_date(self):   return self.dt_to.date().toString("yyyy-MM-dd")
    @property
    def from_display(self): return self.dt_from.date().toString("dd/MM/yyyy")
    @property
    def to_display(self):   return self.dt_to.date().toString("dd/MM/yyyy")


# ─── Export helper ────────────────────────────────────────────────────────────
def _ask_save(parent, default_name, file_filter):
    path, _ = QFileDialog.getSaveFileName(
        parent, "Lưu file", str(Path.home() / default_name), file_filter)
    return path or None


# ══════════════════════════════════════════════════════════════════════════════
# MAIN REPORT WIDGET
# ══════════════════════════════════════════════════════════════════════════════
class ReportWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        title = QLabel("📊  Báo cáo & Thống kê")
        title.setObjectName("page_title")
        root.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_revenue_tab(),   "💰  Doanh thu")
        tabs.addTab(self._build_products_tab(),  "📦  Sản phẩm bán chạy")
        tabs.addTab(self._build_repairs_tab(),   "🔧  Sửa chữa")
        tabs.addTab(self._build_inventory_tab(), "🗄️   Tồn kho")
        tabs.addTab(self._build_customers_tab(), "👥  Khách hàng")
        root.addWidget(tabs)

    # ── TAB 1: Revenue ────────────────────────────────────────────
    def _build_revenue_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        self._rev_bar = _DateRangeBar(w, self._load_revenue)
        lay.addWidget(self._rev_bar)
        lay.addWidget(_sep())

        # Summary cards row
        cards = QHBoxLayout()
        self._rev_total_lbl   = self._stat_mini("Tổng doanh thu", "0 VND", "#1565C0")
        self._rev_invoices_lbl= self._stat_mini("Số hóa đơn",     "0",     "#2E7D32")
        self._rev_avg_lbl     = self._stat_mini("Trung bình/HĐ",  "0 VND", "#E65100")
        cards.addWidget(self._rev_total_lbl)
        cards.addWidget(self._rev_invoices_lbl)
        cards.addWidget(self._rev_avg_lbl)
        lay.addLayout(cards)

        # Daily table
        lay.addWidget(_section("Doanh thu theo ngày"))
        self._tbl_day = _make_table(
            ["Ngày", "Số hóa đơn", "Doanh thu"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.ResizeToContents,
             2: QHeaderView.ResizeMode.Stretch})
        self._tbl_day.setMaximumHeight(220)
        lay.addWidget(self._tbl_day)

        # Monthly table
        lay.addWidget(_section("Doanh thu theo tháng"))
        self._tbl_month = _make_table(
            ["Tháng", "Số hóa đơn", "Doanh thu", "Giảm giá"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.ResizeToContents,
             2: QHeaderView.ResizeMode.Stretch,
             3: QHeaderView.ResizeMode.ResizeToContents})
        self._tbl_month.setMaximumHeight(200)
        lay.addWidget(self._tbl_month)

        # Export buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_pdf  = QPushButton("📄  Xuất PDF")
        btn_xlsx = QPushButton("📊  Xuất Excel")
        btn_pdf.clicked.connect(self._export_revenue_pdf)
        btn_xlsx.clicked.connect(self._export_revenue_xlsx)
        btn_row.addWidget(btn_pdf); btn_row.addWidget(btn_xlsx)
        lay.addLayout(btn_row)

        self._load_revenue()
        return w

    def _load_revenue(self):
        fd = self._rev_bar.from_date; td = self._rev_bar.to_date
        year = self._rev_bar.dt_from.date().year()

        self._rows_day   = list(self.db.report_revenue_by_day(fd, td))
        self._rows_month = list(self.db.report_revenue_by_month(year))

        total_rev  = sum(r['revenue'] or 0        for r in self._rows_day)
        total_inv  = sum(r['invoice_count'] or 0  for r in self._rows_day)
        avg        = (total_rev / total_inv) if total_inv else 0

        self._update_mini(self._rev_total_lbl,    format_vnd(total_rev))
        self._update_mini(self._rev_invoices_lbl, str(total_inv))
        self._update_mini(self._rev_avg_lbl,       format_vnd(avg))

        # Daily table
        self._tbl_day.setRowCount(len(self._rows_day))
        for r, row in enumerate(self._rows_day):
            self._set_row(self._tbl_day, r, [
                row['day'],
                str(row['invoice_count'] or 0),
                format_vnd(row['revenue'] or 0),
            ], right_cols=[2])

        # Monthly table
        self._tbl_month.setRowCount(len(self._rows_month))
        for r, row in enumerate(self._rows_month):
            self._set_row(self._tbl_month, r, [
                MONTH_VN.get(row['month'], row['month']),
                str(row['invoice_count'] or 0),
                format_vnd(row['revenue']        or 0),
                format_vnd(row['total_discount'] or 0),
            ], right_cols=[2, 3])

    def _export_revenue_pdf(self):
        path = _ask_save(self, "bao_cao_doanh_thu.pdf", "PDF (*.pdf)")
        if not path: return
        try:
            from export_engine import export_revenue_pdf
            export_revenue_pdf(
                self._rows_day, self._rows_month,
                self._rev_bar.from_display, self._rev_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))

    def _export_revenue_xlsx(self):
        path = _ask_save(self, "bao_cao_doanh_thu.xlsx", "Excel (*.xlsx)")
        if not path: return
        try:
            from export_engine import export_revenue_xlsx
            export_revenue_xlsx(
                self._rows_day, self._rows_month,
                self._rev_bar.from_display, self._rev_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Excel", str(e))

    # ── TAB 2: Top Products ───────────────────────────────────────
    def _build_products_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        bar = QHBoxLayout()
        self._prod_bar   = _DateRangeBar(w, self._load_products)
        self._prod_limit = QSpinBox()
        self._prod_limit.setRange(5, 100); self._prod_limit.setValue(20)
        self._prod_limit.setSuffix(" san pham")
        bar.addWidget(self._prod_bar, 1)
        bar.addWidget(QLabel("Top:"))
        bar.addWidget(self._prod_limit)
        lay.addLayout(bar)
        lay.addWidget(_sep())

        self._tbl_prod = _make_table(
            ["#", "Mã SP", "Tên sản phẩm", "Danh mục", "ĐVT", "Số lượng bán", "Doanh thu"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.ResizeToContents,
             2: QHeaderView.ResizeMode.Stretch,
             3: QHeaderView.ResizeMode.ResizeToContents,
             4: QHeaderView.ResizeMode.ResizeToContents,
             5: QHeaderView.ResizeMode.ResizeToContents,
             6: QHeaderView.ResizeMode.ResizeToContents})
        lay.addWidget(self._tbl_prod)

        self._lbl_prod_total = QLabel()
        self._lbl_prod_total.setStyleSheet("color:#546E7A;font-size:9pt;")
        lay.addWidget(self._lbl_prod_total)

        btn_row = QHBoxLayout(); btn_row.addStretch()
        bp = QPushButton("📄  Xuất PDF")
        bx = QPushButton("📊  Xuất Excel")
        bp.clicked.connect(self._export_products_pdf)
        bx.clicked.connect(self._export_products_xlsx)
        btn_row.addWidget(bp); btn_row.addWidget(bx)
        lay.addLayout(btn_row)

        self._load_products()
        return w

    def _load_products(self):
        fd    = self._prod_bar.from_date; td = self._prod_bar.to_date
        limit = self._prod_limit.value()
        self._rows_prod = list(self.db.report_top_products(fd, td, limit))
        self._tbl_prod.setRowCount(len(self._rows_prod))
        total_rev = 0
        for r, row in enumerate(self._rows_prod):
            rev = row['total_revenue'] or 0; total_rev += rev
            self._set_row(self._tbl_prod, r, [
                str(r + 1), row['code'], row['name'],
                row['category_name'] or "",
                row['unit'] or "",
                format_quantity(row['total_qty'] or 0),
                format_vnd(rev),
            ], right_cols=[5, 6])
        self._lbl_prod_total.setText(
            f"{len(self._rows_prod)} san pham  |  Tong doanh thu: {format_vnd(total_rev)}")

    def _export_products_pdf(self):
        path = _ask_save(self, "san_pham_ban_chay.pdf", "PDF (*.pdf)")
        if not path: return
        try:
            from export_engine import export_top_products_pdf
            export_top_products_pdf(
                self._rows_prod,
                self._prod_bar.from_display, self._prod_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))

    def _export_products_xlsx(self):
        path = _ask_save(self, "san_pham_ban_chay.xlsx", "Excel (*.xlsx)")
        if not path: return
        try:
            from export_engine import export_top_products_xlsx
            export_top_products_xlsx(
                self._rows_prod,
                self._prod_bar.from_display, self._prod_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Excel", str(e))

    # ── TAB 3: Repairs ────────────────────────────────────────────
    def _build_repairs_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        self._rep_bar = _DateRangeBar(w, self._load_repairs)
        lay.addWidget(self._rep_bar)
        lay.addWidget(_sep())

        # Summary cards
        cards = QHBoxLayout()
        self._rep_total_lbl  = self._stat_mini("Tổng phiếu",       "0",     "#0D47A1")
        self._rep_done_lbl   = self._stat_mini("Đã bàn giao",       "0",     "#2E7D32")
        self._rep_rev_lbl    = self._stat_mini("Tổng doanh thu",    "0 VND", "#E65100")
        self._rep_labor_lbl  = self._stat_mini("Tiền công",         "0 VND", "#6A1B9A")
        cards.addWidget(self._rep_total_lbl)
        cards.addWidget(self._rep_done_lbl)
        cards.addWidget(self._rep_rev_lbl)
        cards.addWidget(self._rep_labor_lbl)
        lay.addLayout(cards)

        lay.addWidget(_section("Phân loại theo loại xe"))
        self._tbl_rep_type = _make_table(
            ["Loại xe", "Số phiếu", "Doanh thu"],
            {0: QHeaderView.ResizeMode.Stretch,
             1: QHeaderView.ResizeMode.ResizeToContents,
             2: QHeaderView.ResizeMode.ResizeToContents})
        self._tbl_rep_type.setMaximumHeight(120)
        lay.addWidget(self._tbl_rep_type)

        lay.addWidget(_section("Dịch vụ sử dụng nhiều nhất"))
        self._tbl_top_svc = _make_table(
            ["#", "Tên dịch vụ", "Số lần", "Tổng thu"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.Stretch,
             2: QHeaderView.ResizeMode.ResizeToContents,
             3: QHeaderView.ResizeMode.ResizeToContents})
        lay.addWidget(self._tbl_top_svc)

        btn_row = QHBoxLayout(); btn_row.addStretch()
        bp = QPushButton("📄  Xuất PDF")
        bx = QPushButton("📊  Xuất Excel")
        bp.clicked.connect(self._export_repair_pdf)
        bx.clicked.connect(self._export_repair_xlsx)
        btn_row.addWidget(bp); btn_row.addWidget(bx)
        lay.addLayout(btn_row)

        self._load_repairs()
        return w

    def _load_repairs(self):
        fd = self._rep_bar.from_date; td = self._rep_bar.to_date
        self._rep_summary    = self.db.report_repair_summary(fd, td)
        self._rep_by_type    = list(self.db.report_repair_by_type(fd, td))
        self._rep_top_svcs   = list(self.db.report_top_services(fd, td, 15))

        s = self._rep_summary
        if s:
            self._update_mini(self._rep_total_lbl,  str(s['total_orders'] or 0))
            self._update_mini(self._rep_done_lbl,   str(s['delivered']    or 0))
            self._update_mini(self._rep_rev_lbl,    format_vnd(s['total_revenue'] or 0))
            self._update_mini(self._rep_labor_lbl,  format_vnd(s['labor_revenue'] or 0))

        VL = {"bicycle": "Xe đạp", "motorbike": "Xe máy"}
        self._tbl_rep_type.setRowCount(len(self._rep_by_type))
        for r, row in enumerate(self._rep_by_type):
            self._set_row(self._tbl_rep_type, r, [
                VL.get(row['vehicle_type'], row['vehicle_type']),
                str(row['total'] or 0),
                format_vnd(row['revenue'] or 0),
            ], right_cols=[1, 2])

        self._tbl_top_svc.setRowCount(len(self._rep_top_svcs))
        for r, row in enumerate(self._rep_top_svcs):
            self._set_row(self._tbl_top_svc, r, [
                str(r + 1), row['service_name'],
                str(row['usage_count'] or 0),
                format_vnd(row['total_revenue'] or 0),
            ], right_cols=[2, 3])

    def _export_repair_pdf(self):
        path = _ask_save(self, "bao_cao_sua_chua.pdf", "PDF (*.pdf)")
        if not path: return
        try:
            from export_engine import export_repair_pdf
            export_repair_pdf(
                self._rep_summary, self._rep_by_type, self._rep_top_svcs,
                self._rep_bar.from_display, self._rep_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))

    def _export_repair_xlsx(self):
        path = _ask_save(self, "bao_cao_sua_chua.xlsx", "Excel (*.xlsx)")
        if not path: return
        try:
            from export_engine import export_repair_xlsx
            export_repair_xlsx(
                self._rep_summary, self._rep_by_type, self._rep_top_svcs,
                self._rep_bar.from_display, self._rep_bar.to_display, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Excel", str(e))

    # ── TAB 4: Inventory ─────────────────────────────────────────
    def _build_inventory_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.addWidget(_section("Giá trị hàng tồn kho hiện tại"))
        hdr.addStretch()
        btn_refresh = QPushButton("🔄  Làm mới")
        btn_refresh.setObjectName("btn_secondary")
        btn_refresh.clicked.connect(self._load_inventory)
        hdr.addWidget(btn_refresh)
        lay.addLayout(hdr)

        # Summary cards
        cards = QHBoxLayout()
        self._inv_items_lbl = self._stat_mini("Tong mat hang", "0",     "#1565C0")
        self._inv_cost_lbl  = self._stat_mini("GT nhap kho",   "0 VND", "#2E7D32")
        self._inv_sell_lbl  = self._stat_mini("GT Bán ra",     "0 VND", "#E65100")
        cards.addWidget(self._inv_items_lbl)
        cards.addWidget(self._inv_cost_lbl)
        cards.addWidget(self._inv_sell_lbl)
        lay.addLayout(cards)
        lay.addWidget(_sep())

        self._tbl_inv = _make_table(
            ["#", "Mã SP", "Tên sản phẩm", "Danh mục", "ĐVT",
             "Tồn kho", "Giá nhập", "GT Nhập", "GT Bán"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.ResizeToContents,
             2: QHeaderView.ResizeMode.Stretch,
             3: QHeaderView.ResizeMode.ResizeToContents,
             4: QHeaderView.ResizeMode.ResizeToContents,
             5: QHeaderView.ResizeMode.ResizeToContents,
             6: QHeaderView.ResizeMode.ResizeToContents,
             7: QHeaderView.ResizeMode.ResizeToContents,
             8: QHeaderView.ResizeMode.ResizeToContents})
        lay.addWidget(self._tbl_inv)

        btn_row = QHBoxLayout(); btn_row.addStretch()
        bp = QPushButton("📄  Xuất PDF")
        bx = QPushButton("📊  Xuất Excel")
        bp.clicked.connect(self._export_inv_pdf)
        bx.clicked.connect(self._export_inv_xlsx)
        btn_row.addWidget(bp); btn_row.addWidget(bx)
        lay.addLayout(btn_row)

        self._load_inventory()
        return w

    def _load_inventory(self):
        self._rows_inv = list(self.db.report_inventory_value())
        self._tbl_inv.setRowCount(len(self._rows_inv))
        total_cost = 0; total_sell = 0
        for r, row in enumerate(self._rows_inv):
            cv = row['cost_value'] or 0; sv = row['sell_value'] or 0
            total_cost += cv; total_sell += sv
            self._set_row(self._tbl_inv, r, [
                str(r + 1), row['code'], row['name'],
                row['category_name'] or "",
                row['unit'] or "",
                format_quantity(row['quantity'] or 0),
                format_vnd(row['purchase_price'] or 0),
                format_vnd(cv), format_vnd(sv),
            ], right_cols=[5, 6, 7, 8])
        self._update_mini(self._inv_items_lbl, str(len(self._rows_inv)))
        self._update_mini(self._inv_cost_lbl,  format_vnd(total_cost))
        self._update_mini(self._inv_sell_lbl,  format_vnd(total_sell))

    def _export_inv_pdf(self):
        path = _ask_save(self, "bao_cao_ton_kho.pdf", "PDF (*.pdf)")
        if not path: return
        try:
            from export_engine import export_inventory_pdf
            export_inventory_pdf(self._rows_inv, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất PDF", str(e))

    def _export_inv_xlsx(self):
        path = _ask_save(self, "bao_cao_ton_kho.xlsx", "Excel (*.xlsx)")
        if not path: return
        try:
            from export_engine import export_inventory_xlsx
            export_inventory_xlsx(self._rows_inv, path)
            self._open_file(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Excel", str(e))

    # ── TAB 5: Top Customers ─────────────────────────────────────
    def _build_customers_tab(self):
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        bar = QHBoxLayout()
        self._cust_bar   = _DateRangeBar(w, self._load_customers)
        self._cust_limit = QSpinBox()
        self._cust_limit.setRange(5, 100); self._cust_limit.setValue(20)
        self._cust_limit.setSuffix(" khach")
        bar.addWidget(self._cust_bar, 1)
        bar.addWidget(QLabel("Top:"))
        bar.addWidget(self._cust_limit)
        lay.addLayout(bar)
        lay.addWidget(_sep())

        self._tbl_cust = _make_table(
            ["#", "Khách hàng", "Điện thoại",
             "Số hóa đơn", "Tổng chi tiêu", "Trung bình/HĐ"],
            {0: QHeaderView.ResizeMode.ResizeToContents,
             1: QHeaderView.ResizeMode.Stretch,
             2: QHeaderView.ResizeMode.ResizeToContents,
             3: QHeaderView.ResizeMode.ResizeToContents,
             4: QHeaderView.ResizeMode.ResizeToContents,
             5: QHeaderView.ResizeMode.ResizeToContents})
        lay.addWidget(self._tbl_cust)

        self._lbl_cust_info = QLabel()
        self._lbl_cust_info.setStyleSheet("color:#546E7A;font-size:9pt;")
        lay.addWidget(self._lbl_cust_info)

        self._load_customers()
        return w

    def _load_customers(self):
        fd    = self._cust_bar.from_date; td = self._cust_bar.to_date
        limit = self._cust_limit.value()
        rows  = list(self.db.report_top_customers(fd, td, limit))
        self._tbl_cust.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self._set_row(self._tbl_cust, r, [
                str(r + 1),
                row['customer_name'] or "Khách lẻ",
                row['phone']         or "",
                str(row['invoice_count'] or 0),
                format_vnd(row['total_spent'] or 0),
                format_vnd(row['avg_order']   or 0),
            ], right_cols=[3, 4, 5])
        self._lbl_cust_info.setText(f"Hien thi top {len(rows)} khach hang")

    # ── Shared helpers ────────────────────────────────────────────
    def _stat_mini(self, label, value, color):
        card = QFrame()
        card.setObjectName("stat_card")
        vl = QVBoxLayout(card)
        vl.setSpacing(4)
        lbl_l = QLabel(label); lbl_l.setObjectName("stat_label")
        lbl_v = QLabel(value)
        lbl_v.setStyleSheet(
            f"font-size:13pt;font-weight:bold;color:{color};")
        lbl_v.setObjectName(f"_stat_val_{label}")
        vl.addWidget(lbl_l); vl.addWidget(lbl_v)
        return card

    def _update_mini(self, card, text):
        for lbl in card.findChildren(QLabel):
            if lbl.objectName().startswith("_stat_val_"):
                lbl.setText(text); return

    def _set_row(self, tbl, row_idx, values, right_cols=None):
        right_cols = right_cols or []
        for ci, text in enumerate(values):
            item = QTableWidgetItem(text)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if ci in right_cols:
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            tbl.setItem(row_idx, ci, item)

    def _open_file(self, path):
        """Open exported file with the OS default application."""
        import subprocess, sys
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
            QMessageBox.information(
                self, "Xuất thành công",
                f"Da luu va mo file:\n{path}")
        except Exception:
            QMessageBox.information(
                self, "Xuất thành công",
                f"Da luu file tai:\n{path}")
