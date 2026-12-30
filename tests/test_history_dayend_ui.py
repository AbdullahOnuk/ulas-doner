"""Geçmiş, gün sonu ve kapanış yedeği için izole regresyon testi."""

import os
import sys
import sqlite3
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

with TemporaryDirectory() as folder:
    os.environ["ULAS_DONER_DATA_DIR"] = folder
    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtGui import QCloseEvent
    from ui.main_window import Main
    from ui.utils import money
    from PySide6.QtCore import QTimer
    from ui.dialogs.history_dialog import History, HistoryDetail
    from ui.dialogs.reports_dialog import DayEnd
    from paths import DATA_DIR, ROLLING_BACKUP_DIR

    app = QApplication([])
    window = Main()
    db = window.db
    product = db.products("YEMEK", True)[0]["id"]
    old = db.create_order("GEL_AL")
    db.add_item(old, product)
    db.conn.execute("UPDATE orders SET created_at='2020-01-01 12:00:00' WHERE id=?", (old,))
    db.conn.commit()
    today = db.create_order("GEL_AL")
    db.add_item(today, product)
    total = db.total(today)
    db.pay(today, "NAKIT", total, total)

    history = History(db)
    assert history.t.rowCount() == 2
    history.select_period("today")
    assert history.t.rowCount() == 1
    detail = HistoryDetail(db, old)
    history.a.setDate(history.b.date().addDays(1))
    with patch.object(QMessageBox, "warning") as warning:
        history.apply_custom()
        warning.assert_called_once()

    dayend = DayEnd(db, window)
    with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes), patch.object(
        QMessageBox, "warning"
    ) as warning:
        dayend.take_day_end()
        warning.assert_called_once()
    assert db.day_closure(db.now()[:10]) is None
    db.remove_item(db.items(old)[0]["id"])
    db.cancel_empty_order(old)
    def counter(index):
        return window.stats.itemAt(index).widget().layout().itemAt(1).widget().text()

    window.refresh()
    assert counter(0) == money(total)
    with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
        dayend.take_day_end()
    assert db.day_closure(db.now()[:10]) is None
    assert counter(0) == money(total)

    def close_day():
        dialog = app.activeModalWidget()
        dialog.take_day_end()
        if dialog.isVisible():
            dialog.reject()

    with patch.object(
        QMessageBox, "question", side_effect=[QMessageBox.Yes, QMessageBox.No]
    ), patch("ui.dialogs.reports_dialog.print_html") as printer:
        QTimer.singleShot(0, close_day)
        window.dayend()
        printer.assert_not_called()
    day = db.now()[:10]
    assert db.day_closure(day) is not None
    assert "GÜN KAPALI" in window.footer_info.text()
    assert [counter(i) for i in (0, 1, 2, 4)] == [money(0)] * 3 + ["0"]
    assert db.report(day, day)[0]["revenue"] == total
    reports = list((DATA_DIR / "day_end_reports").glob("*.html"))
    assert len(reports) == 1
    assert "GÜN SONU" in reports[0].read_text(encoding="utf-8")
    with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes), patch(
        "ui.dialogs.reports_dialog.print_html"
    ) as printer:
        dayend.take_day_end()
        printer.assert_called_once()
    assert db.order(old)["status"] == "CANCELLED"
    assert db.paid_total(today) == total
    assert db.conn.execute("SELECT COUNT(*) FROM day_closures").fetchone()[0] == 1
    assert len(list((DATA_DIR / "day_end_reports").glob("*.html"))) == 1
    try:
        db.create_order("GEL_AL")
        raise AssertionError("Kapalı güne sipariş açılmamalı")
    except ValueError:
        pass

    with patch.object(
        window.backups, "day_end_backup", side_effect=OSError("disk dolu")
    ), patch.object(QMessageBox, "warning") as warning, patch.object(
        QMessageBox, "question"
    ) as question:
        dayend.take_day_end()
        warning.assert_called_once()
        question.assert_not_called()

    with patch.object(
        window.backups, "shutdown_backup", side_effect=OSError("disk dolu")
    ), patch.object(QMessageBox, "question", return_value=QMessageBox.No):
        event = QCloseEvent()
        window.closeEvent(event)
        assert not event.isAccepted()
        assert db.integrity() == "ok"

    before = set(ROLLING_BACKUP_DIR.glob("*.zip"))
    window.closeEvent(QCloseEvent())
    after = set(ROLLING_BACKUP_DIR.glob("*.zip"))
    assert len(after - before) == 1
    backup = (after - before).pop()
    # Geri açılan yedekte gerçek siparişler ve ödeme toplamı doğrulanır.
    with zipfile.ZipFile(backup) as archive:
        restored = Path(folder) / "restored.db"
        restored.write_bytes(archive.read("ulas_doner.db"))
    connection = sqlite3.connect(restored)
    assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 2
    assert connection.execute("SELECT SUM(amount) FROM payments").fetchone()[0] == total
    connection.close()
print("history/day-end/backup restore and failure tests: OK")
