# ui/qr_widget.py – Quản lý mã QR sản phẩm
import os
import sys
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QLineEdit,
    QGroupBox, QFrame, QFileDialog, QCheckBox,
    QDialog, QScrollArea, QSpinBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QImage, QColor

from helpers import format_vnd


# ─── Worker thread để tạo QR không chặn UI ───────────────────────────────────
class QRGenerateWorker(QThread):
    progress  = pyqtSignal(int, int)      # (done, total)
    finished  = pyqtSignal(int)           # số QR đã tạo
    error     = pyqtSignal(str)

    def __init__(self, products):
        super().__init__()
        self.products = products

    def run(self):
        try:
            from qr_engine import save_product_qr
            total = len(self.products)
            for i, p in enumerate(self.products):
                save_product_qr(dict(p))
                self.progress.emit(i + 1, total)
            self.finished.emit(total)
        except Exception as e:
            self.error.emit(str(e))


# ─── Dialog xem QR đơn ───────────────────────────────────────────────────────
class QRViewDialog(QDialog):
    def __init__(self, parent, product, qr_path, label_path):
        super().__init__(parent)
        self.setWindowTitle(f"Mã QR — {product['name']}")
        self.setMinimumWidth(560)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Tiêu đề
        heading = QLabel(product['name'])
        heading.setStyleSheet(
            "font-size:13pt;font-weight:bold;color:#1B3A6B;")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        sub = QLabel(f"Mã: {product['code']}  |  Giá bán: {format_vnd(product['selling_price'])}")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color:#5D6D7E;font-size:10pt;")
        layout.addWidget(sub)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color:#DFE4EC;"); layout.addWidget(sep)

        # Hai ảnh: QR đơn + Nhãn sản phẩm
        imgs_row = QHBoxLayout()

        # QR đơn
        qr_group = QGroupBox("📷  Mã QR (quét nhanh)")
        qr_lay   = QVBoxLayout(qr_group)
        lbl_qr   = QLabel()
        lbl_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px = QPixmap(str(qr_path))
        if not px.isNull():
            lbl_qr.setPixmap(px.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation))
        qr_lay.addWidget(lbl_qr)
        imgs_row.addWidget(qr_group)

        # Nhãn sản phẩm
        lbl_group = QGroupBox("🏷️  Nhãn sản phẩm (in dán)")
        lbl_lay   = QVBoxLayout(lbl_group)
        lbl_label = QLabel()
        lbl_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px2 = QPixmap(str(label_path))
        if not px2.isNull():
            lbl_label.setPixmap(px2.scaled(320, 180, Qt.AspectRatioMode.KeepAspectRatio,
                                            Qt.TransformationMode.SmoothTransformation))
        lbl_lay.addWidget(lbl_label)
        imgs_row.addWidget(lbl_group)

        layout.addLayout(imgs_row)

        # Nút hành động
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        btn_save_qr = QPushButton("💾  Lưu QR")
        btn_save_qr.setObjectName("btn_secondary")
        btn_save_qr.clicked.connect(
            lambda: self._save_file(qr_path, "qr_code.png"))

        btn_save_lbl = QPushButton("💾  Lưu nhãn")
        btn_save_lbl.setObjectName("btn_secondary")
        btn_save_lbl.clicked.connect(
            lambda: self._save_file(label_path, "nhan_san_pham.png"))

        btn_print = QPushButton("🖨️  In nhãn")
        btn_print.setObjectName("btn_success")
        btn_print.clicked.connect(lambda: self._print_label(label_path))

        btn_close = QPushButton("Đóng")
        btn_close.setObjectName("btn_secondary")
        btn_close.clicked.connect(self.accept)

        for btn in (btn_save_qr, btn_save_lbl, btn_print, btn_close):
            btn_row.addWidget(btn)
        layout.addLayout(btn_row)

    def _save_file(self, src_path, default_name):
        dest, _ = QFileDialog.getSaveFileName(
            self, "Lưu file ảnh", default_name, "PNG (*.png);;JPEG (*.jpg)")
        if dest:
            import shutil
            shutil.copy2(str(src_path), dest)
            QMessageBox.information(self, "Đã lưu", f"✅  Đã lưu:\n{dest}")

    def _print_label(self, label_path):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(label_path), "print")
            elif sys.platform == "darwin":
                subprocess.Popen(["lpr", str(label_path)])
            else:
                subprocess.Popen(["lpr", str(label_path)])
            QMessageBox.information(self, "Đang in",
                "✅  Đã gửi lệnh in đến máy in mặc định.\n"
                "Nếu không có máy in, bạn có thể lưu file và in sau.")
        except Exception as e:
            QMessageBox.warning(self, "Lỗi in", f"Không thể in:\n{e}\n\n"
                "Hãy thử lưu file và in thủ công.")


