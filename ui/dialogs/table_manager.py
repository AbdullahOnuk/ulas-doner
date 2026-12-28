from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from ui.utils import cls, money, info


class TableManager(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Masa Yönetimi")
        self.resize(700, 540)
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel("MASA YÖNETİMİ")
        cls(title, "title")
        head.addWidget(title)
        head.addStretch()
        root.addLayout(head)
        add_panel = QFrame()
        cls(add_panel, "panel")
        form = QHBoxLayout(add_panel)
        form.setContentsMargins(14, 12, 14, 12)
        self.area = QComboBox()
        for area in db.areas():
            self.area.addItem(area["name"], area["id"])
        self.name = QLineEdit()
        self.name.setPlaceholderText("Örn. MASA 9")
        add = QPushButton("＋  MASA EKLE")
        cls(add, "primary")
        form.addWidget(QLabel("Bölüm"))
        form.addWidget(self.area)
        form.addWidget(QLabel("Masa adı"))
        form.addWidget(self.name, 1)
        form.addWidget(add)
        root.addWidget(add_panel)
        hint = QLabel("Silmek istediğiniz masanın yanındaki 🗑 butonuna basın. Dolu masa silinemez.")
        cls(hint, "subtitle")
        root.addWidget(hint)
        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setAlignment(Qt.AlignTop)
        self.list_layout.setSpacing(8)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.list_host)
        root.addWidget(scroll, 1)
        add.clicked.connect(self.add)
        self.area.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        while self.list_layout.count():
            x = self.list_layout.takeAt(0)
            if x.widget():
                x.widget().deleteLater()
        area_id = self.area.currentData()
        for t in self.db.tables(area_id):
            row = QFrame()
            cls(row, "card")
            h = QHBoxLayout(row)
            h.setContentsMargins(12, 8, 12, 8)
            name = QLabel(t["name"])
            name.setStyleSheet("font-size:12pt;font-weight:850;")
            status = QLabel("DOLU  •  " + money(t["total"]) if t["order_id"] else "BOŞ")
            status.setStyleSheet(
                "color:#6ee7a0;font-weight:800;"
                if t["order_id"]
                else "color:#8fa0b5;font-weight:700;"
            )
            h.addWidget(name)
            h.addStretch()
            h.addWidget(status)
            remove = QPushButton("🗑  SİL")
            cls(remove, "danger")
            remove.clicked.connect(lambda _, x=t: self.remove(x))
            h.addWidget(remove)
            self.list_layout.addWidget(row)

    def add(self):
        name = self.name.text().strip()
        if not name:
            info(self, "Eksik", "Masa adı girin.", QMessageBox.Warning)
            return
        try:
            self.db.add_table(self.area.currentData(), name)
            self.name.clear()
            self.refresh()
        except Exception as e:
            info(self, "Masa eklenemedi", str(e), QMessageBox.Warning)

    def remove(self, t):
        if (
            QMessageBox.question(
                self, "Masayı Sil", f"'{t['name']}' masasını kaldırmak istiyor musunuz?"
            )
            != QMessageBox.Yes
        ):
            return
        try:
            self.db.deactivate_table(t["id"])
            self.refresh()
        except Exception as e:
            info(self, "Masa silinemedi", str(e), QMessageBox.Warning)
