"""Veritabanının dönemlik ZIP yedeklerini oluşturur ve eski yedekleri temizler."""

from __future__ import annotations
import json
import os
import shutil
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path

from paths import (
    BACKUP_ROOT,
    CONFIG_PATH,
    DAILY_BACKUP_DIR,
    MONTHLY_BACKUP_DIR,
    ROLLING_BACKUP_DIR,
    ensure_directories,
)

# Production retention policy.
# Main DB keeps ALL history until intentionally deleted.
# Backups are compressed full snapshots:
# - every 5 minutes: last 4 hours (48 copies)
# - daily: last 90 days
# - monthly: last 36 months
ROLLING_KEEP = 48
DAILY_KEEP = 90
MONTHLY_KEEP = 36


class BackupService:
    def __init__(self, connection: sqlite3.Connection):
        self.external_warning = None
        self.connection = connection
        ensure_directories()

    def _snapshot(self, destination_zip: Path, label: str) -> Path:
        destination_zip.parent.mkdir(parents=True, exist_ok=True)
        temp_db = destination_zip.with_suffix(".db.tmp")
        temp_zip = destination_zip.with_suffix(".zip.tmp")
        now = datetime.now()
        try:
            for temp in (temp_db, temp_zip):
                if temp.exists():
                    temp.unlink()

            # Online SQLite backup gives a transactionally consistent database copy.
            self.connection.execute("PRAGMA wal_checkpoint(PASSIVE)")
            backup_conn = sqlite3.connect(str(temp_db), timeout=30)
            try:
                self.connection.backup(backup_conn)
                backup_conn.commit()
            finally:
                backup_conn.close()

            verify_conn = sqlite3.connect(str(temp_db), timeout=15)
            try:
                result = verify_conn.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                verify_conn.close()
            if result != "ok":
                raise RuntimeError(f"Yedek bütünlük kontrolü başarısız: {result}")

            metadata = {
                "application": "Ulaş Döner Adisyon Takip",
                "created_at": now.isoformat(timespec="seconds"),
                "backup_type": label,
                "integrity_check": result,
            }
            with zipfile.ZipFile(temp_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                archive.write(temp_db, "ulas_doner.db")
                archive.writestr(
                    "metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2)
                )

            os.replace(temp_zip, destination_zip)
            self._copy_external_if_configured(destination_zip)
            return destination_zip
        finally:
            for temp in (temp_db, temp_zip):
                if temp.exists():
                    try:
                        temp.unlink()
                    except OSError:
                        pass

    @staticmethod
    def _prune(folder: Path, pattern: str, keep: int) -> None:
        files = sorted(folder.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[keep:]:
            try:
                old.unlink()
            except OSError:
                pass

    def rolling_backup(self) -> Path:
        now = datetime.now()
        destination = ROLLING_BACKUP_DIR / f"rolling_{now:%Y%m%d_%H%M%S_%f}.zip"
        result = self._snapshot(destination, "rolling")
        self._prune(ROLLING_BACKUP_DIR, "rolling_*.zip", ROLLING_KEEP)
        return result

    def daily_backup(self, force: bool = False) -> Path | None:
        now = datetime.now()
        prefix = f"daily_{now:%Y-%m-%d}_"
        if not force and any(DAILY_BACKUP_DIR.glob(prefix + "*.zip")):
            return None
        destination = DAILY_BACKUP_DIR / f"daily_{now:%Y-%m-%d}_{now:%H%M%S_%f}.zip"
        result = self._snapshot(destination, "daily")
        self._prune(DAILY_BACKUP_DIR, "daily_*.zip", DAILY_KEEP)
        return result

    def monthly_backup(self) -> Path | None:
        now = datetime.now()
        prefix = f"monthly_{now:%Y-%m}_"
        if any(MONTHLY_BACKUP_DIR.glob(prefix + "*.zip")):
            return None
        destination = MONTHLY_BACKUP_DIR / f"monthly_{now:%Y-%m}_{now:%d_%H%M%S}.zip"
        result = self._snapshot(destination, "monthly")
        self._prune(MONTHLY_BACKUP_DIR, "monthly_*.zip", MONTHLY_KEEP)
        return result

    def periodic_backup(self) -> Path:
        result = self.rolling_backup()
        self.daily_backup(force=False)
        self.monthly_backup()
        return result

    def day_end_backup(self) -> Path:
        result = self.daily_backup(force=True)
        self.monthly_backup()
        return result

    def startup_backup(self) -> Path:
        return self.periodic_backup()

    def shutdown_backup(self) -> Path:
        return self.periodic_backup()

    @staticmethod
    def backup_locations() -> dict[str, Path]:
        return {
            "root": BACKUP_ROOT,
            "rolling": ROLLING_BACKUP_DIR,
            "daily": DAILY_BACKUP_DIR,
            "monthly": MONTHLY_BACKUP_DIR,
        }

    def _copy_external_if_configured(self, source: Path) -> None:
        """Optionally mirror backups to a second disk/USB configured by installer.

        Example config at C:/ProgramData/UlasDoner/config.json:
        {"external_backup_dir": "E:/UlasDonerYedek"}
        """
        self.external_warning = None
        if not CONFIG_PATH.exists():
            return
        try:
            config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            target_text = str(config.get("external_backup_dir", "")).strip()
            if not target_text:
                return
            target_root = Path(target_text)
            target_root.mkdir(parents=True, exist_ok=True)
            target = target_root / source.parent.name / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        except Exception as error:
            self.external_warning = f"Harici yedek kopyalanamadı: {error}"
