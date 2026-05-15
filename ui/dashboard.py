# ui/dashboard.py – Dashboard tổng quan
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from helpers import format_vnd, format_date


# ─── Thẻ thống kê ────────────────────────────────────────────────────────────
def _make_stat_card(label: str, value: str, color: str = "#1C3461",
                    icon_text: str = "", icon_color: str = "#2563EB"):
    """Tạo thẻ thống kê có icon text (Unicode/emoji) + nhãn + số liệu."""
    card = QFrame()
    card.setObjectName("stat_card")
    layout = QVBoxLayout(card)
    layout.setSpacing(4)
    layout.setContentsMargins(14, 12, 14, 14)

    # Icon dòng trên
    if icon_text:
        lbl_icon = QLabel(icon_text)
        lbl_icon.setStyleSheet(
            f"font-size:22pt; color:{icon_color}; border:none; background:transparent;")
        lbl_icon.setFixedHeight(36)
        layout.addWidget(lbl_icon)

    lbl_text = QLabel(label)
    lbl_text.setObjectName("stat_label")
    lbl_text.setStyleSheet("border:none; background:transparent;")

    lbl_val = QLabel(value)
    lbl_val.setObjectName("stat_value")
    lbl_val.setStyleSheet(
        f"font-size:18pt; font-weight:bold; color:{color};"
        "border:none; background:transparent;")
    lbl_val.setWordWrap(True)

    layout.addWidget(lbl_text)
    layout.addWidget(lbl_val)
    return card


class DashboardWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(14)
        root.setContentsMargins(0, 0, 0, 0)

        title = QLabel("Tong quan")
        title.setObjectName("page_title")
        root.addWidget(title)

        # ── 8 thẻ thống kê, 4 cột x 2 hàng ─────────────────────
        self._grid = QGridLayout()
        self._grid.setSpacing(12)

        # Hàng 1: Doanh thu & Hóa đơn
        self._card_today_rev = _make_stat_card(
            "Doanh thu hom nay", "0 d",
            color="#1C3461", icon_text="💰", icon_color="#2563EB")
        self._card_month_rev = _make_stat_card(
            "Doanh thu thang nay", "0 d",
            color="#15803D", icon_text="📈", icon_color="#16A34A")
        self._card_today_inv = _make_stat_card(
            "Hoa don hom nay", "0",
            color="#C2410C", icon_text="🧾", icon_color="#EA580C")
        self._card_products  = _make_stat_card(
            "Tong san pham", "0",
            color="#6D28D9", icon_text="📦", icon_color="#7C3AED")

        # Hàng 2: Khách hàng & Sửa chữa
        self._card_customers = _make_stat_card(
            "Khach hang", "0",
            color="#0E7490", icon_text="👥", icon_color="#0891B2")
        self._card_low_stock = _make_stat_card(
            "Hang sap het", "0",
            color="#B91C1C", icon_text="⚠️", icon_color="#DC2626")
        self._card_repairs   = _make_stat_card(
            "Phieu dang sua", "0",
            color="#C2410C", icon_text="🔧", icon_color="#EA580C")
        self._card_rep_today = _make_stat_card(
            "Tiep nhan hom nay", "0",
            color="#1C3461", icon_text="📥", icon_color="#2563EB")

        cards = [
            (self._card_today_rev, 0, 0),
            (self._card_month_rev, 0, 1),
            (self._card_today_inv, 0, 2),
            (self._card_products,  0, 3),
            (self._card_customers, 1, 0),
            (self._card_low_stock, 1, 1),
            (self._card_repairs,   1, 2),
            (self._card_rep_today, 1, 3),
        ]
        for card, row, col in cards:
            self._grid.addWidget(card, row, col)

        root.addLayout(self._grid)

        # ── Hóa đơn gần đây ──────────────────────────────────────
        lbl_recent = QLabel("Hoa don gan day")
        lbl_recent.setStyleSheet(
            "font-size:11pt; font-weight:bold; color:#1C3461; margin-top:6px;")
        root.addWidget(lbl_recent)

        self._tbl = QTableWidget()
        self._tbl.setColumnCount(4)
        self._tbl.setHorizontalHeaderLabels(
            ["So hoa don", "Khach hang", "Tong tien", "Thoi gian"])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        hdr = self._tbl.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self._tbl.setMaximumHeight(230)
        root.addWidget(self._tbl)
        root.addStretch()

    # ─── Làm mới dữ liệu ─────────────────────────────────────────
    def refresh(self):
        stats = self.db.get_dashboard_stats()

        def _set_val(card, text):
            for lbl in card.findChildren(QLabel):
                if lbl.objectName() == "stat_value":
                    lbl.setText(text)
                    return

        _set_val(self._card_today_rev, format_vnd(stats['today_revenue']))
        _set_val(self._card_month_rev, format_vnd(stats['month_revenue']))
        _set_val(self._card_today_inv, str(stats['today_invoices']))
        _set_val(self._card_products,  str(stats['total_products']))
        _set_val(self._card_customers, str(stats['total_customers']))
        _set_val(self._card_repairs,   str(stats.get('active_repairs', 0)))
        _set_val(self._card_rep_today, str(stats.get('today_repairs', 0)))

        # Thẻ hàng sắp hết — đổi màu khi có vấn đề
        low = stats['low_stock_count']
        _set_val(self._card_low_stock, str(low))
        for lbl in self._card_low_stock.findChildren(QLabel):
            if lbl.objectName() == "stat_value":
                lbl.setStyleSheet(
                    f"font-size:18pt; font-weight:bold; "
                    f"color:{'#B91C1C' if low > 0 else '#15803D'};"
                    "border:none; background:transparent;")

        # Bảng hóa đơn gần đây
        rows = stats.get('recent_invoices', [])
        self._tbl.setRowCount(len(rows))
        for r, row in enumerate(rows):
            cells = [
                row['invoice_number'],
                row['customer_name'],
                format_vnd(row['total_amount']),
                format_date(row['created_at']),
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 2:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl.setItem(r, c, item)
