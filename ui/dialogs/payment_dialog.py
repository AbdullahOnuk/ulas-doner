"""Nakit/kart seçimi, para üstü gösterimi ve ödeme kaydı."""

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QComboBox,
    QDoubleSpinBox,
    QLabel,
    QPushButton,
    QMessageBox,
)
from ui.utils import cls, money, info


class PaymentDialog(QDialog):
    def __init__(self, db, order_id, due, parent=None):
        super().__init__(parent)
        self.db = db
        self.order_id = order_id
        self.setWindowTitle("Ödeme Al")
        self.resize(460, 360)
        form = QFormLayout(self)
        self.method = QComboBox()
        self.method.addItems(["NAKİT", "KART"])
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0.01, due)
        self.amount.setDecimals(2)
        self.amount.setValue(due)
        self.received = QDoubleSpinBox()
        self.received.setRange(0, 1000000)
        self.received.setDecimals(2)
        self.received.setValue(due)
        self.change_label = QLabel()
        form.addRow("Kalan", QLabel(money(due)))
        form.addRow("Yöntem", self.method)
        form.addRow("Ödeme", self.amount)
        form.addRow("Alınan", self.received)
        form.addRow(self.change_label)
        self.done_button = QPushButton("✓  ÖDEMEYİ TAMAMLA")
        cls(self.done_button, "success")
        form.addRow(self.done_button)

        # Sinyal: kullanıcı bir alanı değiştirdiğinde çağrılacak metot.
        self.method.currentIndexChanged.connect(self.update_change)
        self.amount.valueChanged.connect(self.update_change)
        self.received.valueChanged.connect(self.update_change)
        self.done_button.clicked.connect(self.complete_payment)
        self.update_change()

    def update_change(self):
        """Kart ödemesinde alınan nakit alanını kapatır."""
        cash = self.method.currentIndex() == 0
        self.received.setEnabled(cash)
        change = max(0, self.received.value() - self.amount.value())
        self.change_label.setVisible(cash)
        self.change_label.setText("Para üstü: " + money(change))

    def complete_payment(self):
        """Kontrol ve kayıt işini Database.pay metoduna bırakır."""
        try:
            method = "NAKIT" if self.method.currentIndex() == 0 else "KART"
            self.db.pay(self.order_id, method, self.amount.value(), self.received.value())
            self.accept()
        except Exception as error:
            info(self, "Ödeme hatası", str(error), QMessageBox.Warning)
