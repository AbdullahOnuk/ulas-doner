"""Gece devri, parçalı ödeme, yeniden başlatma ve yedek hatası."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

with TemporaryDirectory() as folder:
    os.environ["ULAS_DONER_DATA_DIR"] = folder
    from PySide6.QtCore import QDate
    from PySide6.QtWidgets import QApplication, QMessageBox
    from db import Database
    from day_end_service import save_day_end
    from ui.main_window import Main
    from ui.utils import money

    app = QApplication([])
    now = "2030-12-31T23:59:59"
    with patch.object(Database, "now", side_effect=lambda: now), patch(
        "ui.main_window.pc_today", side_effect=lambda: QDate.fromString(now[:10], "yyyy-MM-dd")
    ), patch("ui.main_window.print_html") as printer:
        w = Main()
        db = w.db
        product = db.products("YEMEK", True)[0]["id"]
        paid = db.create_order("GEL_AL")
        db.add_item(paid, product)
        amount = db.total(paid)
        db.pay(paid, "KART", amount, amount)
        table = db.tables(1)[0]["id"]
        partial = db.create_order("MASA", table)
        db.add_item(partial, product, 2)
        db.pay(partial, "NAKIT", 10, 10)
        w.refresh()
        assert db.day_closure("2030-12-31") is None

        now = "2031-01-01T00:00:00"
        w.update_clock()
        app.processEvents()
        assert w.receipt_prompt.isVisible() and not w.receipt_prompt.isModal()
        assert "31.12.2030" in w.receipt_prompt.text()
        assert db.day_closure("2030-12-31") is not None
        printer.assert_not_called()
        w.receipt_prompt.button(QMessageBox.No).click()
        printer.assert_not_called()
        closure = db.day_closure("2030-12-31")
        assert "31.12.2030" in closure["report_html"]
        report = Path(folder) / "day_end_reports" / "gun_sonu_2030-12-31.html"
        assert report.read_text(encoding="utf-8") == closure["report_html"]
        assert db.day_closure("2031-01-01") is None
        assert db.open_order(table)["id"] == partial
        assert w.stats.itemAt(0).widget().layout().itemAt(1).widget().text() == money(0)
        with patch.object(w.backups, "day_end_backup") as backup:
            w.update_clock()
            w.check_day_end()
            backup.assert_not_called()
            app.processEvents()
            assert w.receipt_prompt is None
        try:
            save_day_end(db, w.backups, expected_day="2030-12-31")
            raise AssertionError("Eski pencere yeni günü kapatmamalı")
        except ValueError:
            pass
        db.pay(partial, "KART", 2 * amount - 10, 0)
        assert db.report("2030-12-31", "2030-12-31")[0]["revenue"] == amount
        assert db.report("2031-01-01", "2031-01-01")[0]["revenue"] == 2 * amount
        w.close()

        now = "2031-01-03T09:00:00"
        w = Main()
        db = w.db
        assert db.day_closure("2031-01-01") is not None
        assert db.day_closure("2031-01-02") is None
        assert db.day_closure("2031-01-03") is None
        app.processEvents()
        w.receipt_prompt.button(QMessageBox.Yes).click()
        printer.assert_called_once_with(w, db.day_closure("2031-01-01")["report_html"])
        now = "2031-01-04T00:00:00"
        with patch.object(w.backups, "day_end_backup", side_effect=OSError("disk dolu")):
            w.update_clock()
        assert w.retry_day_end.isActive()
        assert w.receipt_prompt is None
        w.check_day_end()
        app.processEvents()
        w.receipt_prompt.close()
        assert printer.call_count == 1
        assert not w.retry_day_end.isActive()
        assert db.conn.execute(
            "SELECT count(*) FROM audit_logs WHERE detail='2031-01-03'"
        ).fetchone()[0] == 1
        save_day_end(db, w.backups)
        now = "2031-01-05T00:00:00"
        with patch.object(w.backups, "day_end_backup") as backup:
            w.update_clock()
            backup.assert_not_called()
            app.processEvents()
            assert w.receipt_prompt is None
        assert db.create_order("GEL_AL")
        w.close()
print("midnight rollover tests: OK")
