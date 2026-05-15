# ui/backup_widget.py – Giao diện quản lý sao lưu & khôi phục
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QSpinBox, QGroupBox,
    QFileDialog, QFrame, QComboBox, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor


class BackupWidget(QWidget):
    """Quản lý sao lưu & khôi phục dữ liệu (chỉ Admin)."""

    def __init__(self, db, backup_engine, settings_engine, parent=None):
        super().__init__(parent)
        self.db             = db
        self.backup_engine  = backup_engine
        self.settings       = settings_engine
        self._build()
        self.load_data()
        self._start_status_timer()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)

        # ── Tiêu đề ──────────────────────────────────────────────
        hdr = QHBoxLayout()
        title = QLabel("💾  Sao lưu & Khôi phục dữ liệu")
        title.setObjectName("page_title")
        hdr.addWidget(title)
        hdr.addStretch()
        btn_now = QPushButton("💾  Sao lưu ngay")
        btn_now.setObjectName("btn_success")
        btn_now.clicked.connect(self._backup_now)
        hdr.addWidget(btn_now)
        root.addLayout(hdr)

        # ── Trạng thái sao lưu tự động ───────────────────────────
        grp_auto = QGroupBox("⏰  Sao lưu tự động")
        auto_lay = QVBoxLayout(grp_auto)

        status_row = QHBoxLayout()
        self._lbl_auto_status = QLabel()
        self._lbl_auto_status.setStyleSheet("font-size:10pt;font-weight:bold;")
        status_row.addWidget(self._lbl_auto_status)
        status_row.addStretch()
        auto_lay.addLayout(status_row)

        cfg_row = QHBoxLayout()
        cfg_row.addWidget(QLabel("Tự động sao lưu mỗi:"))
        self.spn_interval = QSpinBox()
        self.spn_interval.setRange(15, 1440)
        self.spn_interval.setSuffix(" phút")
        self.spn_interval.setValue(
            int(self.settings.get("backup_interval_minutes", 60)))
        self.spn_interval.setMaximumWidth(130)
        cfg_row.addWidget(self.spn_interval)

        cfg_row.addSpacing(16)
        cfg_row.addWidget(QLabel("Giữ tối đa:"))
        self.spn_max = QSpinBox()
        self.spn_max.setRange(5, 200)
        self.spn_max.setSuffix(" bản")
        self.spn_max.setValue(
            int(self.settings.get("backup_max_count", 30)))
        self.spn_max.setMaximumWidth(110)
        cfg_row.addWidget(self.spn_max)

        cfg_row.addSpacing(16)
        btn_apply = QPushButton("✅  Áp dụng")
        btn_apply.setObjectName("btn_warning")
        btn_apply.clicked.connect(self._apply_auto_settings)
        cfg_row.addWidget(btn_apply)
        cfg_row.addStretch()
        auto_lay.addLayout(cfg_row)

        dir_row = QHBoxLayout()
        self._lbl_dir = QLabel()
        self._lbl_dir.setStyleSheet(
            "color:#5D6D7E;font-size:9pt;font-style:italic;")
        self._lbl_dir.setWordWrap(True)
        dir_row.addWidget(QLabel("Thư mục lưu:"), 0)
        dir_row.addWidget(self._lbl_dir, 1)
        btn_open_dir = QPushButton("📂  Mở thư mục")
        btn_open_dir.setObjectName("btn_secondary")
        btn_open_dir.setObjectName("btn_small")
        btn_open_dir.clicked.connect(self._open_backup_dir)
        dir_row.addWidget(btn_open_dir)
        auto_lay.addLayout(dir_row)
        root.addWidget(grp_auto)

        # ── Danh sách bản sao lưu ────────────────────────────────
        grp_list = QGroupBox("📋  Danh sách bản sao lưu")
        list_lay = QVBoxLayout(grp_list)

        self._tbl = QTableWidget()
        self._tbl.setColumnCount(4)
        self._tbl.setHorizontalHeaderLabels([
            "Tên file", "Dung lượng", "Ngày tạo", "Thao tác"
        ])
        self._tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.verticalHeader().setVisible(False)
        h = self._tbl.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self._tbl.setColumnWidth(3, 220)
        list_lay.addWidget(self._tbl)

        self._lbl_count = QLabel()
        self._lbl_count.setStyleSheet("color:#6B7A90;font-size:9pt;")
        list_lay.addWidget(self._lbl_count)
        root.addWidget(grp_list)

        # ── Khôi phục từ file bên ngoài ──────────────────────────
        grp_restore = QGroupBox("📥  Khôi phục từ file bên ngoài")
        restore_lay = QHBoxLayout(grp_restore)
        lbl_warn = QLabel(
            "⚠️  Chọn file .db để khôi phục. "
            "Dữ liệu hiện tại sẽ được sao lưu tự động trước khi khôi phục.")
        lbl_warn.setWordWrap(True)
        lbl_warn.setStyleSheet(
            "color:#D35400;font-size:9pt;")
        restore_lay.addWidget(lbl_warn, 1)
        btn_restore_ext = QPushButton("📂  Chọn file & Khôi phục")
        btn_restore_ext.setObjectName("btn_danger")
        btn_restore_ext.clicked.connect(self._restore_from_file)
        restore_lay.addWidget(btn_restore_ext)
        root.addWidget(grp_restore)

    # ─── Dữ liệu ─────────────────────────────────────────────────
    def load_data(self):
        backups = self.backup_engine.list_backups()
        self._backup_list = backups
        self._tbl.setRowCount(len(backups))

        for r, b in enumerate(backups):
            label = "auto" if "auto" in b["name"] else \
                    "restore" if "before_restore" in b["name"] else "manual"
            color = {"auto": "#1B6FC8", "restore": "#D35400",
                     "manual": "#1E8449"}.get(label, "#1E2A3A")
            badge = {"auto": "🤖 Tự động", "restore": "🔄 Trước KP",
                     "manual": "👤 Thủ công"}.get(label, label)

            cells = [b["name"], f"{b['size_kb']} KB", b["modified"]]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 0:
                    item.setForeground(QColor(color))
                    item.setToolTip(badge)
                self._tbl.setItem(r, c, item)

            # Nút thao tác
            cell_w = QWidget()
            cl = QHBoxLayout(cell_w)
            cl.setContentsMargins(4, 2, 4, 2)
            cl.setSpacing(4)

            btn_restore = QPushButton("🔄 Khôi phục")
            btn_restore.setObjectName("btn_small")
            btn_restore.setStyleSheet(
                "QPushButton{background:#D35400;color:white;border-radius:4px;"
                "padding:3px 8px;font-size:9pt;border:none;}"
                "QPushButton:hover{background:#E55E0A;}")
            btn_restore.clicked.connect(
                lambda _, p=b["path"], n=b["name"]: self._restore_backup(p, n))

            btn_delete = QPushButton("🗑️ Xóa")
            btn_delete.setObjectName("btn_small")
            btn_delete.setStyleSheet(
                "QPushButton{background:#C0392B;color:white;border-radius:4px;"
                "padding:3px 8px;font-size:9pt;border:none;}"
                "QPushButton:hover{background:#D44232;}")
            btn_delete.clicked.connect(
                lambda _, p=b["path"], n=b["name"]: self._delete_backup(p, n))

            cl.addWidget(btn_restore)
            cl.addWidget(btn_delete)
            self._tbl.setCellWidget(r, 3, cell_w)

        self._lbl_count.setText(
            f"Tổng {len(backups)} bản sao lưu  |  "
            f"Thư mục: {self.backup_engine.get_backup_dir()}")
        self._update_status_label()
        self._lbl_dir.setText(self.backup_engine.get_backup_dir())

    def _update_status_label(self):
        backups = self.backup_engine.list_backups()
        last    = backups[0]["modified"] if backups else "Chưa có"
        self._lbl_auto_status.setText(
            f"🟢  Sao lưu tự động đang hoạt động  |  Lần cuối: {last}")
        self._lbl_auto_status.setStyleSheet(
            "font-size:10pt;font-weight:bold;color:#1E8449;")

    def _start_status_timer(self):
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_status_label)
        self._timer.start(30_000)   # cập nhật nhãn mỗi 30 giây

    # ─── Hành động ───────────────────────────────────────────────
    def _backup_now(self):
        try:
            path = self.backup_engine.backup_now("manual")
            QMessageBox.information(
                self, "Sao lưu thành công",
                f"✅  Đã tạo bản sao lưu:\n{path.name}")
            self.load_data()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi sao lưu", str(e))

    def _apply_auto_settings(self):
        minutes   = self.spn_interval.value()
        max_count = self.spn_max.value()
        self.settings.set("backup_interval_minutes", minutes)
        self.settings.set("backup_max_count", max_count)
        self.backup_engine.max_backups = max_count
        self.backup_engine.start_auto_backup(minutes)
        QMessageBox.information(
            self, "Đã áp dụng",
            f"✅  Sao lưu tự động mỗi {minutes} phút, giữ tối đa {max_count} bản.")

    def _restore_backup(self, path, name):
        reply = QMessageBox.question(
            self, "Xác nhận khôi phục",
            f"Khôi phục từ bản sao lưu:\n{name}\n\n"
            "⚠️  Dữ liệu hiện tại sẽ được lưu lại trước khi khôi phục.\n"
            "Chương trình cần KHỞI ĐỘNG LẠI sau khi khôi phục.\n\n"
            "Bạn có chắc chắn muốn tiếp tục?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        ok = self.backup_engine.restore(path)
        if ok:
            QMessageBox.information(
                self, "Khôi phục thành công",
                "✅  Đã khôi phục dữ liệu.\n\nVui lòng khởi động lại chương trình.")
        else:
            QMessageBox.critical(
                self, "Lỗi", "Không thể khôi phục. Vui lòng kiểm tra file sao lưu.")
        self.load_data()

    def _restore_from_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn file sao lưu", "", "Database (*.db)")
        if not path:
            return
        self._restore_backup(path, Path(path).name)

    def _delete_backup(self, path, name):
        reply = QMessageBox.question(
            self, "Xóa bản sao lưu",
            f"Xóa vĩnh viễn:\n{name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                Path(path).unlink(missing_ok=True)
                self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def _open_backup_dir(self):
        import subprocess, sys
        d = self.backup_engine.get_backup_dir()
        try:
            if sys.platform.startswith("win"):
                os.startfile(d)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", d])
            else:
                subprocess.Popen(["xdg-open", d])
        except Exception:
            QMessageBox.information(self, "Thư mục sao lưu", d)
