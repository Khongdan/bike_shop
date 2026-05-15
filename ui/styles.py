# ui/styles.py – Giao diện sáng rõ, không dùng emoji trong CSS

STYLE = """
/* ══ Nền tổng thể ══════════════════════════════════════════════ */
QMainWindow, QWidget {
    background-color: #EFF2F7;
    color: #1A2233;
    font-size: 10pt;
    font-family: "Segoe UI", "Noto Sans", "Liberation Sans", Arial, sans-serif;
}

/* ══ Sidebar ════════════════════════════════════════════════════ */
#sidebar {
    background-color: #1C3461;
    min-width: 218px;
    max-width: 218px;
    border-right: 1px solid #162A50;
}
#app_title {
    color: #727272;
    font-size: 12pt;
    font-weight: bold;
    padding: 18px 14px 2px 16px;
}
#app_subtitle {
    color: #8FB8DC;
    font-size: 8.5pt;
    padding: 0 14px 12px 16px;
}
#sidebar_divider {
    background-color: rgba(255,255,255,0.10);
    max-height: 1px;
    margin: 0 10px 6px 10px;
}
#section_label {
    color: #5D9CC8;
    font-size: 7.5pt;
    font-weight: bold;
    padding: 10px 14px 2px 16px;
    letter-spacing: 1.2px;
}

/* ── Nav buttons ────────────────────────────────────────────── */
QPushButton#nav_btn {
    background-color: transparent;
    color: #B0CCEB;
    border: none;
    text-align: left;
    padding: 9px 12px 9px 18px;
    font-size: 9.5pt;
    border-radius: 0;
    border-left: 3px solid transparent;
    min-height: 0;
    min-width: 0;
}
QPushButton#nav_btn:hover {
    background-color: rgba(255,255,255,0.07);
    color: #FFFFFF;
}
QPushButton#nav_btn:checked {
    background-color: rgba(255,255,255,0.12);
    color: #FFFFFF;
    border-left: 3px solid #4DA8FF;
    font-weight: bold;
}

/* ══ Tiêu đề trang ══════════════════════════════════════════════ */
#page_title {
    font-size: 15pt;
    font-weight: bold;
    color: #1C3461;
    padding: 0 0 10px 0;
}

/* ══ Thẻ thống kê ════════════════════════════════════════════════ */
#stat_card {
    background-color: #FFFFFF;
    border-radius: 10px;
    border: 1px solid #D8DFE9;
    padding: 14px 16px;
}
#stat_label {
    color: #6B7A90;
    font-size: 9pt;
}
#stat_value {
    font-size: 18pt;
    font-weight: bold;
    color: #1C3461;
    margin-top: 4px;
}

/* ══ Nút bấm ════════════════════════════════════════════════════ */
QPushButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    padding: 7px 18px;
    border-radius: 6px;
    font-size: 9.5pt;
    font-weight: bold;
    min-width: 80px;
    min-height: 0;
}
QPushButton:hover   { background-color: #1D4ED8; }
QPushButton:pressed { background-color: #1E40AF; }
QPushButton:disabled { background-color: #C5CDD8; color: #8A95A3; }

QPushButton#btn_success         { background-color: #16A34A; }
QPushButton#btn_success:hover   { background-color: #15803D; }

QPushButton#btn_danger          { background-color: #DC2626; }
QPushButton#btn_danger:hover    { background-color: #B91C1C; }

QPushButton#btn_warning         { background-color: #EA580C; }
QPushButton#btn_warning:hover   { background-color: #C2410C; }

QPushButton#btn_secondary         { background-color: #64748B; }
QPushButton#btn_secondary:hover   { background-color: #475569; }

QPushButton#btn_small {
    padding: 4px 10px;
    font-size: 9pt;
    min-width: 50px;
    border-radius: 5px;
}

/* ══ Bảng dữ liệu ═══════════════════════════════════════════════ */
QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #D8DFE9;
    border-radius: 8px;
    gridline-color: #EEF1F6;
    selection-background-color: #DBEAFE;
    selection-color: #1A2233;
    alternate-background-color: #F6F9FC;
    outline: none;
}
QTableWidget::item {
    padding: 5px 8px;
    border: none;
    color: #1A2233;
}
QTableWidget::item:selected {
    background-color: #DBEAFE;
    color: #1C3461;
}
QHeaderView::section {
    background-color: #1C3461;
    color: #FFFFFF;
    padding: 8px 8px;
    border: none;
    border-right: 1px solid rgba(255,255,255,0.08);
    font-weight: bold;
    font-size: 9pt;
}
QHeaderView::section:first { border-top-left-radius: 8px; }
QHeaderView::section:last  { border-top-right-radius: 8px; border-right: none; }
QHeaderView::section:hover { background-color: #253F6E; }

/* ══ Ô nhập liệu ════════════════════════════════════════════════ */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
QTextEdit, QDateEdit, QDateTimeEdit {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 5px;
    padding: 6px 9px;
    font-size: 10pt;
    color: #1A2233;
    selection-background-color: #DBEAFE;
}
QLineEdit:focus, QComboBox:focus,
QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QDateTimeEdit:focus {
    border: 1.5px solid #2563EB;
    background-color: #F8FBFF;
}
QLineEdit:disabled, QComboBox:disabled {
    background-color: #F1F4F9;
    color: #9AA5B4;
    border-color: #E2E8F0;
}
QComboBox::drop-down { border: none; padding-right: 8px; }
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    selection-background-color: #DBEAFE;
    selection-color: #1C3461;
    outline: none;
}

/* ══ Group box ═══════════════════════════════════════════════════ */
QGroupBox {
    border: 1.5px solid #D8DFE9;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 12px;
    font-weight: bold;
    font-size: 10pt;
    color: #1C3461;
    background-color: #FFFFFF;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #1C3461;
    background-color: #FFFFFF;
}

/* ══ Tab widget ══════════════════════════════════════════════════ */
QTabWidget::pane {
    border: 1.5px solid #D8DFE9;
    background-color: #FFFFFF;
    border-radius: 0 8px 8px 8px;
    top: -1px;
}
QTabBar::tab {
    background-color: #E8EEF6;
    color: #64748B;
    padding: 8px 22px;
    border: 1.5px solid #D8DFE9;
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-size: 9.5pt;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #2563EB;
    font-weight: bold;
}
QTabBar::tab:hover:!selected {
    background-color: #D8E8F8;
    color: #1C3461;
}

/* ══ Status bar ══════════════════════════════════════════════════ */
QStatusBar {
    background-color: #1C3461;
    color: #8FB8DC;
    font-size: 9pt;
    border-top: 1px solid rgba(255,255,255,0.08);
    padding: 2px 8px;
}
QStatusBar::item { border: none; }

/* ══ Scrollbar ═══════════════════════════════════════════════════ */
QScrollBar:vertical {
    width: 8px;
    background: #EFF2F7;
    border-radius: 4px;
    margin: 0;
}
QScrollBar:horizontal {
    height: 8px;
    background: #EFF2F7;
    border-radius: 4px;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #B0BDCC;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::handle:hover { background: #8A99AA; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }

/* ══ Dialog ══════════════════════════════════════════════════════ */
QDialog          { background-color: #EFF2F7; }
QMessageBox      { background-color: #FFFFFF; }
QMessageBox QLabel { color: #1A2233; }

/* ══ Labels ══════════════════════════════════════════════════════ */
QLabel { color: #1A2233; }
QLabel#lbl_required { color: #DC2626; font-size: 9pt; }
QLabel#lbl_success  { color: #16A34A; font-weight: bold; }
QLabel#lbl_warning  { color: #EA580C; font-weight: bold; }
QLabel#lbl_total {
    font-size: 14pt;
    font-weight: bold;
    color: #1C3461;
}

/* ══ Spin buttons ════════════════════════════════════════════════ */
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {
    background-color: #E8EEF6;
    border: 1px solid #CBD5E1;
    border-radius: 3px;
    width: 18px;
}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #DBEAFE;
}

/* ══ Frame divider ═══════════════════════════════════════════════ */
QFrame[frameShape="4"],
QFrame[frameShape="5"] {
    color: #D8DFE9;
    max-height: 1px;
}
"""
