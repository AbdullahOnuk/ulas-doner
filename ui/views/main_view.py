"""Ana pencerenin başlığı, menü düğmeleri, istatistik ve masa alanları."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QScrollArea,
    QFrame,
)
from ui.utils import cls, build_logo_pixmap


def build_main_view(self):
    root = QWidget()
    self.setCentralWidget(root)
    v = QVBoxLayout(root)
    v.setContentsMargins(16, 10, 16, 8)
    v.setSpacing(8)

    top = QHBoxLayout()
    brand_wrap = QHBoxLayout()
    brand_wrap.setSpacing(12)
    logo = QLabel()
    logo.setPixmap(build_logo_pixmap(58))
    logo.setFixedSize(58, 58)
    brand_wrap.addWidget(logo)
    logo_box = QVBoxLayout()
    logo_box.setSpacing(0)
    title = QLabel("ULAŞ DÖNER")
    title.setStyleSheet("font-size:24pt;font-weight:950;color:#ff9b22;")
    sub = QLabel("ADİSYON & KASA YÖNETİMİ")
    cls(sub, "subtitle")
    logo_box.addWidget(title)
    logo_box.addWidget(sub)
    brand_wrap.addLayout(logo_box)
    top.addLayout(brand_wrap)
    top.addStretch()
    self.clock = QLabel()
    self.clock.setStyleSheet("font-size:15pt;font-weight:900;")
    top.addWidget(self.clock)
    v.addLayout(top)

    actions = QHBoxLayout()
    actions.setSpacing(7)
    buttons = [
        ("✎  MENÜ", self.products, "primary"),
        ("🛍  GEL AL", self.takeaway, "success"),
        ("🖨  GÜN SONU", self.dayend, "purple"),
        ("🪑  MASALAR", self.tables, "warning"),
        ("📋  GEÇMİŞ", self.history, "ghost"),
        ("📊  RAPORLAR", self.reports, "ghost"),
    ]
    for text, fn, style in buttons:
        b = QPushButton(text)
        b.setMinimumHeight(44)
        cls(b, style)
        b.clicked.connect(fn)
        actions.addWidget(b)
    v.addLayout(actions)

    self.stats = QHBoxLayout()
    self.stats.setSpacing(8)
    v.addLayout(self.stats)

    self.tabs = QTabWidget()
    v.addWidget(self.tabs, 1)
    self.area_rows = {}
    self.area_scrolls = {}
    for a in self.db.areas():
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(4, 2, 4, 2)
        lay.setSpacing(3)
        h = QLabel(a["name"])
        h.setStyleSheet("font-size:18pt;font-weight:900;")
        lay.addWidget(h)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(
            "QScrollArea{background:transparent;} QWidget{background:transparent;}"
        )
        host = QWidget()
        host.setStyleSheet("background:transparent;")
        rows = QVBoxLayout(host)
        rows.setContentsMargins(10, 8, 10, 10)
        rows.setSpacing(12)
        rows.setAlignment(Qt.AlignTop)
        scroll.setWidget(host)
        lay.addWidget(scroll, 1)
        self.area_rows[a["id"]] = rows
        self.area_scrolls[a["id"]] = scroll
        self.tabs.addTab(page, a["name"])

    self.footer_info = QLabel()
    cls(self.footer_info, "subtitle")
    self.footer_info.setContentsMargins(2, 0, 2, 0)
    v.addWidget(self.footer_info)
