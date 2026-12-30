"""SQLite işlemleri: tablolar, ürünler, adisyonlar, ödemeler ve rapor sorguları."""

from __future__ import annotations
import sqlite3
from math import isfinite
from datetime import datetime
from contextlib import contextmanager

from paths import DB_PATH, ensure_directories, migrate_legacy_data_if_needed


class Database:
    def __init__(self, path=DB_PATH):
        if path == DB_PATH:
            ensure_directories()
            migrate_legacy_data_if_needed()
        self.path = path
        self.conn = sqlite3.connect(str(self.path), timeout=15, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=FULL")
        self.conn.execute("PRAGMA busy_timeout=15000")
        self.schema()
        self.seed()

    @contextmanager
    def tx(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def schema(self):
        self.conn.executescript(
            """
        CREATE TABLE IF NOT EXISTS areas(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS restaurant_tables(
            id INTEGER PRIMARY KEY, area_id INTEGER NOT NULL REFERENCES areas(id),
            name TEXT NOT NULL, capacity INTEGER NOT NULL DEFAULT 4, active INTEGER NOT NULL DEFAULT 1,
            UNIQUE(area_id,name));
        CREATE TABLE IF NOT EXISTS categories(
            id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('YEMEK','YAN_URUN','ICECEK')),
            active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY, category_id INTEGER NOT NULL REFERENCES categories(id),
            name TEXT NOT NULL, price REAL NOT NULL CHECK(price>=0),
            image_path TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1,
            UNIQUE(category_id,name));
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY,
            order_type TEXT NOT NULL CHECK(order_type IN ('MASA','GEL_AL')),
            table_id INTEGER REFERENCES restaurant_tables(id),
            status TEXT NOT NULL CHECK(status IN ('OPEN','PAID','CANCELLED')),
            note TEXT DEFAULT '', address TEXT DEFAULT '',
            created_at TEXT NOT NULL, closed_at TEXT);
        CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES products(id),
            product_name TEXT NOT NULL, unit_price REAL NOT NULL CHECK(unit_price>=0),
            quantity INTEGER NOT NULL CHECK(quantity>0));
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
            method TEXT NOT NULL CHECK(method IN ('NAKIT','KART')),
            amount REAL NOT NULL CHECK(amount>0), received REAL NOT NULL DEFAULT 0,
            change_amount REAL NOT NULL DEFAULT 0, paid_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit_logs(
            id INTEGER PRIMARY KEY, action TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS pending_day_ends(
            business_date TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS day_closures(
            business_date TEXT PRIMARY KEY,
            closed_at TEXT NOT NULL,
            report_html TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);
        CREATE INDEX IF NOT EXISTS idx_payments_order ON payments(order_id);
        CREATE INDEX IF NOT EXISTS idx_open_tables ON orders(table_id, status);
        CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
        CREATE INDEX IF NOT EXISTS idx_payments_paid ON payments(paid_at);
        """
        )

        pcols = {r["name"] for r in self.conn.execute("PRAGMA table_info(products)")}
        if "image_path" not in pcols:
            self.conn.execute("ALTER TABLE products ADD COLUMN image_path TEXT DEFAULT ''")
        ocols = {r["name"] for r in self.conn.execute("PRAGMA table_info(orders)")}
        if "address" not in ocols:
            self.conn.execute("ALTER TABLE orders ADD COLUMN address TEXT DEFAULT ''")
        if "note" not in ocols:
            self.conn.execute("ALTER TABLE orders ADD COLUMN note TEXT DEFAULT ''")
        self.conn.commit()

        required = [("YEMEK", "YEMEK"), ("YAN ÜRÜN", "YAN_URUN"), ("İÇECEK", "ICECEK")]
        for n, k in required:
            self.conn.execute("INSERT OR IGNORE INTO categories(name,kind) VALUES(?,?)", (n, k))

        mapping = {
            "Döner": "YEMEK",
            "Burger": "YEMEK",
            "Pide": "YEMEK",
            "Atıştırmalık": "YAN ÜRÜN",
            "Soğuk İçecek": "İÇECEK",
            "Sıcak İçecek": "İÇECEK",
        }
        name_to_kind = {"YEMEK": "YEMEK", "YAN ÜRÜN": "YAN_URUN", "İÇECEK": "ICECEK"}
        for old, new in mapping.items():
            target = self.conn.execute("SELECT id FROM categories WHERE name=?", (new,)).fetchone()
            source = self.conn.execute("SELECT id FROM categories WHERE name=?", (old,)).fetchone()
            if source and target and source["id"] != target["id"]:
                self.conn.execute(
                    "UPDATE products SET category_id=? WHERE category_id=?",
                    (target["id"], source["id"]),
                )
                self.conn.execute("DELETE FROM categories WHERE id=?", (source["id"],))
            elif source and not target:
                self.conn.execute(
                    "UPDATE categories SET name=?, kind=? WHERE id=?",
                    (new, name_to_kind[new], source["id"]),
                )
        self.conn.commit()

    def seed(self):
        """Örnek menüyü yalnızca ilk kurulumda oluştur."""
        with self.tx():
            if self.conn.execute("SELECT 1 FROM areas LIMIT 1").fetchone():
                return
            self.conn.execute("INSERT OR IGNORE INTO areas(id,name) VALUES(1,'SALON'),(2,'DIŞARI')")
            for aid in (1, 2):
                for i in range(1, 9):
                    self.conn.execute(
                        "INSERT OR IGNORE INTO restaurant_tables(area_id,name,capacity) VALUES(?,?,4)",
                        (aid, f"MASA {i}"),
                    )
            defaults = [
                ("Döner Dürüm", "YEMEK", 120),
                ("Et Döner Porsiyon", "YEMEK", 180),
                ("Tavuk Döner Dürüm", "YEMEK", 100),
                ("İskender", "YEMEK", 220),
                ("Lahmacun", "YEMEK", 70),
                ("Patates Kızartması", "YAN ÜRÜN", 55),
                ("Mercimek Çorbası", "YAN ÜRÜN", 65),
                ("Su", "İÇECEK", 15),
                ("Ayran", "İÇECEK", 25),
                ("Kola", "İÇECEK", 35),
                ("Fanta", "İÇECEK", 35),
                ("Şalgam", "İÇECEK", 30),
                ("Çay", "İÇECEK", 20),
            ]
            for n, c, p in defaults:
                cat = self.conn.execute("SELECT id FROM categories WHERE name=?", (c,)).fetchone()
                if cat:
                    self.conn.execute(
                        "INSERT OR IGNORE INTO products(category_id,name,price) VALUES(?,?,?)",
                        (cat["id"], n, p),
                    )

    @staticmethod
    def now():
        return datetime.now().isoformat(timespec="seconds")

    def areas(self):
        return self.conn.execute("SELECT * FROM areas ORDER BY id").fetchall()

    def tables(self, area_id):
        return self.conn.execute(
            """
        SELECT t.*, o.id order_id,
          COALESCE((SELECT SUM(unit_price*quantity) FROM order_items WHERE order_id=o.id),0) total
        FROM restaurant_tables t
        LEFT JOIN orders o ON o.table_id=t.id AND o.status='OPEN'
        WHERE t.area_id=? AND t.active=1 ORDER BY t.id
        """,
            (area_id,),
        ).fetchall()

    def categories(self, kind=None):
        if kind:
            return self.conn.execute(
                "SELECT * FROM categories WHERE kind=? AND active=1 ORDER BY id", (kind,)
            ).fetchall()
        return self.conn.execute("SELECT * FROM categories WHERE active=1 ORDER BY id").fetchall()

    def products(self, kind=None, active_only=False):
        q = "SELECT p.*, c.name category, c.kind FROM products p JOIN categories c ON c.id=p.category_id"
        cond, args = [], []
        if kind:
            cond.append("c.kind=?")
            args.append(kind)
        if active_only:
            cond.append("p.active=1")
        if cond:
            q += " WHERE " + " AND ".join(cond)
        q += " ORDER BY CASE c.kind WHEN 'YEMEK' THEN 1 WHEN 'YAN_URUN' THEN 2 ELSE 3 END, p.id"
        return self.conn.execute(q, args).fetchall()

    def product(self, pid):
        return self.conn.execute(
            "SELECT p.*, c.name category, c.kind FROM products p JOIN categories c ON c.id=p.category_id WHERE p.id=?",
            (pid,),
        ).fetchone()

    def open_order(self, table_id):
        return self.conn.execute(
            "SELECT * FROM orders WHERE table_id=? AND status='OPEN' LIMIT 1", (table_id,)
        ).fetchone()

    def order(self, oid):
        return self.conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()

    def create_order(self, typ, table_id=None):
        with self.tx():
            now = self.now()
            if self.day_closure(now[:10]):
                raise ValueError("Bugün kapatıldı. Yeni adisyon sonraki takvim gününde açılabilir.")
            if typ == "MASA":
                table = self.conn.execute(
                    "SELECT id FROM restaurant_tables WHERE id=? AND active=1", (table_id,)
                ).fetchone()
                if not table:
                    raise ValueError("Aktif bir masa seçin.")
                existing = self.open_order(table_id)
                if existing:
                    return existing["id"]
            elif typ != "GEL_AL" or table_id is not None:
                raise ValueError("Sipariş türü veya masa bilgisi geçersiz.")
            cur = self.conn.execute(
                "INSERT INTO orders(order_type,table_id,status,created_at,note,address) VALUES(?,?, 'OPEN',?,?,?)",
                (typ, table_id, now, "", ""),
            )
            oid = cur.lastrowid
            self.conn.execute(
                "INSERT INTO audit_logs(action,detail,created_at) VALUES(?,?,?)",
                ("ADİSYON OLUŞTU", f"#{oid}", self.now()),
            )
        return oid

    def set_order_meta(self, oid, note="", address=""):
        with self.tx():
            self.conn.execute(
                "UPDATE orders SET note=?, address=? WHERE id=?", (note or "", address or "", oid)
            )

    def add_item(self, oid, pid, qty=1):
        if type(qty) is not int or qty < 1:
            raise ValueError("Geçersiz adet.")
        with self.tx():
            self.ensure_editable_order(oid)
            p = self.product(pid)
            if not p or not p["active"]:
                raise ValueError("Ürün aktif değil.")
            row = self.conn.execute(
                "SELECT id FROM order_items WHERE order_id=? AND product_id=? AND unit_price=? AND product_name=?",
                (oid, pid, p["price"], p["name"]),
            ).fetchone()
            if row:
                self.conn.execute(
                    "UPDATE order_items SET quantity=quantity+? WHERE id=?", (qty, row["id"])
                )
            else:
                self.conn.execute(
                    "INSERT INTO order_items(order_id,product_id,product_name,unit_price,quantity) VALUES(?,?,?,?,?)",
                    (oid, pid, p["name"], p["price"], qty),
                )

    def items(self, oid):
        return self.conn.execute(
            "SELECT * FROM order_items WHERE order_id=? ORDER BY id", (oid,)
        ).fetchall()

    def total(self, oid):
        r = self.conn.execute(
            "SELECT COALESCE(SUM(unit_price*quantity),0) v FROM order_items WHERE order_id=?",
            (oid,),
        ).fetchone()
        return round(float(r["v"]), 2)

    def item_change(self, iid, delta):
        with self.tx():
            if type(delta) is not int:
                raise ValueError("Adet değişimi tam sayı olmalı.")
            item = self.conn.execute(
                "SELECT order_id, quantity FROM order_items WHERE id=?", (iid,)
            ).fetchone()
            if not item:
                return
            self.ensure_editable_order(item["order_id"])
            q = item["quantity"] + delta
            if q <= 0:
                self.conn.execute("DELETE FROM order_items WHERE id=?", (iid,))
            else:
                self.conn.execute("UPDATE order_items SET quantity=? WHERE id=?", (q, iid))

    def remove_item(self, iid):
        with self.tx():
            item = self.conn.execute(
                "SELECT order_id FROM order_items WHERE id=?", (iid,)
            ).fetchone()
            if item:
                self.ensure_editable_order(item["order_id"])
            self.conn.execute("DELETE FROM order_items WHERE id=?", (iid,))

    def ensure_editable_order(self, oid):
        """Tahsilat başladıktan sonra sipariş satırları sabit kalır."""
        order = self.order(oid)
        if not order or order["status"] != "OPEN":
            raise ValueError("Yalnızca açık adisyonun ürünleri değiştirilebilir.")
        if self.paid_total(oid) > 0:
            raise ValueError(
                "Ödeme başlamış adisyonun ürünleri değiştirilemez. Kalan ödemeyi tamamlayın."
            )

    def paid_total(self, oid):
        r = self.conn.execute(
            "SELECT COALESCE(SUM(amount),0) v FROM payments WHERE order_id=?", (oid,)
        ).fetchone()
        return round(float(r["v"]), 2)

    def payments_for(self, oid):
        return self.conn.execute(
            "SELECT * FROM payments WHERE order_id=? ORDER BY id", (oid,)
        ).fetchall()

    def pay(self, oid, method, amount, received):
        with self.tx():
            order = self.order(oid)
            if not order or order["status"] != "OPEN":
                raise ValueError("Yalnızca açık adisyona ödeme alınabilir.")
            if method not in ("NAKIT", "KART"):
                raise ValueError("Geçersiz ödeme yöntemi.")
            grand = self.total(oid)
            due = round(grand - self.paid_total(oid), 2)
            amount = round(float(amount), 2)
            if due <= 0:
                raise ValueError("Adisyon zaten tamamen ödenmiş.")
            if not isfinite(amount) or amount <= 0 or amount > due:
                raise ValueError("Ödeme tutarı kalan borcu aşamaz.")
            if method == "NAKIT":
                received = round(float(received), 2)
                if not isfinite(received) or received < amount:
                    raise ValueError("Alınan nakit yetersiz.")
                change = round(received - amount, 2)
            else:
                received = amount
                change = 0
            paid_at = self.now()
            self.conn.execute(
                "INSERT INTO payments(order_id,method,amount,received,change_amount,paid_at) VALUES(?,?,?,?,?,?)",
                (oid, method, amount, received, change, paid_at),
            )
            if amount == due:
                self.conn.execute(
                    "UPDATE orders SET status='PAID', closed_at=? WHERE id=?", (paid_at, oid)
                )
        return amount, change

    def add_table(self, area_id, name):
        name = name.strip()
        if not name:
            raise ValueError("Masa adı boş bırakılamaz.")
        with self.tx():
            existing = self.conn.execute(
                "SELECT id, active FROM restaurant_tables WHERE area_id=? AND name=?",
                (area_id, name),
            ).fetchone()
            if existing:
                if existing["active"]:
                    raise ValueError("Bu bölümde aynı isimde bir masa var.")
                self.conn.execute(
                    "UPDATE restaurant_tables SET active=1 WHERE id=?", (existing["id"],)
                )
            else:
                self.conn.execute(
                    "INSERT INTO restaurant_tables(area_id,name) VALUES(?,?)", (area_id, name)
                )

    def deactivate_table(self, tid):
        with self.tx():
            if self.open_order(tid):
                raise ValueError("Dolu masa silinemez.")
            self.conn.execute("UPDATE restaurant_tables SET active=0 WHERE id=?", (tid,))

    @staticmethod
    def validate_product(name, price):
        if not name.strip():
            raise ValueError("Ürün adı girin.")
        if not isfinite(price) or round(price, 2) <= 0:
            raise ValueError("Fiyat en az 0,01 TL olmalı.")
        return name.strip(), round(price, 2)

    def save_product(self, pid, name, cat_id, price, image_path, active):
        name, price = self.validate_product(name, price)
        with self.tx():
            self.conn.execute(
                "UPDATE products SET name=?,category_id=?,price=?,image_path=?,active=? WHERE id=?",
                (name, cat_id, price, image_path or "", int(active), pid),
            )

    def add_product(self, name, cat_id, price, image_path=""):
        name, price = self.validate_product(name, price)
        with self.tx():
            cur = self.conn.execute(
                "INSERT INTO products(category_id,name,price,image_path,active) VALUES(?,?,?,?,1)",
                (cat_id, name, price, image_path or ""),
            )
            return cur.lastrowid

    def delete_product(self, pid):
        p = self.product(pid)
        if not p:
            raise ValueError("Ürün bulunamadı.")
        refs = self.conn.execute(
            "SELECT COUNT(*) n FROM order_items WHERE product_id=?", (pid,)
        ).fetchone()["n"]
        with self.tx():
            if refs:
                safe_name = f"__SILINEN_{pid}__"
                self.conn.execute(
                    "UPDATE products SET name=?, active=0 WHERE id=?", (safe_name, pid)
                )
            else:
                self.conn.execute("DELETE FROM products WHERE id=?", (pid,))

    def day_closure(self, day):
        return self.conn.execute(
            "SELECT * FROM day_closures WHERE business_date=?", (day,)
        ).fetchone()

    def open_orders(self):
        return self.conn.execute("SELECT id FROM orders WHERE status='OPEN' ORDER BY id").fetchall()

    def cancel_empty_order(self, oid):
        """Ürünü ve ödemesi olmayan açık adisyonu denetim kaydıyla iptal eder."""
        with self.tx():
            order = self.order(oid)
            if not order or order["status"] != "OPEN":
                raise ValueError("Adisyon açık değil.")
            if self.items(oid) or self.paid_total(oid):
                raise ValueError("Yalnızca ürünsüz ve ödemesiz adisyon iptal edilebilir.")
            self.conn.execute(
                "UPDATE orders SET status='CANCELLED', closed_at=? WHERE id=?", (self.now(), oid)
            )
            self.conn.execute(
                "INSERT INTO audit_logs(action,detail,created_at) VALUES(?,?,?)",
                ("BOŞ ADİSYON İPTAL", f"#{oid}", self.now()),
            )

    def history(self, fd=None, td=None):
        return self.conn.execute(
            """
        SELECT o.*, t.name table_name, a.name area_name,
            COALESCE((SELECT SUM(unit_price*quantity) FROM order_items WHERE order_id=o.id),0) total,
            COALESCE((SELECT SUM(amount) FROM payments WHERE order_id=o.id),0) paid
        FROM orders o LEFT JOIN restaurant_tables t ON t.id=o.table_id LEFT JOIN areas a ON a.id=t.area_id
        WHERE (? IS NULL OR date(o.created_at) >= ?)\n          AND (? IS NULL OR date(o.created_at) <= ?) ORDER BY o.id DESC
        """,
            (fd, fd, td, td),
        ).fetchall()

    def order_detail(self, oid):
        order = self.conn.execute(
            "SELECT o.*, t.name table_name, a.name area_name FROM orders o LEFT JOIN restaurant_tables t ON t.id=o.table_id LEFT JOIN areas a ON a.id=t.area_id WHERE o.id=?",
            (oid,),
        ).fetchone()
        if not order:
            return None, [], []
        return order, self.items(oid), self.payments_for(oid)

    def report(self, fd, td):
        """Satışı, son ödemenin yapıldığı günün raporuna bir kez ekler."""
        paid_order_filter = """
            o.status='PAID'
            AND date(COALESCE(
                o.closed_at,
                (SELECT MAX(pp2.paid_at) FROM payments pp2 WHERE pp2.order_id=o.id)
            )) BETWEEN ? AND ?
        """

        sums = self.conn.execute(
            f"""
            SELECT
                COALESCE(SUM(p.amount),0) revenue,
                COALESCE(SUM(CASE WHEN p.method='NAKIT' THEN p.amount ELSE 0 END),0) cash,
                COALESCE(SUM(CASE WHEN p.method='KART' THEN p.amount ELSE 0 END),0) card
            FROM payments p
            JOIN orders o ON o.id=p.order_id
            WHERE {paid_order_filter}
        """,
            (fd, td),
        ).fetchone()

        orders = self.conn.execute(
            f"""
            SELECT COUNT(*) n
            FROM orders o
            WHERE {paid_order_filter}
        """,
            (fd, td),
        ).fetchone()["n"]

        products = self.conn.execute(
            f"""
            SELECT
                oi.product_name,
                SUM(oi.quantity) qty,
                SUM(oi.unit_price * oi.quantity) revenue
            FROM order_items oi
            JOIN orders o ON o.id=oi.order_id
            WHERE {paid_order_filter}
            GROUP BY oi.product_id, oi.product_name
            ORDER BY qty DESC, revenue DESC, MIN(oi.id)
        """,
            (fd, td),
        ).fetchall()

        return sums, orders, products

    def integrity(self):
        return self.conn.execute("PRAGMA integrity_check").fetchone()[0]

    def close(self):
        try:
            self.conn.execute("PRAGMA wal_checkpoint(FULL)")
        except Exception:
            pass
        self.conn.close()
