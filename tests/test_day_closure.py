"""Kapanışın kalıcılığı, tekrar deneme ve ertesi günün açılması."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with TemporaryDirectory() as folder:
    os.environ["ULAS_DONER_DATA_DIR"] = folder
    from db import Database
    from backup_service import BackupService
    from day_end_service import save_day_end

    db = Database()
    backups = BackupService(db.conn)
    with patch.object(Database, "now", return_value="2030-01-02T18:00:00"):
        order = db.create_order("GEL_AL")
        product = db.products("YEMEK", True)[0]
        db.add_item(order, product["id"])
        amount = db.total(order)
        db.pay(order, "KART", amount, amount)
        with patch.object(backups, "day_end_backup", side_effect=OSError("test disk failure")):
            try:
                save_day_end(db, backups)
                raise AssertionError("Yedek hatası görünür olmalı")
            except RuntimeError as error:
                assert "kaydedildi" in str(error)
        assert db.day_closure("2030-01-02") is not None
        first = save_day_end(db, backups)
        second = save_day_end(db, backups)
        assert first[0] == second[0]
        assert first[2] == second[2]
        db.close()
        db = Database()
        assert db.day_closure("2030-01-02") is not None
        assert db.conn.execute("SELECT COUNT(*) FROM day_closures").fetchone()[0] == 1
        try:
            db.create_order("GEL_AL")
            raise AssertionError("Yeniden başlatma kapanışı kaldırmamalı")
        except ValueError:
            pass
    with patch.object(Database, "now", return_value="2030-01-03T09:00:00"):
        new_order = db.create_order("GEL_AL")
        assert new_order != order
        assert db.order(order)["status"] == "PAID"
    db.close()
print("day closure persistence/retry/next day tests: OK")
