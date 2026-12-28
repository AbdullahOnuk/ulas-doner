"""Birden fazla ekranda kullanılan ürün kartı, masa düğmesi gibi bileşenler."""

from __future__ import annotations
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from .utils import cls, money
from .layout_helpers import responsive_columns


class ProductCard(QFrame):
    def __init__(self, p, clicked):
        super().__init__()
        cls(self, "card")
        self.setFixedSize(205, 224)
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(5)
        pic = QLabel()
        pic.setFixedSize(187, 142)
        pic.setAlignment(Qt.AlignCenter)
        path = p["image_path"] or ""
        if path and Path(path).exists():
            pm = QPixmap(path)
            pic.setPixmap(
                pm.scaled(pic.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            )
            pic.setStyleSheet("border-radius:10px;")
        else:
            pic.setText("🍽️")
            pic.setStyleSheet("font-size:46px;background:#1a2735;border-radius:10px;")
        v.addWidget(pic)
        name = QLabel(p["name"])
        name.setAlignment(Qt.AlignCenter)
        name.setWordWrap(True)
        name.setStyleSheet("font-weight:800;font-size:11pt;")
        v.addWidget(name)
        price = QLabel(money(p["price"]))
        price.setAlignment(Qt.AlignCenter)
        price.setStyleSheet("color:#6ee7a0;font-weight:900;font-size:12pt;")
        v.addWidget(price)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked = clicked
        self.pid = p["id"]

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked(self.pid)
        super().mouseReleaseEvent(e)


class OrderItemWidget(QFrame):
    def __init__(self, item, minus, plus, remove):
        super().__init__()
        cls(self, "card")
        self.setFixedHeight(76)
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 8, 10, 8)
        h.setSpacing(10)
        name_box = QVBoxLayout()
        name = QLabel(item["product_name"])
        name.setStyleSheet("font-size:11.5pt;font-weight:850;")
        sub = QLabel(f"{money(item['unit_price'])} / adet")
        sub.setStyleSheet("color:#91a0b3;font-size:9pt;")
        name_box.addWidget(name)
        name_box.addWidget(sub)
        h.addLayout(name_box, 1)

        minus_b = QPushButton("−")
        plus_b = QPushButton("+")
        for b in (minus_b, plus_b):
            b.setFixedSize(38, 38)
            b.setStyleSheet(
                "QPushButton{font-size:18pt;font-weight:900;padding:0;border-radius:9px;}"
            )
        cls(minus_b, "warning")
        cls(plus_b, "success")
        minus_b.clicked.connect(lambda: minus(item["id"]))
        plus_b.clicked.connect(lambda: plus(item["id"]))
        h.addWidget(minus_b)
        qty = QLabel(str(item["quantity"]))
        qty.setFixedWidth(34)
        qty.setAlignment(Qt.AlignCenter)
        qty.setStyleSheet("font-size:12pt;font-weight:900;")
        h.addWidget(qty)
        h.addWidget(plus_b)

        total = QLabel(money(item["quantity"] * item["unit_price"]))
        total.setFixedWidth(110)
        total.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        total.setStyleSheet("font-weight:900;font-size:11pt;")
        h.addWidget(total)

        trash = QPushButton("🗑")
        trash.setToolTip("Ürünü sil")
        trash.setFixedSize(42, 42)
        cls(trash, "danger")
        trash.clicked.connect(lambda: remove(item["id"]))
        h.addWidget(trash)


class StatCard(QFrame):
    def __init__(self, title, value, accent=""):
        super().__init__()
        cls(self, "card")
        self.setMinimumHeight(86)
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 12, 16, 12)
        t = QLabel(title)
        t.setStyleSheet("color:#8fa0b5;font-size:9.5pt;font-weight:700;")
        val = QLabel(value)
        val.setStyleSheet(
            "font-size:17pt;font-weight:950;" + (f"color:{accent};" if accent else "")
        )
        v.addWidget(t)
        v.addWidget(val)


class TableButton(QPushButton):
    def __init__(self, table, click):
        super().__init__()
        busy = bool(table["order_id"])
        self.setFixedSize(248, 154)
        self.setCursor(Qt.PointingHandCursor)
        # Durumu renk yanında metinle de belirt: renk tek başına yeterli değildir.
        background = "#38281c" if busy else "#122637"
        border = "#fb923c" if busy else "#426983"
        accent = "#ffb76b" if busy else "#a3d9f5"
        hover = "#493221" if busy else "#1c364b"
        self.setStyleSheet(
            f"QPushButton {{background:{background}; border:2px solid {border};"
            f"border-left:7px solid {border}; border-radius:15px; padding:8px;}}"
            f"QPushButton:hover {{background:{hover};}}"
            "QPushButton:focus {border:2px solid #ffffff;}"
        )
        status = "DOLU • AÇIK HESAP" if busy else "BOŞ • MÜSAİT"
        amount = money(table["total"]) if busy else "Yeni sipariş aç"
        self.setAccessibleName(f"{table['name']}, {status}, {amount}")
        self.setToolTip("Açık adisyonu görüntüle" if busy else "Yeni sipariş aç")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 13, 12, 13)
        layout.setSpacing(8)
        status_label = QLabel(status)
        status_label.setStyleSheet(
            f"color:{accent};font-size:9pt;font-weight:800;background:transparent;"
        )
        name_label = QLabel(table["name"])
        name_label.setStyleSheet(
            "color:#f4f7fb;font-size:18pt;font-weight:800;background:transparent;"
        )
        amount_label = QLabel(amount)
        amount_label.setStyleSheet(
            f"color:{accent};font-size:12pt;font-weight:600;background:transparent;"
        )
        for label in (status_label, name_label, amount_label):
            label.setAlignment(Qt.AlignCenter)
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            layout.addWidget(label)
        self.clicked.connect(lambda: click(table))


class ResponsiveProductGrid(QWidget):
    """Product grid that reflows cards instead of creating a horizontal scrollbar."""

    CARD_WIDTH = 205
    SPACING = 12
    MARGINS = 24

    def __init__(self, products, clicked, parent=None, max_columns=4):
        super().__init__(parent)
        self.products = list(products)
        self.clicked = clicked
        self.max_columns = max_columns
        self._last_columns = None
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(12, 12, 12, 12)
        self.grid.setHorizontalSpacing(self.SPACING)
        self.grid.setVerticalSpacing(self.SPACING)
        self.grid.setAlignment(Qt.AlignTop)
        QTimer.singleShot(0, self.rebuild)

    def column_count(self):
        return responsive_columns(
            self.width(), self.CARD_WIDTH, self.SPACING, self.MARGINS, 1, self.max_columns
        )

    def clear_cards(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def rebuild(self):
        columns = self.column_count()
        if columns == self._last_columns and self.grid.count():
            return
        self._last_columns = columns
        self.clear_cards()
        for col in range(self.max_columns):
            self.grid.setColumnStretch(col, 1 if col < columns else 0)
        for index, product in enumerate(self.products):
            row, col = divmod(index, columns)
            self.grid.addWidget(
                ProductCard(product, self.clicked), row, col, Qt.AlignHCenter | Qt.AlignTop
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        columns = self.column_count()
        if columns != self._last_columns:
            QTimer.singleShot(0, self.rebuild)
