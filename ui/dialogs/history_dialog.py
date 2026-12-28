from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QHeaderView,
    QFrame,
    QFormLayout,
    QPushButton,
    QDateEdit,
    QMessageBox,
)
from ui.order_labels import order_labels
from ui.utils import cls, money, pc_today, display_db_dt


class HistoryDetail(QDialog):
    def __init__(self, db, oid, parent=None):
        super().__init__(parent)
        self.db = db
        self.oid = oid
        self.setWindowTitle(f"Adisyon #{oid} Detayı")
        self.resize(760, 690)
        order, items, payments = db.order_detail(oid)
        if order is None:
            raise ValueError("Adisyon bulunamadı.")
        v = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel(f"ADİSYON #{oid}")
        cls(title, "title")
        head.addWidget(title)
        head.addStretch()
        v.addLayout(head)
        _, _, location = order_labels(order)
        info_line = QLabel(
            f"{location}  •  {display_db_dt(order['created_at'])}  •  {order['status']}"
        )
        cls(info_line, "subtitle")
        v.addWidget(info_line)

        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(["Ürün", "Adet", "Birim Fiyat", "Tutar"])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for it in items:
            r = table.rowCount()
            table.insertRow(r)
            vals = [
                it["product_name"],
                it["quantity"],
                money(it["unit_price"]),
                money(it["quantity"] * it["unit_price"]),
            ]
            for c, val in enumerate(vals):
                table.setItem(r, c, QTableWidgetItem(str(val)))
        v.addWidget(table, 1)

        total = db.total(oid)
        paid = db.paid_total(oid)
        summary = QFrame()
        cls(summary, "panel")
        sf = QFormLayout(summary)
        sf.addRow("Adisyon toplamı", QLabel(money(total)))
        sf.addRow("Ödenen", QLabel(money(paid)))
        sf.addRow("Kalan", QLabel(money(max(0, total - paid))))
        if payments:
            methods = " • ".join(
                f"{'Nakit' if x['method']=='NAKIT' else 'Kart'}: {money(x['amount'])}"
                for x in payments
            )
            sf.addRow("Ödeme", QLabel(methods))
        if order["note"]:
            note = QLabel(order["note"])
            note.setWordWrap(True)
            sf.addRow("Sipariş notu", note)
        if order["order_type"] == "GEL_AL" and order["address"]:
            address = QLabel(order["address"])
            address.setWordWrap(True)
            sf.addRow("Adres / Müşteri", address)
        v.addWidget(summary)
        close = QPushButton("KAPAT")
        close.clicked.connect(self.accept)
        v.addWidget(close)


