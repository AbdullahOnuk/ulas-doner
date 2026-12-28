import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from db import Database

with TemporaryDirectory() as tmp:
    db = Database(Path(tmp) / "report.db")
    product = db.products("YEMEK", True)[0]

    august = db.create_order("GEL_AL")
    db.add_item(august, product["id"], 2)
    total = db.total(august)
    db.pay(august, "NAKIT", total, total)
    db.conn.execute("UPDATE orders SET closed_at='2026-08-31T20:00:00' WHERE id=?", (august,))
    db.conn.execute("UPDATE payments SET paid_at='2026-08-31T20:00:00' WHERE order_id=?", (august,))

    db.conn.commit()
    september = db.create_order("GEL_AL")
    db.add_item(september, product["id"], 3)
    total = db.total(september)
    db.pay(september, "KART", total, total)
    db.conn.execute("UPDATE orders SET closed_at='2026-09-09T12:00:00' WHERE id=?", (september,))
    db.conn.execute(
        "UPDATE payments SET paid_at='2026-09-09T12:00:00' WHERE order_id=?", (september,)
    )
    db.conn.commit()

    sums, count, products = db.report("2026-09-01", "2026-09-30")
    assert count == 1
    assert round(float(sums["card"]), 2) == round(db.total(september), 2)
    assert round(float(sums["cash"]), 2) == 0.0
    assert sum(int(x["qty"]) for x in products) == 3

    sums, count, products = db.report("2026-08-01", "2026-08-31")
    assert count == 1
    assert round(float(sums["cash"]), 2) == round(db.total(august), 2)
    assert sum(int(x["qty"]) for x in products) == 2

    db.close()

print("report range tests: OK")
