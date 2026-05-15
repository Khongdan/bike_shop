# ui/user_widget.py – Quản lý người dùng & phân quyền (chỉ Admin)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDialog, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from helpers import format_date

ROLE_LABELS = {"admin": "👑 Quản trị viên", "staff": "👤 Nhân viên"}
ROLE_VALUES = ["admin", "staff"]


class UserDialog(QDialog):
    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("Sửa tài khoản" if user else "Thêm tài khoản mới")
        self.setMinimumWidth(420)
        self.setModal(True)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        heading = QLabel(self.windowTitle())
        heading.setStyleSheet(
            "font-size:13pt;font-weight:bold;color:#1B3A6B;padding-bottom:4px;")
        layout.addWidget(heading)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color:#DFE4EC;"); layout.addWidget(sep)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.txt_username = QLineEdit()
        self.txt_username.setPlaceholderText("Không dấu, không khoảng trắng")
        self.txt_fullname = QLineEdit()
        self.txt_fullname.setPlaceholderText("Họ tên đầy đủ *")
        self.cmb_role = QComboBox()
        for val in ROLE_VALUES:
            self.cmb_role.addItem(ROLE_LABELS[val], val)
        self.txt_password  = QLineEdit()
        self.txt_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_password.setPlaceholderText(
            "Để trống nếu không đổi mật khẩu" if self.user else "Tối thiểu 6 ký tự *")
        self.txt_password2 = QLineEdit()
        self.txt_password2.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_password2.setPlaceholderText("Nhập lại mật khẩu")

        form.addRow("Tên đăng nhập *:", self.txt_username)
        form.addRow("Họ và tên *:", self.txt_fullname)
        form.addRow("Vai trò:", self.cmb_role)
        form.addRow("Mật khẩu:", self.txt_password)
        form.addRow("Xác nhận MK:", self.txt_password2)

        layout.addLayout(form)

        if self.user:
            self.txt_username.setText(self.user['username'])
            self.txt_username.setReadOnly(True)
            self.txt_username.setStyleSheet(
                "background:#EEF1F5;color:#8A95A3;border-color:#C8D0DC;")
            self.txt_fullname.setText(self.user['full_name'])
            idx = ROLE_VALUES.index(self.user['role']) \
                  if self.user['role'] in ROLE_VALUES else 1
            self.cmb_role.setCurrentIndex(idx)

        layout.addStretch()
        sep2 = QFrame(); sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color:#DFE4EC;"); layout.addWidget(sep2)

        btn_row = QHBoxLayout(); btn_row.addStretch()
        btn_cancel = QPushButton("Hủy"); btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("💾  Lưu tài khoản"); btn_save.setObjectName("btn_success")
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel); btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

    def _on_save(self):
        username  = self.txt_username.text().strip()
        full_name = self.txt_fullname.text().strip()
        password  = self.txt_password.text()
        password2 = self.txt_password2.text()

        if not full_name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập họ và tên."); return
        if not self.user and not username:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên đăng nhập."); return
        if not self.user and not password:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập mật khẩu."); return
        if password and password != password2:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu xác nhận không khớp."); return
        if password and len(password) < 6:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu phải ít nhất 6 ký tự."); return

        self.result_data = {
            'username':  username,
            'full_name': full_name,
            'role':      self.cmb_role.currentData(),
            'password':  password,
        }
        self.accept()


