"""Veritabanı, resim ve yedeklerin saklanacağı klasörleri belirler."""

from __future__ import annotations
import os
import sys
import shutil
from pathlib import Path

APP_NAME = "UlasDoner"


def _default_data_root() -> Path:
    override = os.getenv("ULAS_DONER_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()

    if sys.platform.startswith("win"):
        program_data = os.getenv("PROGRAMDATA")
        if program_data:
            return Path(program_data) / APP_NAME
        return Path.home() / "AppData" / "Local" / APP_NAME

    # Development / non-Windows fallback keeps data beside the project.
    return Path(__file__).resolve().parent / "data"


DATA_DIR = _default_data_root()
PRODUCT_IMAGE_DIR = DATA_DIR / "product_images"
BACKUP_ROOT = DATA_DIR / "backups"
ROLLING_BACKUP_DIR = BACKUP_ROOT / "rolling"
DAILY_BACKUP_DIR = BACKUP_ROOT / "daily"
MONTHLY_BACKUP_DIR = BACKUP_ROOT / "monthly"
DB_PATH = DATA_DIR / "ulas_doner.db"
CONFIG_PATH = DATA_DIR / "config.json"


def ensure_directories() -> None:
    for path in (
        DATA_DIR,
        PRODUCT_IMAGE_DIR,
        BACKUP_ROOT,
        ROLLING_BACKUP_DIR,
        DAILY_BACKUP_DIR,
        MONTHLY_BACKUP_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)


def migrate_legacy_data_if_needed() -> None:
    """Move/copy an older portable data folder into the production data root once.

    This keeps upgrades safe: if the new ProgramData database does not exist but
    a previous `data/ulas_doner.db` exists beside the application, copy it along
    with product images. The old files are left untouched as an extra fallback.
    """
    if os.getenv("ULAS_DONER_DATA_DIR"):
        return
    legacy_root = Path(__file__).resolve().parent / "data"
    legacy_db = legacy_root / "ulas_doner.db"
    if legacy_root.resolve() == DATA_DIR.resolve():
        return
    if DB_PATH.exists() or not legacy_db.exists():
        return

    ensure_directories()
    shutil.copy2(legacy_db, DB_PATH)
    for suffix in ("-wal", "-shm"):
        legacy_sidecar = Path(str(legacy_db) + suffix)
        if legacy_sidecar.exists():
            shutil.copy2(legacy_sidecar, Path(str(DB_PATH) + suffix))

    legacy_images = legacy_root / "product_images"
    if legacy_images.exists():
        for item in legacy_images.iterdir():
            if item.is_file():
                target = PRODUCT_IMAGE_DIR / item.name
                if not target.exists():
                    shutil.copy2(item, target)
