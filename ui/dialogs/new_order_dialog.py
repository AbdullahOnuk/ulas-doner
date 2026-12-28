"""Yeni adisyon açılmadan önce ilk ürünün seçildiği pencere."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QScrollArea,
    QPushButton,
)
from ui.utils import cls
from ui.widgets import ResponsiveProductGrid


class NewOrderMenu(QDialog):
    def __init__(self, db, table_id, title, parent=None):
        super().__init__(parent)
        self.db, self.table_id, self.pid = db, table_id, None
        self.setWindowTitle(title)
        self.resize(1120, 700)
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        lab = QLabel(title)
        cls(lab, "title")
        head.addWidget(lab)
        head.addStretch()
        root.addLayout(head)
        tabs = QTabWidget()
        root.addWidget(tabs, 1)
        for kind, title in [
            ("YEMEK", "🍽  YEMEK"),
            ("YAN_URUN", "🍟  YAN ÜRÜN"),
            ("ICECEK", "🥤  İÇECEK"),
        ]:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            sc.setWidget(ResponsiveProductGrid(db.products(kind, True), self.choose, max_columns=4))
            tabs.addTab(sc, title)
        cancel = QPushButton("İPTAL")
        cancel.clicked.connect(self.reject)
        root.addWidget(cancel)

    def choose(self, pid):
        self.pid = pid
        self.accept()
