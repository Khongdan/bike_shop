# ui/login_dialog.py – Màn hình đăng nhập
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QFrame
)
from PyQt6.QtCore import Qt


class LoginDialog(QDialog):
    """Màn hình đăng nhập hiển thị trước cửa sổ chính."""

    def __init__(self, db):
        super().__init__()
        self.db           = db
        self.current_user = None
        self.setWindowTitle("BikeShop Pro — Đăng nhập")
        self.setModal(True)
        self.setFixedSize(400, 360)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint
        )
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(44, 32, 44, 28)
        layout.setSpacing(0)

        # Biểu tượng
        lbl_icon = QLabel("🚲")
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_icon.setStyleSheet("font-size:38pt; margin-bottom:4px;")
        layout.addWidget(lbl_icon)

        lbl_title = QLabel("BikeShop Pro")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_title.setStyleSheet(
            "font-size:18pt; font-weight:bold; color:#1B3A6B; margin-bottom:2px;")
        layout.addWidget(lbl_title)

        lbl_sub = QLabel("Quản lý bán hàng xe đạp & linh kiện")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setStyleSheet("font-size:9pt; color:#6B7A90; margin-bottom:20px;")
        layout.addWidget(lbl_sub)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color:#DFE4EC; margin-bottom:18px;")
        layout.addWidget(sep)

        # Form đăng nhập
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setContentsMargins(0, 0, 0, 14)

        self.txt_user = QLineEdit()
        self.txt_user.setPlaceholderText("Tên đăng nhập")
        self.txt_user.setMinimumHeight(38)
        form.addRow("Tài khoản:", self.txt_user)

        self.txt_pass = QLineEdit()
        self.txt_pass.setPlaceholderText("Mật khẩu")
        self.txt_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_pass.setMinimumHeight(38)
        self.txt_pass.returnPressed.connect(self._on_login)
        form.addRow("Mật khẩu:", self.txt_pass)

        layout.addLayout(form)

        # Thông báo lỗi
        self._lbl_err = QLabel("")
        self._lbl_err.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_err.setStyleSheet(
            "color:#C0392B; font-size:9pt; margin-bottom:8px;")
        self._lbl_err.setWordWrap(True)
        layout.addWidget(self._lbl_err)

        # Nút đăng nhập
        btn_login = QPushButton("🔐  Đăng nhập")
        btn_login.setMinimumHeight(42)
        btn_login.setStyleSheet(
            "QPushButton{background:#1B3A6B;color:white;border-radius:7px;"
            "font-size:11pt;font-weight:bold;border:none;}"
            "QPushButton:hover{background:#1B6FC8;}"
            "QPushButton:pressed{background:#155AA8;}")
        btn_login.clicked.connect(self._on_login)
        layout.addWidget(btn_login)
        layout.addStretch()

        lbl_hint = QLabel("Mặc định: admin / admin123")
        lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_hint.setStyleSheet("color:#B0BDCC; font-size:8pt; margin-top:10px;")
        layout.addWidget(lbl_hint)

        self.txt_user.setFocus()

    def _on_login(self):
        username = self.txt_user.text().strip()
        password = self.txt_pass.text()

        if not username or not password:
            self._lbl_err.setText("Vui lòng nhập đầy đủ tài khoản và mật khẩu.")
            return

        user = self.db.verify_login(username, password)
        if user:
            self.current_user = dict(user)
            self.accept()
        else:
            self._lbl_err.setText("Sai tài khoản hoặc mật khẩu. Vui lòng thử lại.")
            self.txt_pass.clear()
            self.txt_pass.setFocus()