# ─── Widget chính ─────────────────────────────────────────────────────────────
class QRWidget(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db    = db
        self._rows = []
        self._selected_for_sheet = set()   # IDs được chọn in hàng loạt
        self._build()
        self.load_data()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # ── Tiêu đề ──────────────────────────────────────────────
        hdr = QHBoxLayout()
        title = QLabel("📷  Quản lý mã QR sản phẩm")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_gen_all = QPushButton("⚡  Tạo QR tất cả sản phẩm")
        btn_gen_all.setObjectName("btn_warning")
        btn_gen_all.clicked.connect(self._generate_all)
        hdr.addWidget(btn_gen_all)

        btn_sheet = QPushButton("🖨️  In tờ nhãn (đã chọn)")
        btn_sheet.setObjectName("btn_success")
        btn_sheet.clicked.connect(self._print_sheet)
        hdr.addWidget(btn_sheet)

        root.addLayout(hdr)

        # ── Hướng dẫn ────────────────────────────────────────────
        info = QLabel(
            "ℹ️   Cách dùng: (1) Tạo QR cho sản phẩm  →  (2) In nhãn dán lên sản phẩm/kệ  →  "
            "(3) Khi bán hàng, dùng camera điện thoại hoặc máy quét QR USB để quét vào ô tìm kiếm.")
        info.setWordWrap(True)
        info.setStyleSheet(
            "background:#EBF4FF;color:#1B3A6B;padding:10px 14px;"
            "border-radius:6px;font-size:9pt;border:1px solid #C5DAF5;")
        root.addWidget(info)

        # ── Thanh lọc ────────────────────────────────────────────
        fbar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Tìm theo tên hoặc mã sản phẩm…")
        self.txt_search.textChanged.connect(self.load_data)

        self.cmb_cat = QComboBox()
        self.cmb_cat.setMinimumWidth(160)
        self.cmb_cat.addItem("Tất cả danh mục", None)
        for row in self.db.get_categories():
            self.cmb_cat.addItem(row['name'], row['id'])
        self.cmb_cat.currentIndexChanged.connect(self.load_data)

        self.cmb_qr_filter = QComboBox()
        self.cmb_qr_filter.setMinimumWidth(160)
        self.cmb_qr_filter.addItem("Tất cả", "all")
        self.cmb_qr_filter.addItem("✅  Đã có QR", "has_qr")
        self.cmb_qr_filter.addItem("❌  Chưa có QR", "no_qr")
        self.cmb_qr_filter.currentIndexChanged.connect(self.load_data)

        fbar.addWidget(QLabel("Danh mục:"))
        fbar.addWidget(self.cmb_cat)
        fbar.addWidget(QLabel("QR:"))
        fbar.addWidget(self.cmb_qr_filter)
        fbar.addWidget(self.txt_search, 1)
        root.addLayout(fbar)

        # ── Bảng sản phẩm ────────────────────────────────────────
        self._tbl = QTableWidget()
        self._tbl.setColumnCount(8)
        self._tbl.setHorizontalHeaderLabels([
            "☑", "Ảnh", "Mã SP", "Tên sản phẩm", "Danh mục",
            "Giá bán", "Tồn kho", "Trạng thái QR"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        self._tbl.verticalHeader().setDefaultSectionSize(62)
        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(0, 36)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(1, 68)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self._tbl)

        # ── Footer ────────────────────────────────────────────────
        foot = QHBoxLayout()
        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#6B7A90;font-size:9pt;")
        foot.addWidget(self._lbl_count)
        foot.addStretch()

        btn_sel_all  = QPushButton("Chọn tất cả")
        btn_sel_all.setObjectName("btn_small")
        btn_sel_all.setObjectName("btn_secondary")
        btn_sel_all.clicked.connect(self._select_all)

        btn_sel_none = QPushButton("Bỏ chọn")
        btn_sel_none.setObjectName("btn_small")
        btn_sel_none.setObjectName("btn_secondary")
        btn_sel_none.clicked.connect(self._deselect_all)

        foot.addWidget(btn_sel_all)
        foot.addWidget(btn_sel_none)
        root.addLayout(foot)

        # ── Thanh tiến trình (ẩn mặc định) ───────────────────────
        self._lbl_progress = QLabel()
        self._lbl_progress.setStyleSheet(
            "color:#1E8449;font-size:9pt;font-weight:bold;")
        self._lbl_progress.hide()
        root.addWidget(self._lbl_progress)

    def load_data(self):
        from qr_engine import get_label_path
        from image_engine import load_thumbnail_pixmap
        search  = self.txt_search.text().strip() or None
        cat_id  = self.cmb_cat.currentData()
        qr_filt = self.cmb_qr_filter.currentData()

        products = self.db.get_products(search=search, category_id=cat_id)

        filtered = []
        for p in products:
            has_qr = get_label_path(p['code']).exists()
            if qr_filt == "has_qr" and not has_qr: continue
            if qr_filt == "no_qr"  and has_qr:     continue
            filtered.append((dict(p), has_qr))

        self._rows = filtered
        # Tambah kolom thao tác dinamis
        self._tbl.setColumnCount(9)
        self._tbl.setHorizontalHeaderLabels([
            "☑", "Ảnh", "Mã SP", "Tên sản phẩm", "Danh mục",
            "Giá bán", "Tồn kho", "Trạng thái QR", "Thao tác"
        ])
        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(8, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(8, 200)
        self._tbl.setRowCount(len(filtered))

        has_count = 0
        for r, (product, has_qr) in enumerate(filtered):
            if has_qr:
                has_count += 1

            # Cột 0: Checkbox
            chk = QCheckBox()
            chk.setChecked(product['id'] in self._selected_for_sheet)
            chk.stateChanged.connect(
                lambda state, pid=product['id']: self._toggle_select(pid, state))
            chk_w = QWidget(); cl = QHBoxLayout(chk_w)
            cl.setContentsMargins(6, 0, 0, 0); cl.addWidget(chk)
            self._tbl.setCellWidget(r, 0, chk_w)

            # Cột 1: Thumbnail ảnh sản phẩm
            lbl_img = QLabel()
            lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            px = load_thumbnail_pixmap(product['code'], (56, 56))
            lbl_img.setPixmap(px)
            self._tbl.setCellWidget(r, 1, lbl_img)

            # Cột 2–7: Dữ liệu
            cells = [
                (product['code'],                           "#1B3A6B"),
                (product['name'],                           "#1E2A3A"),
                (product.get('category_name') or "",        "#5D6D7E"),
                (format_vnd(product['selling_price']),       "#1E8449"),
                (str(int(product.get('stock_quantity', 0))), "#1E2A3A"),
            ]
            for c, (text, color) in enumerate(cells, 2):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setForeground(QColor(color))
                if c in (5, 6):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self._tbl.setItem(r, c, item)

            # Cột 7: Trạng thái QR
            qr_item = QTableWidgetItem(
                "✅  Đã có QR" if has_qr else "❌  Chưa tạo")
            qr_item.setFlags(qr_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            qr_item.setForeground(QColor("#1E8449" if has_qr else "#C0392B"))
            self._tbl.setItem(r, 7, qr_item)

            # Cột 8: Nút thao tác
            cell_w = QWidget(); cl2 = QHBoxLayout(cell_w)
            cl2.setContentsMargins(4, 2, 4, 2); cl2.setSpacing(4)

            if has_qr:
                btn_view = QPushButton("🔍 Xem")
                btn_view.setObjectName("btn_small")
                btn_view.clicked.connect(
                    lambda _, p=product: self._view_qr(p))
                cl2.addWidget(btn_view)

            btn_gen = QPushButton("⚡ Tạo" if not has_qr else "🔄 Tạo lại")
            btn_gen.setObjectName("btn_small")
            if not has_qr:
                btn_gen.setStyleSheet(
                    "QPushButton{background:#D35400;color:white;border-radius:4px;"
                    "padding:3px 8px;font-size:9pt;border:none;}"
                    "QPushButton:hover{background:#E55E0A;}")
            btn_gen.clicked.connect(
                lambda _, p=product: self._generate_one(p))
            cl2.addWidget(btn_gen)
            self._tbl.setCellWidget(r, 8, cell_w)

        total = len(filtered)
        self._lbl_count.setText(
            f"Tổng {total} sản phẩm  |  "
            f"✅ Đã có QR: {has_count}  |  "
            f"❌ Chưa có: {total - has_count}  |  "
            f"☑ Đã chọn: {len(self._selected_for_sheet)}")

    # ─── Chọn hàng loạt ──────────────────────────────────────────
    def _toggle_select(self, pid, state):
        if state == Qt.CheckState.Checked.value:
            self._selected_for_sheet.add(pid)
        else:
            self._selected_for_sheet.discard(pid)
        self._refresh_count()

    def _select_all(self):
        self._selected_for_sheet = {p['id'] for p, _ in self._rows}
        self.load_data()

    def _deselect_all(self):
        self._selected_for_sheet.clear()
        self.load_data()

    def _refresh_count(self):
        total    = len(self._rows)
        has_count = sum(1 for _, h in self._rows if h)
        self._lbl_count.setText(
            f"Tổng {total} sản phẩm  |  "
            f"✅ Đã có QR: {has_count}  |  "
            f"❌ Chưa có: {total - has_count}  |  "
            f"☑ Đã chọn: {len(self._selected_for_sheet)}")

    # ─── Tạo QR đơn ──────────────────────────────────────────────
    def _generate_one(self, product):
        try:
            from qr_engine import save_product_qr
            qr_path, label_path = save_product_qr(product)
            QMessageBox.information(
                self, "Tạo QR thành công",
                f"✅  Đã tạo mã QR cho:\n{product['name']}")
            self.load_data()
            # Tự động mở dialog xem QR
            self._view_qr(product)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", str(e))

    # ─── Xem QR ──────────────────────────────────────────────────
    def _view_qr(self, product):
        from qr_engine import get_qr_path, get_label_path
        qr_path    = get_qr_path(product['code'])
        label_path = get_label_path(product['code'])
        if not qr_path.exists():
            QMessageBox.warning(self, "Chưa có QR",
                "Sản phẩm này chưa có QR. Nhấn 'Tạo QR' trước.")
            return
        dlg = QRViewDialog(self, product, qr_path, label_path)
        dlg.exec()

    # ─── Tạo QR tất cả ───────────────────────────────────────────
    def _generate_all(self):
        products = self.db.get_products()
        total    = len(products)
        if total == 0:
            QMessageBox.warning(self, "Không có sản phẩm",
                "Chưa có sản phẩm nào trong hệ thống."); return

        reply = QMessageBox.question(
            self, "Tạo QR hàng loạt",
            f"Tạo mã QR cho tất cả {total} sản phẩm?\n"
            "Quá trình này có thể mất vài giây.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._lbl_progress.setText("⏳  Đang tạo QR…  0 / " + str(total))
        self._lbl_progress.show()

        self._worker = QRGenerateWorker([dict(p) for p in products])
        self._worker.progress.connect(
            lambda done, tot: self._lbl_progress.setText(
                f"⏳  Đang tạo QR…  {done} / {tot}"))
        self._worker.finished.connect(self._on_generate_all_done)
        self._worker.error.connect(
            lambda msg: QMessageBox.critical(self, "Lỗi", msg))
        self._worker.start()

    def _on_generate_all_done(self, total):
        self._lbl_progress.hide()
        QMessageBox.information(
            self, "Hoàn thành",
            f"✅  Đã tạo mã QR cho {total} sản phẩm.")
        self.load_data()

    # ─── In tờ nhãn hàng loạt ────────────────────────────────────
    def _print_sheet(self):
        from qr_engine import get_label_path, save_qr_sheet
        if not self._selected_for_sheet:
            QMessageBox.warning(self, "Chưa chọn sản phẩm",
                "Vui lòng đánh dấu ☑ vào các sản phẩm cần in nhãn.")
            return

        # Lọc sản phẩm đã có QR
        products = []
        missing  = []
        for pid in self._selected_for_sheet:
            product = next((p for p, _ in self._rows if p['id'] == pid), None)
            if not product:
                continue
            if get_label_path(product['code']).exists():
                products.append(product)
            else:
                missing.append(product['name'])

        if missing:
            reply = QMessageBox.question(
                self, "Một số sản phẩm chưa có QR",
                f"{len(missing)} sản phẩm chưa có QR sẽ bị bỏ qua:\n"
                + "\n".join(f"• {m}" for m in missing[:5])
                + ("\n…" if len(missing) > 5 else "")
                + f"\n\nTiếp tục in {len(products)} sản phẩm còn lại?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return

        if not products:
            QMessageBox.warning(self, "Không có gì để in",
                "Không có sản phẩm nào đã tạo QR trong danh sách đã chọn.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Lưu tờ nhãn", "to_nhan_san_pham.png",
            "PNG (*.png)")
        if not path:
            return

        try:
            save_qr_sheet(products, path)
            reply2 = QMessageBox.question(
                self, "Lưu thành công",
                f"✅  Đã tạo tờ nhãn {len(products)} sản phẩm.\n\n"
                f"Mở file để xem và in?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply2 == QMessageBox.StandardButton.Yes:
                if sys.platform.startswith("win"):
                    os.startfile(path)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", path])
                else:
                    subprocess.Popen(["xdg-open", path])
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", str(e))
