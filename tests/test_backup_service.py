from __future__ import annotations
import os
import sys
from tempfile import TemporaryDirectory
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run():
    from db import Database
    from backup_service import BackupService

    db = Database()
    pid = db.products("YEMEK", True)[0]["id"]
    tid = db.tables(1)[0]["id"]
    oid = db.create_order("MASA", tid)
    db.add_item(oid, pid)

    service = BackupService(db.conn)
    rolling = service.periodic_backup()
    daily = service.day_end_backup()

    for backup in (rolling, daily):
        assert backup.exists()
        with zipfile.ZipFile(backup) as archive:
            assert "ulas_doner.db" in archive.namelist()
            assert "metadata.json" in archive.namelist()
    db.close()
    print("backup service tests: OK")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        os.environ["ULAS_DONER_DATA_DIR"] = folder
        run()
