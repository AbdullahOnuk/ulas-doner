"""Ödenmiş/kısmen ödenmiş satışların ürünleri sonradan değişmemeli."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
with TemporaryDirectory() as folder:
    os.environ["ULAS_DONER_DATA_DIR"] = folder
    from db import Database

    db = Database()
    oid = db.create_order("GEL_AL")
    pid = db.products("YEMEK", True)[0]["id"]
    db.add_item(oid, pid)
    iid = db.items(oid)[0]["id"]
    total = db.total(oid)
    db.pay(oid, "NAKIT", total / 2, total / 2)
    for operation in (
        lambda: db.remove_item(iid),
        lambda: db.item_change(iid, -1),
        lambda: db.add_item(oid, pid),
        lambda: db.cancel_empty_order(oid),
    ):
        try:
            operation()
            raise AssertionError("Kısmi ödeme sonrası ürünler korunmalı")
        except ValueError:
            pass
    assert db.total(oid) == total
    db.pay(oid, "KART", total / 2, total / 2)
    try:
        db.item_change(iid, 1)
        raise AssertionError("Kapalı adisyon değişmemeli")
    except ValueError:
        pass
    assert db.total(oid) == db.paid_total(oid) == total
    db.close()
print("payment integrity tests: OK")
