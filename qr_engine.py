# qr_engine.py – Tạo, lưu và in mã QR cho sản phẩm
import io
import json
from pathlib import Path
import qrcode
from qrcode.image.pil import PilImage
from PIL import Image, ImageDraw, ImageFont


# ─── Cấu hình mặc định ────────────────────────────────────────────────────────
QR_DIR = Path.home() / ".bike_shop" / "qrcodes"
QR_DIR.mkdir(parents=True, exist_ok=True)

# Kích thước ảnh thẻ sản phẩm (px) để in nhãn
LABEL_W  = 400   # chiều rộng nhãn
LABEL_H  = 220   # chiều cao nhãn
QR_SIZE  = 180   # kích thước QR trên nhãn


def _get_font(size=12):
    """Lấy font hệ thống hoặc dùng default."""
    candidates = [
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        # Windows
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _get_font_bold(size=12):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return _get_font(size)


# ─── Tạo dữ liệu QR ──────────────────────────────────────────────────────────
def make_qr_data(product: dict) -> str:
    """
    Mã hoá thông tin sản phẩm vào QR dưới dạng JSON nhỏ gọn.
    Máy quét QR (điện thoại, máy quét USB) sẽ đọc được chuỗi này.
    """
    payload = {
        "id":    product.get("id", 0),
        "code":  product.get("code", ""),
        "name":  product.get("name", ""),
        "price": int(product.get("selling_price", 0)),
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def parse_qr_data(raw: str) -> dict | None:
    """Giải mã chuỗi QR → dict sản phẩm. Trả None nếu không hợp lệ."""
    raw = raw.strip()
    try:
        data = json.loads(raw)
        if "code" in data or "id" in data:
            return data
    except Exception:
        pass
    # Thử coi như mã sản phẩm thuần (plain code)
    if raw:
        return {"code": raw}
    return None


# ─── Tạo ảnh QR đơn ──────────────────────────────────────────────────────────
def generate_qr_image(data: str, box_size: int = 8, border: int = 2) -> Image.Image:
    """Tạo ảnh QR từ chuỗi dữ liệu, trả về PIL Image."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1B3A6B", back_color="white")
    return img.get_image()


# ─── Tạo nhãn sản phẩm có QR ─────────────────────────────────────────────────
def generate_product_label(product: dict) -> Image.Image:
    """
    Tạo ảnh nhãn sản phẩm gồm: ảnh SP (nếu có) + QR + tên + mã + giá.
    Phù hợp để in nhãn dán lên sản phẩm hoặc kệ hàng.
    """
    qr_data = make_qr_data(product)
    qr_img  = generate_qr_image(qr_data, box_size=6, border=1)
    qr_img  = qr_img.resize((QR_SIZE, QR_SIZE), Image.LANCZOS)

    # Thử load ảnh sản phẩm thực nếu có
    product_img = None
    code = product.get("code", "")
    if code:
        from pathlib import Path as _Path
        img_path = Path.home() / ".bike_shop" / "product_images" / f"{code}_thumb.jpg"
        if img_path.exists():
            try:
                product_img = Image.open(str(img_path)).convert("RGB")
                product_img = product_img.resize((QR_SIZE, QR_SIZE), Image.LANCZOS)
            except Exception:
                product_img = None

    # Tính chiều rộng nhãn: có ảnh SP thì rộng hơn
    has_prod_img = product_img is not None
    total_w = LABEL_W + (QR_SIZE + 12 if has_prod_img else 0)
    label = Image.new("RGB", (total_w, LABEL_H), "#FFFFFF")
    draw  = ImageDraw.Draw(label)

    # Viền nhãn
    draw.rectangle([(1, 1), (total_w - 2, LABEL_H - 2)],
                   outline="#1B3A6B", width=2)

    # Dán ảnh sản phẩm bên trái (nếu có)
    cur_x = 12
    if has_prod_img:
        img_y = (LABEL_H - QR_SIZE) // 2
        label.paste(product_img, (cur_x, img_y))
        draw.rectangle(
            [(cur_x - 1, img_y - 1),
             (cur_x + QR_SIZE, img_y + QR_SIZE)],
            outline="#DFE4EC", width=1)
        cur_x += QR_SIZE + 12

    # Dán QR
    qr_x = cur_x
    qr_y = (LABEL_H - QR_SIZE) // 2
    label.paste(qr_img, (qr_x, qr_y))

    # Đường kẻ phân cách
    sx = qr_x + QR_SIZE + 6
    draw.line([(sx, 8), (sx, LABEL_H - 8)], fill="#DFE4EC", width=1)

    # Vùng text bên phải QR
    tx = sx + 12
    ty = 22

    font_name  = _get_font_bold(14)
    font_code  = _get_font(11)
    font_price = _get_font_bold(15)

    # Tên sản phẩm (tự ngắt dòng)
    name  = product.get("name", "")
    max_w = total_w - tx - 10
    words = name.split()
    lines = []; line = ""
    for w in words:
        test = f"{line} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font_name)
        if bbox[2] <= max_w:
            line = test
        else:
            if line: lines.append(line)
            line = w
    if line: lines.append(line)

    for ln in lines[:3]:
        draw.text((tx, ty), ln, font=font_name, fill="#1B3A6B")
        ty += 21
    ty += 4
    draw.text((tx, ty), f"Mã: {code}", font=font_code, fill="#5D6D7E")
    ty += 18
    price = int(product.get("selling_price", 0))
    draw.text((tx, ty + 8), f"{price:,} đ", font=font_price, fill="#1E8449")

    return label


# ─── Lưu & lấy đường dẫn QR ──────────────────────────────────────────────────
def get_qr_path(product_code: str) -> Path:
    return QR_DIR / f"qr_{product_code}.png"


def get_label_path(product_code: str) -> Path:
    return QR_DIR / f"label_{product_code}.png"


def save_product_qr(product: dict) -> tuple[Path, Path]:
    """
    Lưu ảnh QR đơn và ảnh nhãn sản phẩm.
    Trả về (qr_path, label_path).
    """
    code  = product.get("code", "unknown")
    data  = make_qr_data(product)

    qr_img    = generate_qr_image(data, box_size=10)
    label_img = generate_product_label(product)

    qr_path    = get_qr_path(code)
    label_path = get_label_path(code)

    qr_img.save(str(qr_path), "PNG")
    label_img.save(str(label_path), "PNG")

    return qr_path, label_path


# ─── In hàng loạt nhiều QR trên 1 trang A4 ───────────────────────────────────
def generate_sheet(products: list[dict], cols: int = 2) -> Image.Image:
    """
    Tạo ảnh tờ nhãn A4 chứa nhiều nhãn sản phẩm (dùng để in hàng loạt).
    """
    pad    = 16
    gap    = 10
    rows   = (len(products) + cols - 1) // cols
    sheet_w = cols * LABEL_W + (cols + 1) * gap
    sheet_h = rows * LABEL_H + (rows + 1) * gap

    sheet = Image.new("RGB", (sheet_w, sheet_h), "#F0F2F5")
    draw  = ImageDraw.Draw(sheet)

    for idx, product in enumerate(products):
        col = idx % cols
        row = idx // cols
        x   = gap + col * (LABEL_W + gap)
        y   = gap + row * (LABEL_H + gap)
        label = generate_product_label(product)
        sheet.paste(label, (x, y))

    return sheet


def save_qr_sheet(products: list[dict], filepath: str):
    """Lưu tờ nhãn hàng loạt ra file."""
    sheet = generate_sheet(products)
    sheet.save(filepath, "PNG", dpi=(150, 150))
