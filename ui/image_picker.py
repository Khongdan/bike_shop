# ui/image_picker.py – Widget chọn & hiển thị ảnh sản phẩm (dùng lại được)
import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QMessageBox,
    QDialog, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent


SUPPORTED = "Ảnh (*.jpg *.jpeg *.png *.bmp *.webp *.gif *.tiff)"


# ─── Dialog xem ảnh phóng to ─────────────────────────────────────────────────
class ImageViewDialog(QDialog):
    """Hiển thị ảnh sản phẩm phóng to toàn màn hình."""

    def __init__(self, parent, product_name: str, product_code: str):
        super().__init__(parent)
        self.setWindowTitle(f"Ảnh sản phẩm — {product_name}")
        self.setModal(True)
        self.resize(700, 620)
        self._build(product_code, product_name)

    def _build(self, code, name):
        from image_engine import load_medium_pixmap, get_image_info, \
            _get_img_path, FULL_SIZE
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Tiêu đề
        lbl_name = QLabel(name)
        lbl_name.setStyleSheet(
            "font-size:13pt;font-weight:bold;color:#1B3A6B;")
        lbl_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_name)

        # Ảnh full size (cuộn được nếu quá lớn)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        lbl_img = QLabel()
        lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Thử load ảnh full trước, fallback medium
        full_path = _get_img_path(code, "full")
        if full_path.exists():
            px = QPixmap(str(full_path))
        else:
            px = load_medium_pixmap(code)

        if not px.isNull():
            scaled = px.scaled(
                640, 520,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            lbl_img.setPixmap(scaled)

        scroll.setWidget(lbl_img)
        layout.addWidget(scroll, 1)

        # Thông tin ảnh
        info = get_image_info(code)
        if info.get("has_image"):
            lbl_info = QLabel(
                f"Kích thước gốc: {info['width']} × {info['height']} px  |  "
                f"Dung lượng: {info['size_kb']} KB")
            lbl_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_info.setStyleSheet("color:#6B7A90;font-size:9pt;")
            layout.addWidget(lbl_info)

        btn_close = QPushButton("Đóng")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)


