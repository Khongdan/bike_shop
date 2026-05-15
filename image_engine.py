# image_engine.py – Quản lý ảnh sản phẩm
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFilter
import shutil
import hashlib

# ── Thư mục lưu ảnh ──────────────────────────────────────────────────────────
IMG_DIR = Path.home() / ".bike_shop" / "product_images"
IMG_DIR.mkdir(parents=True, exist_ok=True)

# ── Kích thước chuẩn ─────────────────────────────────────────────────────────
THUMB_SIZE  = (80,  80)    # thumbnail trong bảng danh sách
MEDIUM_SIZE = (300, 300)   # ảnh hiển thị trong form chi tiết
FULL_SIZE   = (800, 800)   # ảnh lưu gốc (scale down nếu lớn hơn)
LABEL_IMG_SIZE = (120, 120)  # ảnh trên nhãn QR

PLACEHOLDER_COLOR = "#DFE4EC"
PLACEHOLDER_ICON  = "#8A95A3"

SUPPORTED_FORMATS = {
    ".jpg", ".jpeg", ".png", ".bmp",
    ".gif", ".webp", ".tiff", ".tif"
}


def _get_img_path(product_code: str, size: str = "full") -> Path:
    """size: 'full' | 'thumb' | 'medium'"""
    safe_code = product_code.replace("/", "_").replace("\\", "_")
    return IMG_DIR / f"{safe_code}_{size}.jpg"


def has_image(product_code: str) -> bool:
    return _get_img_path(product_code, "full").exists()


def get_image_path(product_code: str, size: str = "full") -> Path | None:
    p = _get_img_path(product_code, size)
    return p if p.exists() else None


def save_product_image(product_code: str, source_path: str) -> dict:
    """
    Lưu ảnh sản phẩm từ file nguồn.
    Tự động resize và tạo thumbnail.
    Trả về dict chứa các đường dẫn đã lưu.
    """
    src = Path(source_path)
    if not src.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {source_path}")
    if src.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Định dạng không hỗ trợ: {src.suffix}\n"
            f"Chỉ hỗ trợ: {', '.join(sorted(SUPPORTED_FORMATS))}")

    img = Image.open(src).convert("RGB")

    # Auto-orient dựa theo EXIF
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass

    paths = {}

    # Lưu ảnh full
    full_img = _resize_contain(img, FULL_SIZE)
    full_path = _get_img_path(product_code, "full")
    full_img.save(str(full_path), "JPEG", quality=88, optimize=True)
    paths["full"] = full_path

    # Lưu ảnh medium
    med_img  = _resize_contain(img, MEDIUM_SIZE)
    med_path = _get_img_path(product_code, "medium")
    med_img.save(str(med_path), "JPEG", quality=85, optimize=True)
    paths["medium"] = med_path

    # Lưu thumbnail (crop vuông ở giữa)
    thumb     = _crop_center_square(img, THUMB_SIZE[0])
    thumb_path = _get_img_path(product_code, "thumb")
    thumb.save(str(thumb_path), "JPEG", quality=82, optimize=True)
    paths["thumb"] = thumb_path

    return paths


def delete_product_image(product_code: str):
    """Xóa tất cả ảnh của sản phẩm."""
    for size in ("full", "medium", "thumb"):
        p = _get_img_path(product_code, size)
        p.unlink(missing_ok=True)


def copy_product_image(from_code: str, to_code: str):
    """Nhân đôi ảnh từ sản phẩm này sang sản phẩm khác."""
    for size in ("full", "medium", "thumb"):
        src = _get_img_path(from_code, size)
        dst = _get_img_path(to_code, size)
        if src.exists():
            shutil.copy2(str(src), str(dst))


