"""Sipariş ekranının yerleşimi. Burada ödeme alınmaz, veritabanına yazılmaz."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSplitter,
    QWidget,
    QTabWidget,
    QFrame,
    QScrollArea,
    QPlainTextEdit,
    QPushButton,
)
from ui.utils import cls


def build_order_view(self):
    """Verilen OrderDialog üzerine düğmeleri ve alanları yerleştirir.

    self, çağıran sipariş penceresidir. self.pay_btn gibi alanlar sayesinde
    pencere, burada oluşturulan düğmelere daha sonra olay bağlayabilir.
    """
    root = QVBoxLayout(self)
    root.setContentsMargins(16, 12, 16, 12)

    head = QHBoxLayout()
    title_lab = QLabel(self.title_text)
    cls(title_lab, "title")
    head.addWidget(title_lab)
    head.addStretch()
    self.total = QLabel()
    self.total.setStyleSheet("font-size:22pt;font-weight:950;color:#6ee7a0;")
    head.addWidget(self.total)
    root.addLayout(head)

    # Sol tarafta ürünler, sağ tarafta mevcut sipariş bulunur.
    body = QHBoxLayout()
    body.setSpacing(0)
    splitter = QSplitter(Qt.Horizontal)
    splitter.setChildrenCollapsible(False)

    left_panel = QWidget()
    left_layout = QVBoxLayout(left_panel)
    left_layout.setContentsMargins(0, 0, 0, 0)
    self.tabs = QTabWidget()
    left_layout.addWidget(self.tabs)
    left_panel.setMinimumWidth(650)
    splitter.addWidget(left_panel)

    right_panel = QFrame()
    cls(right_panel, "panel")
    right = QVBoxLayout(right_panel)
    right.setSpacing(10)
    rh = QHBoxLayout()
    rtitle = QLabel("SİPARİŞ")
    rtitle.setStyleSheet("font-size:15pt;font-weight:900;")
    rh.addWidget(rtitle)
    rh.addStretch()
    self.count_lab = QLabel()
    self.count_lab.setStyleSheet("color:#8fa0b5;")
    rh.addWidget(self.count_lab)
    right.addLayout(rh)

    self.items_host = QWidget()
    self.items_layout = QVBoxLayout(self.items_host)
    self.items_layout.setContentsMargins(0, 0, 0, 0)
    self.items_layout.setSpacing(8)
    self.items_layout.addStretch()
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(self.items_host)
    scroll.setStyleSheet("background:transparent;")
    right.addWidget(scroll, 1)

    meta_frame = QFrame()
    cls(meta_frame, "card")
    meta_layout = QVBoxLayout(meta_frame)
    meta_layout.setContentsMargins(10, 10, 10, 10)
    meta_layout.setSpacing(8)
    meta_layout.addWidget(QLabel("Sipariş Notu"))
    self.note_edit = QPlainTextEdit()
    self.note_edit.setPlaceholderText("Örn. soğansız, acısız, ekstra sos...")
    self.note_edit.setFixedHeight(66)
    meta_layout.addWidget(self.note_edit)
    self.address_wrap = QWidget()
    aw = QVBoxLayout(self.address_wrap)
    aw.setContentsMargins(0, 0, 0, 0)
    aw.setSpacing(6)
    aw.addWidget(QLabel("Adres / Müşteri Bilgisi"))
    self.address_edit = QPlainTextEdit()
    self.address_edit.setPlaceholderText(
        "Kurye için müşteri adı, telefon, adres, apartman, daire vb."
    )
    self.address_edit.setFixedHeight(86)
    aw.addWidget(self.address_edit)
    meta_layout.addWidget(self.address_wrap)
    self.address_wrap.setVisible(self.is_takeaway)
    right.addWidget(meta_frame)

    self.pay_btn = QPushButton("💳  ÖDEME AL")
    cls(self.pay_btn, "success")
    self.preview_btn = QPushButton("👁  FİŞ ÖNİZLEME")
    self.print_btn = QPushButton("🖨  FİŞ YAZDIR")
    self.close_btn = QPushButton("KAPAT")
    right.addWidget(self.pay_btn)
    right.addWidget(self.preview_btn)
    right.addWidget(self.print_btn)
    right.addWidget(self.close_btn)
    right_panel.setMinimumWidth(430)
    splitter.addWidget(right_panel)
    splitter.setStretchFactor(0, 9)
    splitter.setStretchFactor(1, 5)
    splitter.setSizes([930, 500])
    body.addWidget(splitter)
    root.addLayout(body, 1)
