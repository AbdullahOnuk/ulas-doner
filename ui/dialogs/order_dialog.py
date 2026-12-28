"""Sipariş ekranındaki olaylar: ürün ekleme, adet değiştirme, fiş ve ödeme açma."""

from __future__ import annotations
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QScrollArea, QMessageBox
from print_service import make_receipt, print_html
from ui.utils import money, info
from ui.widgets import OrderItemWidget, ResponsiveProductGrid
from .common import ReceiptPreviewDialog
from .payment_dialog import PaymentDialog
from ui.views.order_view import build_order_view


class OrderDialog(QDialog):
    def __init__(self, db, oid, title, parent=None):
        super().__init__(parent)
        self.db, self.oid, self.title_text = db, oid, title
        self.setWindowTitle(title)
        self.setMinimumSize(1180, 740)
        if parent and parent.width() > 1000:
            target_w = max(1180, min(1500, int(parent.width() * 0.96)))
            target_h = max(760, min(900, int(parent.height() * 0.94)))
            self.resize(target_w, target_h)
        else:
            self.resize(1340, 860)
        self.order = self.db.order(self.oid)
        self.is_takeaway = bool(self.order and self.order["order_type"] == "GEL_AL")
        build_order_view(self)

        for kind, name in [
            ("YEMEK", "🍽  YEMEK"),
            ("YAN_URUN", "🍟  YAN ÜRÜN"),
            ("ICECEK", "🥤  İÇECEK"),
        ]:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            product_grid = ResponsiveProductGrid(
                self.db.products(kind, True), self.add_product, max_columns=4
            )
            sc.setWidget(product_grid)
            self.tabs.addTab(sc, name)

        if self.order:
            self.note_edit.setPlainText(self.order["note"] or "")
            self.address_edit.setPlainText(self.order["address"] or "")
        self.meta_dirty = False
        self.meta_timer = QTimer(self)
        self.meta_timer.setSingleShot(True)
        self.meta_timer.timeout.connect(self.save_meta)
        self.note_edit.textChanged.connect(self.defer_save_meta)
        self.address_edit.textChanged.connect(self.defer_save_meta)

        self.pay_btn.clicked.connect(self.payment)
        self.preview_btn.clicked.connect(self.preview_receipt)
        self.print_btn.clicked.connect(self.print_receipt)
        self.close_btn.clicked.connect(self.accept)
        self.refresh_items()

    def done(self, result):
        if self.save_meta():
            super().done(result)

    def defer_save_meta(self):
        self.meta_dirty = True
        self.meta_timer.start(450)

    def save_meta(self):
        if not self.meta_dirty:
            return True
        self.meta_timer.stop()
        try:
            address = self.address_edit.toPlainText().strip() if self.is_takeaway else ""
            self.db.set_order_meta(self.oid, self.note_edit.toPlainText().strip(), address)
            self.meta_dirty = False
            return True
        except Exception as error:
            info(self, "Not kaydedilemedi", str(error), QMessageBox.Warning)
            return False

    def add_product(self, pid):
        try:
            self.db.add_item(self.oid, pid)
            self.refresh_items()
        except Exception as e:
            info(self, "Ürün eklenemedi", str(e), QMessageBox.Warning)

    def clear_items(self):
        while self.items_layout.count() > 1:
            item = self.items_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def refresh_items(self):
        self.clear_items()
        items = self.db.items(self.oid)
        paid = self.db.paid_total(self.oid)
        total = self.db.total(self.oid)
        self.tabs.setEnabled(not paid)
        self.pay_btn.setEnabled(total > paid)
        for it in items:
            row = OrderItemWidget(it, self.change_minus, self.change_plus, self.remove_item)
            row.setEnabled(not paid)
            self.items_layout.insertWidget(self.items_layout.count() - 1, row)
        self.count_lab.setText(f"{sum(x['quantity'] for x in items)} ürün")
        self.total.setText(money(total))
        if paid:
            self.pay_btn.setText("KALANI ÖDE  " + money(total - paid))
        else:
            self.pay_btn.setText("💳  ÖDEME AL")

    def change_minus(self, iid):
        self.change_quantity(iid, -1)

    def change_plus(self, iid):
        self.change_quantity(iid, 1)

    def change_quantity(self, iid, delta):
        try:
            self.db.item_change(iid, delta)
            self.refresh_items()
        except ValueError as error:
            info(self, "Adet değiştirilemedi", str(error), QMessageBox.Warning)

    def remove_item(self, iid):
        if (
            QMessageBox.question(
                self, "Ürünü Sil", "Bu ürünü siparişten kaldırmak istiyor musunuz?"
            )
            == QMessageBox.Yes
        ):
            try:
                self.db.remove_item(iid)
                self.refresh_items()
            except ValueError as error:
                info(self, "Ürün silinemedi", str(error), QMessageBox.Warning)

    def payment(self):
        if not self.save_meta():
            return
        due = round(self.db.total(self.oid) - self.db.paid_total(self.oid), 2)
        if due <= 0:
            return
        d = PaymentDialog(self.db, self.oid, due, self)
        if d.exec():
            if self.db.order(self.oid)["status"] == "OPEN":
                self.refresh_items()
                return
            if (
                QMessageBox.question(
                    self,
                    "Ödeme tamamlandı",
                    "Ödeme alındı. Fiş şimdi yazdırılsın mı?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes,
                )
                == QMessageBox.Yes
            ):
                self.print_receipt()
            self.accept()

    def receipt_html(self):
        order = self.db.order(self.oid)
        return make_receipt(
            self.title_text,
            self.oid,
            order,
            self.db.items(self.oid),
            self.db.total(self.oid),
            self.db.payments_for(self.oid),
        )

    def preview_receipt(self):
        if not self.save_meta():
            return
        ReceiptPreviewDialog(self.receipt_html(), self).exec()

    def print_receipt(self):
        if not self.save_meta():
            return
        print_html(self, self.receipt_html())