# ─── Tạo ảnh placeholder (khi chưa có ảnh) ───────────────────────────────────
def make_placeholder(size: tuple[int, int] = MEDIUM_SIZE,
                     text: str = "Chưa có ảnh") -> Image.Image:
    img  = Image.new("RGB", size, PLACEHOLDER_COLOR)
    draw = ImageDraw.Draw(img)

    # Vẽ icon máy ảnh đơn giản bằng hình học
    cx, cy = size[0] // 2, size[1] // 2
    r      = min(size) // 5
    draw.ellipse(
        [(cx - r, cy - r), (cx + r, cy + r)],
        outline=PLACEHOLDER_ICON, width=3
    )
    draw.rectangle(
        [(cx - r * 2, cy - r - 12), (cx + r * 2, cy + r + 12)],
        outline=PLACEHOLDER_ICON, width=2
    )
    # Chữ
    try:
        from PIL import ImageFont
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        font = None
        for c in candidates:
            if Path(c).exists():
                font = ImageFont.truetype(c, max(10, min(size) // 12))
                break
        if not font:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), text, font=font)
        tw   = bbox[2] - bbox[0]
        draw.text(
            (cx - tw // 2, cy + r + 18),
            text, font=font, fill=PLACEHOLDER_ICON
        )
    except Exception:
        pass

    return img


# ─── Tạo thumbnail từ PIL Image → QPixmap (dùng trong PyQt) ──────────────────
def pil_to_qpixmap(pil_img: Image.Image):
    """Chuyển PIL Image sang QPixmap để hiển thị trong PyQt6."""
    from PyQt6.QtGui import QPixmap, QImage
    import io
    buf = io.BytesIO()
    pil_img = pil_img.convert("RGB")
    pil_img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    qimg = QImage()
    qimg.loadFromData(buf.read())
    return QPixmap.fromImage(qimg)


def load_thumbnail_pixmap(product_code: str, size: tuple[int, int] = THUMB_SIZE):
    """Tải thumbnail sản phẩm thành QPixmap. Trả placeholder nếu chưa có ảnh."""
    from PyQt6.QtGui import QPixmap
    thumb_path = _get_img_path(product_code, "thumb")
    if thumb_path.exists():
        px = QPixmap(str(thumb_path))
        if not px.isNull():
            return px.scaled(
                size[0], size[1],
                __import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.AspectRatioMode.KeepAspectRatio,
                __import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.TransformationMode.SmoothTransformation
            )
    # Tạo placeholder
    ph = make_placeholder(size, "")
    return pil_to_qpixmap(ph)


def load_medium_pixmap(product_code: str):
    """Tải ảnh medium thành QPixmap."""
    from PyQt6.QtGui import QPixmap
    med_path = _get_img_path(product_code, "medium")
    if med_path.exists():
        px = QPixmap(str(med_path))
        if not px.isNull():
            return px
    ph = make_placeholder(MEDIUM_SIZE)
    return pil_to_qpixmap(ph)


# ─── Tiện ích xử lý ảnh ──────────────────────────────────────────────────────
def _resize_contain(img: Image.Image, max_size: tuple[int, int]) -> Image.Image:
    """Resize giữ tỷ lệ, không crop, nền trắng nếu cần."""
    img.thumbnail(max_size, Image.LANCZOS)
    bg = Image.new("RGB", max_size, "#FFFFFF")
    offset = (
        (max_size[0] - img.width)  // 2,
        (max_size[1] - img.height) // 2,
    )
    bg.paste(img, offset)
    return bg


def _crop_center_square(img: Image.Image, size: int) -> Image.Image:
    """Crop hình vuông từ giữa ảnh rồi resize."""
    w, h   = img.size
    side   = min(w, h)
    left   = (w - side) // 2
    top    = (h - side) // 2
    img    = img.crop((left, top, left + side, top + side))
    return img.resize((size, size), Image.LANCZOS)


def get_image_info(product_code: str) -> dict:
    """Trả về thông tin ảnh (kích thước, dung lượng…)."""
    full = _get_img_path(product_code, "full")
    if not full.exists():
        return {"has_image": False}
    stat = full.stat()
    try:
        img = Image.open(str(full))
        w, h = img.size
    except Exception:
        w = h = 0
    return {
        "has_image": True,
        "width":     w,
        "height":    h,
        "size_kb":   stat.st_size // 1024,
        "path":      str(full),
    }
