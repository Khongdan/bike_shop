# helpers.py - Utility functions for the application


def format_vnd(amount):
    """Format a number as Vietnamese Dong currency."""
    try:
        return f"{int(float(amount)):,} ₫"
    except (ValueError, TypeError):
        return "0 ₫"


def parse_number(text):
    """Parse a formatted number string to float."""
    if isinstance(text, (int, float)):
        return float(text)
    cleaned = text.replace("₫", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def format_quantity(qty):
    """Format quantity - show integer if whole number."""
    try:
        qty = float(qty)
        return f"{int(qty)}" if qty == int(qty) else f"{qty:.2f}"
    except (ValueError, TypeError):
        return "0"


def format_date(dt_str):
    """Format datetime string to Vietnamese format."""
    if not dt_str:
        return ""
    try:
        from datetime import datetime
        if "T" in dt_str:
            dt = datetime.fromisoformat(dt_str)
        else:
            dt = datetime.strptime(dt_str[:19], "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return dt_str[:10] if dt_str else ""
