"""Ana ekranın davranışları: masa açma, diğer pencereler ve yedek zamanlayıcısı."""

from __future__ import annotations
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QMainWindow, QHBoxLayout, QMessageBox
from db import Database
from backup_service import BackupService
from day_end_service import close_previous_days
from print_service import print_html
from ui.utils import money, info, pc_today, pc_now_text
from ui.widgets import StatCard, TableButton
from ui.dialogs.order_dialog import OrderDialog
from ui.dialogs.new_order_dialog import NewOrderMenu
from ui.views.main_view import build_main_view
from ui.dialogs.menu_manager import ProductManager
from ui.dialogs.table_manager import TableManager
from ui.dialogs.history_dialog import History
from ui.dialogs.reports_dialog import Reports, DayEnd


class Main(QMainWindow):
    BACKUP_INTERVAL_MIN = 5

    def __init__(self):
        super().__init__()
        self.db = Database()
        self.backups = BackupService(self.db.conn)
        self.checked_day = None
        self.receipts = []
        self.receipt_prompt = None
        self.receipt_timer = QTimer(self)
        self.receipt_timer.setSingleShot(True)
        self.receipt_timer.timeout.connect(self.ask_for_receipt)
        self.retry_day_end = QTimer(self)
        self.retry_day_end.setSingleShot(True)
        self.retry_day_end.timeout.connect(self.check_day_end)
        self.setWindowTitle("Ulaş Döner — Adisyon Takip")
        self.resize(1540, 940)
        build_main_view(self)
        self.refresh()

        self.backup_timer = QTimer(self)
        self.backup_timer.timeout.connect(self.maintenance_backup)
        self.backup_timer.start(self.BACKUP_INTERVAL_MIN * 60 * 1000)
        self.safe_startup_backup()
        self.check_day_end()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.clock.setText(pc_now_text())

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            child_layout = item.layout()
            if widget:
                widget.deleteLater()
            elif child_layout:
                self.clear_layout(child_layout)
                child_layout.deleteLater()

    def refresh_stats(self):
        while self.stats.count():
            x = self.stats.takeAt(0)
            if x.widget():
                x.widget().deleteLater()
        today = pc_today().toString("yyyy-MM-dd")
        self.stats_day = today
        closed = self.db.day_closure(today) is not None
        # Sadece aktif kasa sayaçları sıfırlanır. Satış raporu değişmez.
        if closed:
            s, orders = {"revenue": 0, "cash": 0, "card": 0}, 0
        else:
            s, orders, _ = self.db.report(today, today)
        tables = [t for a in self.db.areas() for t in self.db.tables(a["id"])]
        openm = sum(bool(t["order_id"]) for t in tables)
        title = "KASA • GÜN KAPALI" if closed else "BUGÜN CİRO"
        self.stats.addWidget(StatCard(title, money(s["revenue"]), "#6ee7a0"))
        self.stats.addWidget(StatCard("NAKİT", money(s["cash"])))
        self.stats.addWidget(StatCard("KART", money(s["card"])))
        self.stats.addWidget(StatCard("AÇIK MASA", f"{openm} / {len(tables)}"))
        self.stats.addWidget(StatCard("ÖDENEN ADİSYON", str(orders)))
        if closed:
            self.footer_info.setText(
                "GÜN KAPALI   •   Kasa sıfırlandı. Satışlar Gün Sonu ve Raporlar ekranında saklanıyor."
            )
        else:
            self.footer_info.setText(
                f"Toplam masa: {len(tables)}   •   Açık masa: {openm}   •   "
                f"Bugünkü ciro: {money(s['revenue'])}   •   Otomatik yedek: 5 dakikada bir"
            )

    def calc_cols(self, area_id):
        viewport_w = self.area_scrolls[area_id].viewport().width() or 1200
        card_w = 248
        spacing = 14
        cols = max(3, min(5, (viewport_w + spacing) // (card_w + spacing)))
        return int(cols)

    def rebuild_tables(self):
        for aid, rows in self.area_rows.items():
            self.clear_layout(rows)
            tables = self.db.tables(aid)
            cols = self.calc_cols(aid)
            for start in range(0, len(tables), cols):
                row = QHBoxLayout()
                row.setSpacing(14)
                row.addStretch(1)
                for t in tables[start : start + cols]:
                    row.addWidget(TableButton(t, self.table_click), 0, Qt.AlignCenter)
                row.addStretch(1)
                rows.addLayout(row)
            rows.addStretch(1)

    def refresh(self):
        self.rebuild_tables()
        self.refresh_stats()
        self.clock.setText(pc_now_text())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.rebuild_tables()

    def update_clock(self):
        self.clock.setText(pc_now_text())
        if self.checked_day != self.db.now()[:10]:
            self.check_day_end()
        if self.stats_day != pc_today().toString("yyyy-MM-dd"):
            self.refresh_stats()

    def check_day_end(self):
        self.checked_day = self.db.now()[:10]
        self.retry_day_end.stop()
        try:
            days = close_previous_days(self.db, self.backups)
        except Exception as error:
            self.statusBar().showMessage(f"Gün sonu tamamlanamadı. 1 dakika sonra tekrar denenecek. {error}")
            self.retry_day_end.start(60_000)
            return
        if days:
            self.receipts.extend(days)
            self.receipt_timer.start(0)
            self.statusBar().showMessage(
                "Otomatik gün sonu kaydedildi: " + ", ".join(days)
                + (f" • {self.backups.external_warning}" if self.backups.external_warning else "")
            )

    def ask_for_receipt(self):
        if not self.receipts or self.receipt_prompt is not None:
            return
        day = self.receipts.pop(0)
        html = self.db.day_closure(day)["report_html"]
        date_text = ".".join(reversed(day.split("-")))
        box = QMessageBox(self)
        self.receipt_prompt = box
        box.setWindowTitle("Otomatik gün sonu alındı")
        box.setIcon(QMessageBox.Question)
        box.setText(f"{date_text} gün sonu fişi yazdırılsın mı?")
        box.setInformativeText("Gün kapandı. Rapor ve yedek kaydedildi. Hayır seçerseniz yalnızca yazdırma atlanır.")
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        box.setDefaultButton(QMessageBox.No)
        box.setWindowModality(Qt.NonModal)

        def finish(answer):
            if answer == QMessageBox.Yes:
                try:
                    print_html(self, html)
                except Exception as error:
                    QMessageBox.warning(self, "Yazdırma hatası", f"Gün sonu kaydedildi. Yazdırılamadı: {error}")
            self.receipt_prompt = None
            box.deleteLater()
            if self.receipts:
                self.receipt_timer.start(0)

        box.finished.connect(finish)
        box.show()

    def table_click(self, t):
        if self.db.day_closure(self.db.now()[:10]):
            QMessageBox.information(
                self, "Gün kapalı", "Bugün kapatıldı; yeni sipariş ertesi gün alınabilir."
            )
            return
        try:
            oid = t["order_id"]
            if not oid:
                d = NewOrderMenu(self.db, t["id"], t["name"], self)
                if not d.exec() or not d.pid:
                    return
                oid = self.db.create_order("MASA", t["id"])
                self.db.add_item(oid, d.pid)
            OrderDialog(self.db, oid, t["name"], self).exec()
            self.refresh()
        except Exception as e:
            info(self, "Masa işlemi", str(e), QMessageBox.Warning)

    def products(self):
        ProductManager(self.db, self).exec()
        self.refresh()

    def takeaway(self):
        if self.db.day_closure(self.db.now()[:10]):
            QMessageBox.information(
                self, "Gün kapalı", "Bugün kapatıldı; yeni sipariş ertesi gün alınabilir."
            )
            return
        d = NewOrderMenu(self.db, None, "GEL AL / PAKET SİPARİŞ", self)
        if d.exec() and d.pid:
            oid = self.db.create_order("GEL_AL")
            self.db.add_item(oid, d.pid)
            OrderDialog(self.db, oid, "GEL AL / PAKET SİPARİŞ", self).exec()
            self.refresh()

    def dayend(self):
        DayEnd(self.db, self).exec()
        self.refresh()

    def tables(self):
        TableManager(self.db, self).exec()
        self.refresh()

    def history(self):
        try:
            History(self.db, self).exec()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Geçmiş açılamadı", str(error))

    def reports(self):
        Reports(self.db, self).exec()

    def run_backup(self, operation):
        """Son yedek sonucunu ana pencerenin durum çubuğunda gösterir."""
        try:
            path = operation()
            warning = self.backups.external_warning
            message = warning or f"Son başarılı yedek: {pc_now_text()}"
            self.statusBar().showMessage(message)
            self.statusBar().setToolTip(str(path))
            return path
        except Exception as error:
            self.statusBar().showMessage(f"YEDEK ALINAMADI: {error}")
            return None

    def safe_startup_backup(self):
        return self.run_backup(self.backups.startup_backup)

    def safe_dayend_backup(self):
        return self.run_backup(self.backups.day_end_backup)

    def maintenance_backup(self):
        return self.run_backup(self.backups.periodic_backup)

    def closeEvent(self, event):
        # Kullanıcı iptal ederse bağlantı ve zamanlayıcılar çalışmaya devam eder.
        path = self.run_backup(self.backups.shutdown_backup)
        if path is None or self.backups.external_warning:
            answer = QMessageBox.question(
                self,
                "Yedekleme uyarısı",
                self.statusBar().currentMessage() + "\nYine de kapatmak istiyor musunuz?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
        self.backup_timer.stop()
        self.clock_timer.stop()
        self.retry_day_end.stop()
        self.receipt_timer.stop()
        self.receipts.clear()
        if self.receipt_prompt is not None:
            self.receipt_prompt.reject()
        self.db.close()
        event.accept()