class UserWidget(QWidget):
    """Chỉ Admin: quản lý tài khoản và phân quyền."""

    def __init__(self, db, current_user, parent=None):
        super().__init__(parent)
        self.db           = db
        self.current_user = current_user
        self._rows        = []
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("👥  Quản lý người dùng & phân quyền")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_add = QPushButton("➕  Thêm tài khoản")
        btn_add.setObjectName("btn_success")
        btn_add.clicked.connect(self._on_add)
        hdr.addWidget(btn_add)
        root.addLayout(hdr)

        # Banner thông tin phân quyền
        info = QLabel(
            "ℹ️   Quản trị viên (Admin) có toàn quyền truy cập. "
            "Nhân viên (Staff) không thấy mục Báo cáo và Quản lý người dùng.")
        info.setWordWrap(True)
        info.setStyleSheet(
            "background:#EBF4FF;color:#1B3A6B;padding:10px 14px;"
            "border-radius:6px;font-size:9pt;border:1px solid #C5DAF5;")
        root.addWidget(info)

        self._tbl = QTableWidget()
        self._tbl.setColumnCount(7)
        self._tbl.setHorizontalHeaderLabels([
            "Tên đăng nhập", "Họ và tên", "Vai trò",
            "Trạng thái", "Đăng nhập cuối", "Chỉnh sửa", "Khóa/Mở"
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
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(5, 90)
        self._tbl.setColumnWidth(6, 90)
        root.addWidget(self._tbl)

        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#6B7A90;font-size:9pt;")
        root.addWidget(self._lbl_count)

    def load_data(self):
        self._rows = list(self.db.get_users())
        self._tbl.setRowCount(len(self._rows))

        for r, row in enumerate(self._rows):
            is_active  = bool(row['is_active'])
            role_lbl   = ROLE_LABELS.get(row['role'], row['role'])
            status_lbl = "✅ Hoạt động" if is_active else "⛔ Bị khóa"
            last_login = format_date(row['last_login']) if row['last_login'] else "Chưa đăng nhập"

            cells = [
                row['username'], row['full_name'],
                role_lbl, status_lbl, last_login,
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 3:
                    item.setForeground(QColor("#1E8449" if is_active else "#C0392B"))
                if c == 2 and row['role'] == 'admin':
                    item.setForeground(QColor("#6A1B9A"))
                self._tbl.setItem(r, c, item)

            # Nút Sửa
            btn_edit = QPushButton("✏️ Sửa")
            btn_edit.setObjectName("btn_small")
            btn_edit.clicked.connect(lambda _, uid=row['id']: self._on_edit(uid))
            self._tbl.setCellWidget(r, 5, btn_edit)

            # Nút Khóa/Mở — không cho tự khóa bản thân
            is_self = row['username'] == self.current_user.get('username')
            if is_self:
                lbl = QLabel("  (bạn)")
                lbl.setStyleSheet("color:#6B7A90;font-size:9pt;")
                self._tbl.setCellWidget(r, 6, lbl)
            else:
                btn_toggle = QPushButton("🔓 Mở" if not is_active else "🔒 Khóa")
                btn_toggle.setObjectName("btn_small")
                col = "#1E8449" if not is_active else "#C0392B"
                btn_toggle.setStyleSheet(
                    f"QPushButton{{background:{col};color:white;border-radius:5px;"
                    f"padding:3px 8px;font-size:9pt;border:none;}}"
                    f"QPushButton:hover{{opacity:0.85;}}")
                btn_toggle.clicked.connect(
                    lambda _, uid=row['id'], act=is_active: self._on_toggle(uid, act))
                self._tbl.setCellWidget(r, 6, btn_toggle)

        self._lbl_count.setText(f"Tổng {len(self._rows)} tài khoản")

    def _on_add(self):
        dlg = UserDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.add_user(dlg.result_data)
                QMessageBox.information(self, "Thành công", "Đã thêm tài khoản mới.")
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi",
                    f"Không thể thêm tài khoản:\n{e}\n"
                    "(Tên đăng nhập có thể đã tồn tại)")

    def _on_edit(self, uid):
        user = next((r for r in self._rows if r['id'] == uid), None)
        if not user:
            return
        dlg = UserDialog(self, user=dict(user))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.update_user(uid, dlg.result_data)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _on_toggle(self, uid, currently_active):
        action = "khóa" if currently_active else "mở khóa"
        user   = next((r for r in self._rows if r['id'] == uid), None)
        name   = user['full_name'] if user else str(uid)
        reply  = QMessageBox.question(
            self, "Xác nhận",
            f"{action.capitalize()} tài khoản '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.db.toggle_user_active(uid, not currently_active)
            self.load_data()
