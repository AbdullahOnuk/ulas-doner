from __future__ import annotations
import shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from paths import PRODUCT_IMAGE_DIR
import sqlite3
from ui.utils import cls, money, info


class ProductEditDialog(QDialog):
    def __init__(self, db, p=None, parent=None):
        super().__init__(parent)
        self.db, self.p, self.img = db, p, ""
        self.setWindowTitle("Ürün Ekle" if not p else "Ürün Düzenle")
        self.resize(600, 560)
        f = QFormLayout(self)
        self.name = QLineEdit(p["name"] if p else "")
        self.cat = QComboBox()
        for category in db.categories():
            self.cat.addItem(category["name"], category["id"])
        if p:
            self.cat.setCurrentIndex(self.cat.findData(p["category_id"]))
        self.price = QDoubleSpinBox()
        self.price.setRange(0, 100000)
        self.price.setDecimals(2)
        self.price.setValue(p["price"] if p else 0)
        self.preview = QLabel("Fotoğraf seçilmedi")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedSize(260, 180)
        self.preview.setStyleSheet("background:#172434;border-radius:12px;font-size:13pt;")
        if p and p["image_path"] and Path(p["image_path"]).exists():
            self.set_preview(p["image_path"])
        f.addRow("Ürün adı", self.name)
        f.addRow("Kategori", self.cat)
        f.addRow("Fiyat", self.price)
        f.addRow("Görsel", self.preview)
        pick = QPushButton("🖼  FOTOĞRAF SEÇ")
        f.addRow(pick)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        f.addRow(buttons)
        pick.clicked.connect(self.pick)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)

    def set_preview(self, path):
        pm = QPixmap(path)
        if not pm.isNull():
            self.preview.setPixmap(
                pm.scaled(
                    self.preview.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
            )
            self.img = path

    def pick(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ürün Görseli Seç", "", "Görseller (*.png *.jpg *.jpeg *.webp)"
        )
        if path:
            self.temp = path
            self.set_preview(path)

    def save(self):
        if not self.name.text().strip():
            info(self, "Eksik", "Ürün adı girin.", QMessageBox.Warning)
            return
        cid = self.cat.currentData()
        if not cid:
            info(self, "Hata", "Kategori seçin.", QMessageBox.Warning)
            return
        if self.price.value() <= 0:
            info(self, "Hata", "Fiyat en az 0,01 TL olmalı.", QMessageBox.Warning)
            return
        img = self.img
        dest = None
        try:
            if hasattr(self, "temp"):
                ext = Path(self.temp).suffix.lower()
                dest = PRODUCT_IMAGE_DIR / f"product_{datetime.now():%Y%m%d%H%M%S%f}{ext}"
                shutil.copy2(self.temp, dest)
                img = str(dest)
            if self.p:
                self.db.save_product(
                    self.p["id"], self.name.text(), cid, self.price.value(), img, 1
                )
            else:
                self.db.add_product(self.name.text(), cid, self.price.value(), img)
        except (sqlite3.Error, OSError, ValueError) as error:
            if dest:
                dest.unlink(missing_ok=True)
            message = (
                "Bu kategoride aynı isimde bir ürün var."
                if "UNIQUE constraint" in str(error)
                else str(error)
            )
            info(self, "Ürün kaydedilemedi", message, QMessageBox.Warning)
            return
        self.accept()


class ProductManager(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Menü Yönetimi")
        self.resize(1220, 780)
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel("MENÜ YÖNETİMİ")
        cls(title, "title")
        head.addWidget(title)
        head.addStretch()
        add = QPushButton("＋  YENİ ÜRÜN")
        cls(add, "primary")
        head.addWidget(add)
        root.addLayout(head)
        hint = QLabel(
            "Sıralama: Yemek → Yan Ürün → İçecek. Her kategoride ürünler eklenme sırasına göre soldan sağa gösterilir."
        )
        cls(hint, "subtitle")
        root.addWidget(hint)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        for kind, title in [
            ("YEMEK", "🍽  YEMEK"),
            ("YAN_URUN", "🍟  YAN ÜRÜN"),
            ("ICECEK", "🥤  İÇECEK"),
        ]:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            host = QWidget()
            grid = QGridLayout(host)
            grid.setContentsMargins(12, 12, 12, 12)
            grid.setSpacing(14)
            self.tabs.addTab(sc, title)
            sc.setWidget(host)
            setattr(self, "g_" + kind, grid)
        add.clicked.connect(self.add)
        self.refresh()

    def clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            child_layout = item.layout()
            if widget:
                widget.deleteLater()
            elif child_layout:
                while child_layout.count():
                    child = child_layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
                child_layout.deleteLater()

    def refresh(self):
        for kind in ("YEMEK", "YAN_URUN", "ICECEK"):
            g = getattr(self, "g_" + kind)
            self.clear(g)
            for i, p in enumerate(self.db.products(kind, True)):
                card = QFrame()
                cls(card, "card")
                card.setFixedSize(205, 286)
                v = QVBoxLayout(card)
                v.setContentsMargins(8, 8, 8, 8)
                v.setSpacing(6)
                pic = QLabel()
                pic.setFixedSize(187, 135)
                pic.setAlignment(Qt.AlignCenter)
                if p["image_path"] and Path(p["image_path"]).exists():
                    pic.setPixmap(
                        QPixmap(p["image_path"]).scaled(
                            pic.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                        )
                    )
                else:
                    pic.setText("🍽️")
                    pic.setStyleSheet("font-size:42px;background:#1a2735;border-radius:10px;")
                v.addWidget(pic)
                n = QLabel(p["name"])
                n.setAlignment(Qt.AlignCenter)
                n.setWordWrap(True)
                n.setStyleSheet("font-size:11.5pt;font-weight:850;")
                v.addWidget(n)
                price = QLabel(money(p["price"]))
                price.setAlignment(Qt.AlignCenter)
                price.setStyleSheet("color:#6ee7a0;font-size:12pt;font-weight:900;")
                v.addWidget(price)
                row = QHBoxLayout()
                edit = QPushButton("✎  DÜZENLE")
                delete = QPushButton("🗑  SİL")
                cls(edit, "primary")
                cls(delete, "danger")
                row.addWidget(edit)
                row.addWidget(delete)
                v.addLayout(row)
                edit.clicked.connect(lambda _, x=p: self.edit(x))
                delete.clicked.connect(lambda _, x=p: self.delete(x))
                g.addWidget(card, i // 4, i % 4)

    def add(self):
        if ProductEditDialog(self.db, parent=self).exec():
            self.refresh()

    def edit(self, p):
        if ProductEditDialog(self.db, p, self).exec():
            self.refresh()

    def delete(self, p):
        if (
            QMessageBox.question(
                self, "Menüden Sil", f"'{p['name']}' ürününü menüden kaldırmak istiyor musunuz?"
            )
            != QMessageBox.Yes
        ):
            return
        try:
            self.db.delete_product(p["id"])
            self.refresh()
        except Exception as e:
            info(self, "Ürün silinemedi", str(e), QMessageBox.Warning)