class History(QDialog):
    """Hazır filtreleri özel tarih seçiminden görsel ve davranış olarak ayırır."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.active_filter = "all"
        self.setWindowTitle("Adisyon Geçmişi")
        self.resize(1120, 740)
        root = QVBoxLayout(self)
        presets = QHBoxLayout()
        self.preset_buttons = {}
        for label, key in [("BUGÜN", "today"), ("BU AY", "month"), ("TÜM KAYITLAR", "all")]:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, preset=key: self.select_period(preset))
            self.preset_buttons[key] = button
            presets.addWidget(button)
        root.addLayout(presets)

        custom = QFrame()
        custom.setObjectName("customHistoryRange")
        custom.setStyleSheet(
            "QFrame#customHistoryRange {background:#172b46; border:1px solid #5485bd; border-radius:8px;}"
        )
        box = QVBoxLayout(custom)
        label = QLabel("ÖZEL TARİH ARALIĞI")
        label.setStyleSheet("color:#a8d2ff; font-weight:700;")
        box.addWidget(label)
        box.addWidget(QLabel("Tarihleri seçip “Özel tarihi getir” düğmesine basın."))
        row = QHBoxLayout()
        self.a, self.b = QDateEdit(), QDateEdit()
        for field in (self.a, self.b):
            field.setCalendarPopup(True)
            field.setDisplayFormat("dd.MM.yyyy")
            field.setMinimumWidth(150)
        today = pc_today()
        self.a.setDate(QDate(today.year(), today.month(), 1))
        self.b.setDate(today)
        row.addWidget(QLabel("Başlangıç"))
        row.addWidget(self.a)
        row.addWidget(QLabel("Bitiş"))
        row.addWidget(self.b)
        fetch = QPushButton("ÖZEL TARİHİ GETİR")
        cls(fetch, "primary")
        fetch.clicked.connect(self.apply_custom)
        row.addWidget(fetch)
        box.addLayout(row)
        root.addWidget(custom)
        self.filter_label = QLabel()
        root.addWidget(self.filter_label)
        self.status_label = QLabel()
        root.addWidget(self.status_label)
        self.t = QTableWidget(0, 6)
        self.t.setHorizontalHeaderLabels(["No", "Tip", "Masa", "Açılış", "Durum", "Toplam"])
        self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.t.cellDoubleClicked.connect(self.open_detail)
        root.addWidget(self.t)
        actions = QHBoxLayout()
        for title, callback in [
            ("DETAY GÖSTER", self.open_detail),
            ("AÇIK ADİSYONA DÖN", self.resume_order),
            ("BOŞ ADİSYONU İPTAL ET", self.cancel_empty),
        ]:
            button = QPushButton(title)
            button.clicked.connect(lambda checked=False, action=callback: action())
            actions.addWidget(button)
        root.addLayout(actions)
        location = QLabel(f"Veri dosyası: {db.path}")
        location.setWordWrap(True)
        location.setTextInteractionFlags(Qt.TextSelectableByMouse)
        root.addWidget(location)
        self.select_period("all")

    def select_period(self, preset):
        self.active_filter = preset
        self.refresh()

    def apply_custom(self):
        if self.a.date() > self.b.date():
            QMessageBox.warning(self, "Tarih hatası", "Başlangıç tarihi bitişten sonra olamaz.")
            return
        self.active_filter = "custom"
        self.refresh()

    def refresh(self):
        today = pc_today()
        start = end = None
        label = "Tüm kayıtlar"
        if self.active_filter == "today":
            start = end = today.toString("yyyy-MM-dd")
            label = "Bugün"
        elif self.active_filter == "month":
            start = QDate(today.year(), today.month(), 1).toString("yyyy-MM-dd")
            end = today.toString("yyyy-MM-dd")
            label = "Bu ay"
        elif self.active_filter == "custom":
            start, end = (field.date().toString("yyyy-MM-dd") for field in (self.a, self.b))
            label = (
                f'{self.a.date().toString("dd.MM.yyyy")} – {self.b.date().toString("dd.MM.yyyy")}'
            )
        for key, button in self.preset_buttons.items():
            selected = key == self.active_filter
            button.setChecked(selected)
            cls(button, "primary" if selected else "ghost")
        self.filter_label.setText(f"Gösterilen: {label} • Adisyon açılış tarihine göre")
        try:
            records = self.db.history(start, end)
        except Exception as error:
            self.t.setRowCount(0)
            self.status_label.setText("Kayıtlar yüklenemedi.")
            QMessageBox.warning(self, "Geçmiş yüklenemedi", str(error))
            return
        self.t.setRowCount(0)
        for record in records:
            row = self.t.rowCount()
            self.t.insertRow(row)
            kind, table_code, _ = order_labels(record)
            values = [
                record["id"],
                kind,
                table_code,
                display_db_dt(record["created_at"]),
                {"OPEN": "Açık", "PAID": "Ödendi", "CANCELLED": "İptal"}.get(
                    record["status"], record["status"]
                ),
                money(record["total"]),
            ]
            for col, value in enumerate(values):
                self.t.setItem(row, col, QTableWidgetItem(str(value)))
        self.status_label.setText(
            f"{len(records)} adisyon bulundu. Detay için satıra çift tıklayın."
            if records
            else "Bu filtrede adisyon yok. Tüm kayıtları deneyin."
        )

    def selected_id(self, row=None):
        if row is None:
            row = self.t.currentRow()
        item = self.t.item(row, 0)
        if item is None:
            QMessageBox.information(self, "Adisyon seçin", "Önce listeden bir adisyon seçin.")
            return None
        return int(item.text())

    def open_detail(self, row=None, _column=None):
        oid = self.selected_id(row)
        if oid is not None:
            try:
                HistoryDetail(self.db, oid, self).exec()
            except Exception as error:
                QMessageBox.warning(self, "Adisyon detayı", str(error))

    def resume_order(self):
        oid = self.selected_id()
        if oid is None:
            return
        order = self.db.order(oid)
        if not order or order["status"] != "OPEN":
            QMessageBox.information(
                self, "Kapalı adisyon", "Yalnızca açık adisyonlara dönülebilir."
            )
            return
        from .order_dialog import OrderDialog

        OrderDialog(self.db, oid, f"Adisyon #{oid}", self).exec()
        self.refresh()

    def cancel_empty(self):
        oid = self.selected_id()
        if oid is None:
            return
        if (
            QMessageBox.question(
                self,
                "Boş adisyon iptali",
                f"#{oid} iptal edilsin mi?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            != QMessageBox.Yes
        ):
            return
        try:
            self.db.cancel_empty_order(oid)
            self.refresh()
        except ValueError as error:
            QMessageBox.warning(self, "İptal edilemedi", str(error))