# ─── Widget chọn ảnh (nhúng vào form) ────────────────────────────────────────
class ImagePickerWidget(QWidget):
    """
    Widget chọn ảnh sản phẩm nhúng được vào dialog.
    Hỗ trợ: click chọn, kéo thả, xem to, xóa ảnh.
    Phát signal image_changed(path) khi ảnh thay đổi.
    """
    image_changed = pyqtSignal(str)   # path mới hoặc "" nếu xóa

    PREVIEW_SIZE = (200, 200)

    def __init__(self, parent=None, product_code: str = "",
                 product_name: str = ""):
        super().__init__(parent)
        self.product_code = product_code
        self.product_name = product_name
        self._pending_path = ""    # đường dẫn ảnh chưa lưu
        self._build()
        self.setAcceptDrops(True)
        if product_code:
            self._load_existing()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # ── Khung hiển thị ảnh ───────────────────────────────────
        self._frame = QFrame()
        self._frame.setFixedSize(*self.PREVIEW_SIZE)
        self._frame.setStyleSheet(
            "QFrame{border:2px dashed #C8D0DC;border-radius:8px;"
            "background:#F8FAFC;}")
        self._frame.setCursor(Qt.CursorShape.PointingHandCursor)
        frame_lay = QVBoxLayout(self._frame)
        frame_lay.setContentsMargins(4, 4, 4, 4)

        self._lbl_img = QLabel()
        self._lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_img.setScaledContents(False)
        self._lbl_img.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        frame_lay.addWidget(self._lbl_img)

        self._lbl_hint = QLabel("📷  Click hoặc kéo ảnh vào đây")
        self._lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_hint.setStyleSheet(
            "color:#8A95A3;font-size:8.5pt;border:none;")
        self._lbl_hint.setWordWrap(True)
        frame_lay.addWidget(self._lbl_hint)

        layout.addWidget(self._frame,
                         alignment=Qt.AlignmentFlag.AlignCenter)

        # ── Nút hành động ────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        self._btn_pick = QPushButton("📁  Chọn ảnh")
        self._btn_pick.setObjectName("btn_small")
        self._btn_pick.clicked.connect(self._pick_file)

        self._btn_view = QPushButton("🔍  Xem to")
        self._btn_view.setObjectName("btn_small")
        self._btn_view.clicked.connect(self._view_large)
        self._btn_view.hide()

        self._btn_del = QPushButton("🗑️  Xóa ảnh")
        self._btn_del.setObjectName("btn_small")
        self._btn_del.setStyleSheet(
            "QPushButton{background:#C0392B;color:white;border-radius:4px;"
            "padding:4px 10px;font-size:9pt;border:none;}"
            "QPushButton:hover{background:#D44232;}")
        self._btn_del.clicked.connect(self._delete_image)
        self._btn_del.hide()

        btn_row.addWidget(self._btn_pick)
        btn_row.addWidget(self._btn_view)
        btn_row.addWidget(self._btn_del)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # ── Nhãn trạng thái ──────────────────────────────────────
        self._lbl_status = QLabel()
        self._lbl_status.setStyleSheet("color:#6B7A90;font-size:8.5pt;")
        self._lbl_status.setWordWrap(True)
        layout.addWidget(self._lbl_status)

        # Click vào frame để chọn ảnh
        self._frame.mousePressEvent = lambda e: self._pick_file()

    # ─── Kéo thả ─────────────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and Path(urls[0].toLocalFile()).suffix.lower() in \
               {".jpg",".jpeg",".png",".bmp",".webp",".gif",".tiff"}:
                event.acceptProposedAction()
                self._frame.setStyleSheet(
                    "QFrame{border:2px solid #1B6FC8;border-radius:8px;"
                    "background:#EBF4FF;}")
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._reset_frame_style()

    def dropEvent(self, event: QDropEvent):
        self._reset_frame_style()
        urls = event.mimeData().urls()
        if urls:
            self._apply_image(urls[0].toLocalFile())

    def _reset_frame_style(self):
        if self._pending_path or (self.product_code and
                                   self._has_saved_image()):
            self._frame.setStyleSheet(
                "QFrame{border:2px solid #DFE4EC;border-radius:8px;"
                "background:#F8FAFC;}")
        else:
            self._frame.setStyleSheet(
                "QFrame{border:2px dashed #C8D0DC;border-radius:8px;"
                "background:#F8FAFC;}")

    def _has_saved_image(self) -> bool:
        from image_engine import has_image
        return has_image(self.product_code) if self.product_code else False

    # ─── Chọn file ───────────────────────────────────────────────
    def _pick_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn ảnh sản phẩm", "", SUPPORTED)
        if path:
            self._apply_image(path)

    def _apply_image(self, path: str):
        """Preview ảnh và lưu đường dẫn chờ (chưa lưu vào disk)."""
        from PyQt6.QtGui import QPixmap
        px = QPixmap(path)
        if px.isNull():
            QMessageBox.warning(self, "Lỗi", "Không thể đọc file ảnh này.")
            return
        self._pending_path = path
        self._show_pixmap(px)
        fname = Path(path).name
        sz_kb = Path(path).stat().st_size // 1024
        self._lbl_status.setText(
            f"📎  {fname}  ({sz_kb} KB) — Chưa lưu")
        self._lbl_status.setStyleSheet(
            "color:#D35400;font-size:8.5pt;font-style:italic;")
        self._frame.setStyleSheet(
            "QFrame{border:2px solid #1B6FC8;border-radius:8px;"
            "background:#EBF4FF;}")
        self._btn_view.show()
        self._btn_del.show()
        self._lbl_hint.hide()
        self.image_changed.emit(path)

    def _show_pixmap(self, px: QPixmap):
        w, h = self.PREVIEW_SIZE
        scaled = px.scaled(
            w - 12, h - 12,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        self._lbl_img.setPixmap(scaled)

    # ─── Load ảnh đã lưu ─────────────────────────────────────────
    def _load_existing(self):
        from image_engine import load_medium_pixmap, get_image_info
        info = get_image_info(self.product_code)
        if not info.get("has_image"):
            self._show_placeholder()
            return
        px = load_medium_pixmap(self.product_code)
        if not px.isNull():
            self._show_pixmap(px)
            self._lbl_status.setText(
                f"✅  Đã có ảnh  |  "
                f"{info['width']}×{info['height']} px  |  {info['size_kb']} KB")
            self._lbl_status.setStyleSheet("color:#1E8449;font-size:8.5pt;")
            self._frame.setStyleSheet(
                "QFrame{border:2px solid #DFE4EC;border-radius:8px;"
                "background:#F8FAFC;}")
            self._btn_view.show()
            self._btn_del.show()
            self._lbl_hint.hide()

    def _show_placeholder(self):
        from image_engine import make_placeholder, pil_to_qpixmap, MEDIUM_SIZE
        ph = make_placeholder(self.PREVIEW_SIZE, "Chưa có ảnh")
        self._lbl_img.setPixmap(pil_to_qpixmap(ph))
        self._lbl_hint.show()
        self._lbl_status.setText("")
        self._btn_view.hide()
        self._btn_del.hide()

    # ─── Xem to & Xóa ────────────────────────────────────────────
    def _view_large(self):
        if self._pending_path:
            # Xem ảnh đang chờ lưu
            dlg = QDialog(self)
            dlg.setWindowTitle("Xem trước ảnh")
            dlg.resize(600, 540)
            lay = QVBoxLayout(dlg)
            lbl = QLabel()
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            px  = QPixmap(self._pending_path)
            lbl.setPixmap(px.scaled(560, 480,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            lay.addWidget(lbl)
            btn = QPushButton("Đóng"); btn.clicked.connect(dlg.accept)
            lay.addWidget(btn, alignment=Qt.AlignmentFlag.AlignRight)
            dlg.exec()
        elif self.product_code:
            dlg = ImageViewDialog(self, self.product_name or "", self.product_code)
            dlg.exec()

    def _delete_image(self):
        reply = QMessageBox.question(
            self, "Xóa ảnh",
            "Xóa ảnh sản phẩm này?\n(Không thể khôi phục)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        if self.product_code:
            from image_engine import delete_product_image
            delete_product_image(self.product_code)

        self._pending_path = ""
        self._show_placeholder()
        self.image_changed.emit("")

    # ─── API công khai ────────────────────────────────────────────
    def get_pending_path(self) -> str:
        """Lấy đường dẫn ảnh đang chờ lưu (chưa commit)."""
        return self._pending_path

    def commit_image(self, product_code: str):
        """
        Thực sự lưu ảnh vào disk cho sản phẩm.
        Gọi sau khi sản phẩm đã được tạo/cập nhật thành công.
        """
        if not self._pending_path:
            return
        from image_engine import save_product_image
        save_product_image(product_code, self._pending_path)
        self._pending_path = ""
        self.product_code  = product_code
        self._load_existing()

    def set_product(self, code: str, name: str = ""):
        """Đổi sản phẩm đang hiển thị (dùng khi edit)."""
        self.product_code = code
        self.product_name = name
        self._pending_path = ""
        self._load_existing()
