import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from db import Database

with TemporaryDirectory() as tmp:
    db_path = Path(tmp) / "test.db"
    db = Database(db_path)
    table = db.tables(1)[0]
    product = db.products("YEMEK", True)[0]

    table_order = db.create_order("MASA", table["id"])
    db.add_item(table_order, product["id"])
    db.set_order_meta(table_order, "az acılı", "")
    assert db.order(table_order)["address"] == ""

    takeaway = db.create_order("GEL_AL")
    db.add_item(takeaway, product["id"])
    db.set_order_meta(takeaway, "hızlı olsun", "Müşteri / adres")
    assert db.order(takeaway)["address"] == "Müşteri / adres"

    for oid in (table_order, takeaway):
        total = db.total(oid)
        db.pay(oid, "NAKIT", total, total)

    today = datetime.now().strftime("%Y-%m-%d")
    _, paid_count, products = db.report(today, today)
    assert paid_count == 2
    assert products
    assert db.integrity() == "ok"
    db.close()

print("database smoke tests: OK")
