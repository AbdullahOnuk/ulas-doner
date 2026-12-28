"""Menü ve masa değişikliklerinin kalıcılığı."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import Database

check = TestCase()
with TemporaryDirectory() as folder:
    path = Path(folder) / "test.db"
    db = Database(path)
    table = db.tables(1)[0]
    tid = table["id"]
    db.deactivate_table(tid)
    with check.assertRaises(ValueError):
        db.create_order("MASA", tid)
    db.add_table(1, table["name"])
    oid = db.create_order("MASA", tid)
    assert db.create_order("MASA", tid) == oid
    with check.assertRaises(ValueError):
        db.deactivate_table(tid)
    first, second = db.products()[:2]
    pid = first["id"]
    category = first["category_id"]
    db.add_item(oid, pid)
    db.save_product(pid, "Yeni isim", category, 20, "", 1)
    db.add_item(oid, pid)
    assert db.total(oid) == first["price"] + 20
    db.delete_product(second["id"])
    for price in (0, -1, float("inf")):
        with check.assertRaises(ValueError):
            db.add_product("Geçersiz", category, price)
    with check.assertRaises(ValueError):
        db.pay(oid, "NAKIT", 1, float("inf"))
    assert not db.payments_for(oid)
    db.close()

    db = Database(path)
    names = [p["name"] for p in db.products()]
    assert first["name"] not in names and second["name"] not in names
    assert "Yeni isim" in names
    assert db.items(oid)[0]["product_name"] == first["name"]
    db.close()
print("menu and table tests: OK")
