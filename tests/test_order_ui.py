"""Menü düzenleme, parçalı ödeme ve pencere kapanışı."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

with TemporaryDirectory() as folder:
    os.environ["ULAS_DONER_DATA_DIR"] = folder
    from PySide6.QtWidgets import QApplication, QMessageBox
    from db import Database
    from ui.dialogs.menu_manager import ProductEditDialog
    from ui.dialogs.order_dialog import OrderDialog, PaymentDialog
    from ui.utils import money

    app = QApplication([])
    db = Database()
    for kind in ("ICECEK", "YAN_URUN"):
        product = db.products(kind, True)[0]
        edit = ProductEditDialog(db, product)
        edit.price.setValue(40.25)
        edit.save()
        assert db.product(product["id"])["kind"] == kind

    oid = db.create_order("GEL_AL")
    db.add_item(oid, product["id"])
    dialog = OrderDialog(db, oid, "Gel-al")
    dialog.show()
    dialog.note_edit.setPlainText("Az tuzlu")
    dialog.reject()
    assert db.order(oid)["note"] == "Az tuzlu"

    dialog = OrderDialog(db, oid, "Gel-al")
    dialog.show()

    def pay_part(payment):
        payment.amount.setValue(10)
        payment.received.setValue(20)
        payment.complete_payment()
        return payment.result()

    with patch.object(PaymentDialog, "exec", pay_part), patch.object(
        QMessageBox, "question"
    ) as question:
        dialog.payment()
        question.assert_not_called()
    assert dialog.isVisible() and not dialog.tabs.isEnabled()
    assert money(30.25) in dialog.pay_btn.text()
    assert "KALAN: 30.25" in dialog.receipt_html()
    assert db.payments_for(oid)[0]["change_amount"] == 10

    def pay_rest(payment):
        payment.method.setCurrentIndex(1)
        assert payment.change_label.isHidden()
        payment.complete_payment()
        return payment.result()

    with patch.object(PaymentDialog, "exec", pay_rest), patch.object(
        QMessageBox, "question", return_value=QMessageBox.No
    ):
        dialog.payment()
    assert not dialog.isVisible()
    assert db.order(oid)["status"] == "PAID"
    assert db.paid_total(oid) == 40.25
    db.close()
print("order UI tests: OK")
