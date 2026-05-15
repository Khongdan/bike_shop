# settings_engine.py – Lưu và đọc cài đặt chương trình (JSON file)
import json
from pathlib import Path


class SettingsEngine:
    """Quản lý cài đặt ứng dụng lưu dưới dạng JSON."""

    DEFAULTS = {
        "shop_name":                "Cửa hàng xe đạp",
        "shop_address":             "",
        "shop_phone":               "",
        "shop_tax_code":            "",
        "backup_interval_minutes":  60,
        "backup_max_count":         30,
        "auto_backup_enabled":      True,
        "invoice_prefix":           "HD",
        "repair_prefix":            "SC",
        "low_stock_warning":        True,
        "default_tax_pct":          0.0,
        "currency_symbol":          "₫",
        "theme":                    "light",
        "window_maximized":         False,
    }

    def __init__(self, config_dir: str = None):
        if config_dir:
            self._path = Path(config_dir) / "settings.json"
        else:
            self._path = Path.home() / ".bike_shop" / "settings.json"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data = dict(self.DEFAULTS)
        self._load()

    def _load(self):
        if self._path.exists():
            try:
                saved = json.loads(self._path.read_text(encoding="utf-8"))
                self._data.update(saved)
            except Exception:
                pass

    def save(self):
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def get(self, key, default=None):
        return self._data.get(key, default if default is not None
                              else self.DEFAULTS.get(key))

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def set_many(self, pairs: dict):
        self._data.update(pairs)
        self.save()

    def all(self) -> dict:
        return dict(self._data)
