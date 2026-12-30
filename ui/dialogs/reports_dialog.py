from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from print_service import make_dayend_receipt, make_sales_report_receipt, print_html
from report_service import custom_period, period_for
from ui.utils import cls, money, pc_today
from .common import ReceiptPreviewDialog
from backup_service import BackupService
from day_end_service import save_day_end


def _python_date(qdate: QDate) -> date:
    return date(qdate.year(), qdate.month(), qdate.day())


def _qdate(value: date) -> QDate:
    return QDate(value.year, value.month, value.day)


class SummaryCard(QFrame):
    def __init__(self, title: str, value: str, accent: str = "", parent=None):
        super().__init__(parent)
        cls(self, "card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        label = QLabel(title)
        label.setStyleSheet("color:#8fa0b5;font-size:9pt;font-weight:700;")
        amount = QLabel(value)
        amount.setStyleSheet(
            "font-size:15pt;font-weight:950;" + (f"color:{accent};" if accent else "")
        )
        layout.addWidget(label)
        layout.addWidget(amount)


class Reports(QDialog):
    PRESETS = [
        ("BUGÜN", "TODAY"),
        ("DÜN", "YESTERDAY"),
        ("BU HAFTA", "THIS_WEEK"),
        ("BU AY", "THIS_MONTH"),
        ("GEÇEN AY", "LAST_MONTH"),
    ]

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.current_period = period_for("THIS_MONTH")
        self.setWindowTitle("Satış Raporları")
        self.resize(1100, 720)
        self._build_ui()
        self.apply_period(self.current_period)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        title_row = QHBoxLayout()
        title = QLabel("SATIŞ RAPORLARI")
        cls(title, "title")
        title_row.addWidget(title)
        title_row.addStretch()
        self.period_label = QLabel()
        self.period_label.setStyleSheet("font-size:12pt;font-weight:800;color:#9db2c9;")
        title_row.addWidget(self.period_label)
        root.addLayout(title_row)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(7)
        for text, key in self.PRESETS:
            button = QPushButton(text)
            cls(button, "ghost")
            button.clicked.connect(
                lambda _=False, preset=key: self.apply_period(period_for(preset))
            )
            preset_row.addWidget(button)
        preset_row.addStretch()
        root.addLayout(preset_row)

        custom = QFrame()
        cls(custom, "panel")
        custom_row = QHBoxLayout(custom)
        custom_row.setContentsMargins(12, 9, 12, 9)
        self.start_date = QDateEdit()
        self.end_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.end_date.setCalendarPopup(True)
        fetch = QPushButton("ÖZEL TARİHİ GETİR")
        cls(fetch, "primary")
        fetch.clicked.connect(self.apply_custom_range)
        custom_row.addWidget(QLabel("Başlangıç"))
        custom_row.addWidget(self.start_date)
        custom_row.addWidget(QLabel("Bitiş"))
        custom_row.addWidget(self.end_date)
        custom_row.addWidget(fetch)
        custom_row.addStretch()
        root.addWidget(custom)

        self.summary_layout = QGridLayout()
        self.summary_layout.setHorizontalSpacing(8)
        root.addLayout(self.summary_layout)

        section = QLabel("SATILAN ÜRÜNLER")
        section.setStyleSheet("font-size:14pt;font-weight:900;")
        root.addWidget(section)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Ürün", "Adet", "Kazanç"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        root.addWidget(self.table, 1)

        action_row = QHBoxLayout()
        action_row.addStretch()
        preview = QPushButton("👁  RAPOR ÖNİZLEME")
        print_button = QPushButton("🖨  RAPOR YAZDIR")
        cls(preview, "ghost")
        cls(print_button, "purple")
        preview.clicked.connect(self.preview_report)
        print_button.clicked.connect(self.print_report)
        action_row.addWidget(preview)
        action_row.addWidget(print_button)
        root.addLayout(action_row)

    def _clear_summary(self):
        while self.summary_layout.count():
            item = self.summary_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def apply_period(self, period):
        self.current_period = period
        self.start_date.setDate(_qdate(period.start))
        self.end_date.setDate(_qdate(period.end))
        self.refresh_report()

    def apply_custom_range(self):
        try:
            period = custom_period(
                _python_date(self.start_date.date()), _python_date(self.end_date.date())
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Tarih Hatası", str(exc))
            return
        self.current_period = period
        self.refresh_report()

    def refresh_report(self):
        period = self.current_period
        sums, order_count, products = self.db.report(period.sql_start, period.sql_end)
        self.current_data = (sums, order_count, products)
        self.period_label.setText(f"{period.label}  •  {period.display_range}")

        total_qty = sum(int(product["qty"]) for product in products)
        self._clear_summary()
        cards = [
            SummaryCard("TOPLAM CİRO", money(sums["revenue"]), "#6ee7a0"),
            SummaryCard("NAKİT", money(sums["cash"])),
            SummaryCard("KART", money(sums["card"])),
            SummaryCard("ÖDENEN ADİSYON", str(order_count)),
            SummaryCard("SATILAN ÜRÜN", str(total_qty)),
        ]
        for index, card in enumerate(cards):
            self.summary_layout.addWidget(card, 0, index)

        self.table.setRowCount(0)
        for product in products:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [product["product_name"], product["qty"], money(product["revenue"])]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col > 0:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(row, col, item)

    def report_html(self):
        sums, order_count, products = self.current_data
        return make_sales_report_receipt(
            "SATIŞ RAPORU",
            self.current_period.display_range,
            sums,
            order_count,
            products,
        )

    def preview_report(self):
        ReceiptPreviewDialog(self.report_html(), self, "Satış Raporu Önizleme").exec()

    def print_report(self):
        print_html(self, self.report_html())


class DayEnd(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Gün Sonu")
        self.resize(820, 700)
        self.build()

    def build(self):
        v = QVBoxLayout(self)
        self.business_day = self.db.now()[:10]
        closed = self.db.day_closure(self.business_day) is not None
        h = QLabel("GÜN KAPALI • KAYITLI RAPOR" if closed else "GÜN SONU ÖZETİ")
        cls(h, "title")
        v.addWidget(h)

        today = pc_today()
        fd = td = today.toString("yyyy-MM-dd")
        sums, order_count, products = self.db.report(fd, td)
        v.addWidget(QLabel(today.toString("dd.MM.yyyy") + "  •  Günlük kasa özeti"))

        panel = QFrame()
        cls(panel, "panel")
        panel_layout = QGridLayout(panel)
        total_qty = sum(int(product["qty"]) for product in products)
        values = [
            ("Toplam ciro", money(sums["revenue"])),
            ("Nakit", money(sums["cash"])),
            ("Kart", money(sums["card"])),
            ("Ödenen adisyon", str(order_count)),
            ("Satılan ürün", str(total_qty)),
        ]
        for i, (label, value) in enumerate(values):
            panel_layout.addWidget(QLabel(label), i, 0)
            value_label = QLabel(value)
            value_label.setStyleSheet("font-weight:850;")
            panel_layout.addWidget(value_label, i, 1)
        v.addWidget(panel)

        title = QLabel("GÜN İÇİNDE SATILAN ÜRÜNLER")
        title.setStyleSheet("font-size:15pt;font-weight:900;")
        v.addWidget(title)

        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(["Ürün", "Adet", "Kazanç"])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for product in products:
            row = table.rowCount()
            table.insertRow(row)
            for col, value in enumerate(
                [product["product_name"], product["qty"], money(product["revenue"])]
            ):
                table.setItem(row, col, QTableWidgetItem(str(value)))
        v.addWidget(table, 1)

        notice = QLabel(
            "Elle kapatmak için açık hesapları tamamlayın. Saat 00.00’da gün otomatik kapanır. "
            "Açık hesaplar korunur ve son ödemenin yapıldığı güne yazılır."
        )
        notice.setWordWrap(True)
        v.addWidget(notice)
        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        v.addWidget(self.result_label)
        take = QPushButton("KAYITLI RAPORU AL" if closed else "GÜNÜ KAPAT")
        cls(take, "success")
        take.clicked.connect(self.take_day_end)
        v.addWidget(take)
        html = make_dayend_receipt(today.toString("dd.MM.yyyy"), sums, order_count, products)
        preview = QPushButton("👁  GÜN SONU ÖNİZLEME")
        print_button = QPushButton("🖨  GÜN SONU YAZDIR")
        cls(preview, "ghost")
        cls(print_button, "purple")
        v.addWidget(preview)
        v.addWidget(print_button)
        preview.clicked.connect(
            lambda: ReceiptPreviewDialog(html, self, "Gün Sonu Önizleme").exec()
        )
        print_button.clicked.connect(lambda: print_html(self, html))

    def take_day_end(self):
        if not self.db.day_closure(self.db.now()[:10]):
            if (
                QMessageBox.question(
                    self,
                    "Günü kapat",
                    "Kasa sayaçları sıfırlanacak ve satışlar raporda kalacak. "
                    "Yeni sipariş ancak yarın alınabilir. Gün kapatılsın mı?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        try:
            parent = self.parent()
            backups = (
                parent.backups
                if parent is not None and hasattr(parent, "backups")
                else BackupService(self.db.conn)
            )
            report_path, backup_path, html = save_day_end(
                self.db, backups, expected_day=self.business_day
            )
        except Exception as error:
            QMessageBox.warning(self, "Gün sonu alınamadı", str(error))
            return
        self.result_label.setText(f"Gün sonu kaydedildi: {report_path}\nYedek: {backup_path}")
        answer = QMessageBox.question(
            self,
            "Gün sonu alındı",
            "Gün kapandı. Rapor ve yedek kaydedildi.\n"
            "Gün sonu fişi yazdırılsın mı? Hayır seçerseniz gün kapalı kalır.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            try:
                print_html(self, html)
            except Exception as error:
                QMessageBox.warning(
                    self, "Yazdırma hatası", f"Gün sonu kaydı duruyor. Yazdırılamadı: {error}"
                )
        self.accept()
