"""Adisyonların salon/dışarı bilgisini tutarlı biçimde gösterir."""

import re


def order_labels(order):
    """Tip, kısa masa kodu ve açıklayıcı başlığı döndürür."""
    if order["order_type"] != "MASA":
        return "Gel-al", "—", "Gel-al"
    area = order["area_name"] or "Bölge belirtilmemiş"
    table = order["table_name"] or "Masa belirtilmemiş"
    normalized = area.strip().upper()
    if normalized == "SALON":
        kind, prefix = "Salon", "S"
    elif normalized in ("DIŞARI", "DISARI"):
        kind, prefix = "Dışarı", "D"
    else:
        return area, table, f"{area} · {table}"
    match = re.fullmatch(r"MASA\s+(\d+)", table.strip(), re.IGNORECASE)
    code = f"{prefix}-{int(match.group(1)):02d}" if match else f"{prefix} · {table}"
    return kind, code, f"{kind} · {table.title()}"
