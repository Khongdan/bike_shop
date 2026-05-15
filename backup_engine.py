# backup_engine.py – Sao lưu dữ liệu tự động & thủ công
import shutil
import sqlite3
import threading
from datetime import datetime
from pathlib import Path


class BackupEngine:
    """
    Sao lưu SQLite bằng phương thức backup() chính thức (hot backup — không cần
    khóa database, an toàn khi chương trình đang chạy).
    """

    def __init__(self, db_path: str, backup_dir: str = None, max_backups: int = 30):
        self.db_path    = Path(db_path)
        self.backup_dir = Path(backup_dir) if backup_dir else \
                          self.db_path.parent / "backups"
        self.max_backups = max_backups
        self._timer: threading.Timer | None = None
        self._lock  = threading.Lock()
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    # ─── Sao lưu thủ công ────────────────────────────────────────
    def backup_now(self, label: str = "manual") -> Path:
        """Tạo một bản sao lưu ngay lập tức. Trả về đường dẫn file."""
        ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = self.backup_dir / f"bikeshop_{ts}_{label}.db"
        with self._lock:
            src = sqlite3.connect(str(self.db_path))
            dst = sqlite3.connect(str(out_path))
            src.backup(dst)
            dst.close()
            src.close()
        self._prune_old_backups()
        return out_path

    # ─── Sao lưu tự động theo lịch ───────────────────────────────
    def start_auto_backup(self, interval_minutes: int = 60):
        """Khởi động bộ hẹn giờ sao lưu tự động."""
        self.stop_auto_backup()
        self._interval = interval_minutes * 60
        self._schedule_next()

    def stop_auto_backup(self):
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _schedule_next(self):
        self._timer = threading.Timer(self._interval, self._auto_tick)
        self._timer.daemon = True
        self._timer.start()

    def _auto_tick(self):
        try:
            self.backup_now("auto")
        except Exception:
            pass
        self._schedule_next()   # tự lên lịch lần tiếp theo

    # ─── Quản lý danh sách bản sao lưu ───────────────────────────
    def list_backups(self) -> list[dict]:
        """Trả về danh sách các bản sao lưu, mới nhất trước."""
        files = sorted(self.backup_dir.glob("bikeshop_*.db"), reverse=True)
        result = []
        for f in files:
            stat = f.stat()
            result.append({
                "name":     f.name,
                "path":     str(f),
                "size_kb":  stat.st_size // 1024,
                "modified": datetime.fromtimestamp(stat.st_mtime)
                                    .strftime("%d/%m/%Y %H:%M:%S"),
            })
        return result

    def _prune_old_backups(self):
        """Xóa bản sao lưu cũ nếu vượt quá giới hạn."""
        files = sorted(self.backup_dir.glob("bikeshop_*.db"))
        while len(files) > self.max_backups:
            files[0].unlink(missing_ok=True)
            files.pop(0)

    def restore(self, backup_path: str) -> bool:
        """Khôi phục từ bản sao lưu. TẠO backup hiện tại trước khi khôi phục."""
        try:
            # Backup bản hiện tại trước khi ghi đè
            self.backup_now("before_restore")
            src = sqlite3.connect(backup_path)
            dst = sqlite3.connect(str(self.db_path))
            src.backup(dst)
            dst.close()
            src.close()
            return True
        except Exception:
            return False

    def get_backup_dir(self) -> str:
        return str(self.backup_dir)
