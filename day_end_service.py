"""Takvim günü kapanışını kalıcı kaydeder, raporu dışa aktarır ve yedekler."""

import os
from datetime import date, timedelta
from paths import DATA_DIR
from print_service import make_dayend_receipt


def close_previous_days(db, backups):
    """Bugünü izlemeye al. Gece veya sonraki açılışta bekleyen günleri tamamla."""
    today = db.now()[:10]
    yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    with db.tx():
        # İlk güncellemede dünkü satışlar da varsa kapanışlarını kaçırma.
        for day in (today, yesterday):
            if db.day_closure(day):
                continue
            if day != today and not db.conn.execute(
                "SELECT 1 FROM orders WHERE status='PAID' AND date(closed_at)=? LIMIT 1",
                (day,),
            ).fetchone():
                continue
            db.conn.execute(
                "INSERT OR IGNORE INTO pending_day_ends(business_date) VALUES(?)", (day,)
            )
        pending = db.conn.execute(
            "SELECT business_date FROM pending_day_ends WHERE business_date < ? ORDER BY business_date",
            (today,),
        ).fetchall()
    completed = []
    for row in pending:
        day = row["business_date"]
        save_day_end(db, backups, automatic_day=day)
        completed.append(day)
    return completed


def save_day_end(db, backups, *, automatic_day=None, expected_day=None):
    # BEGIN IMMEDIATE: açık hesap kontrolü ile kapanış kaydı birlikte yapılır.
    # Aynı güne tekrar basılması yeni kayıt üretmez; mevcut raporu tekrar verir.
    with db.tx():
        today = db.now()[:10]
        if expected_day is not None and expected_day != today:
            raise ValueError("Tarih değişti. Gün Sonu ekranını yeniden açın.")
        if automatic_day is not None and automatic_day >= today:
            raise ValueError("Yalnızca geçmiş günler otomatik kapatılabilir.")
        day = automatic_day or today
        closure = db.day_closure(day)
        if closure:
            html = closure["report_html"]
        else:
            # Açık hesaplar son ödeme tarihinde raporlanır, gece devredilir.
            opened = db.open_orders() if automatic_day is None else []
            if opened:
                numbers = ", ".join(str(row["id"]) for row in opened[:10])
                raise ValueError(
                    f"{len(opened)} açık adisyon var (No: {numbers}). "
                    "Geçmiş > Açık adisyona dön ile hesapları tamamlayın. "
                    "Ürünsüz ve ödemesiz hesapları boş adisyon iptaliyle kapatın."
                )
            sums, count, products = db.report(day, day)
            year, month, date = day.split("-")
            html = make_dayend_receipt(f"{date}.{month}.{year}", sums, count, products)
            db.conn.execute(
                "INSERT INTO day_closures(business_date,closed_at,report_html) VALUES(?,?,?)",
                (day, db.now(), html),
            )
            db.conn.execute(
                "INSERT INTO audit_logs(action,detail,created_at) VALUES(?,?,?)",
                ("OTOMATİK GÜN SONU" if automatic_day else "GÜN KAPATILDI", day, db.now()),
            )
    # Kapanış DB'de kalıcıdır. Dışa aktarma/yedek hatası olursa tekrar denenebilir.
    folder = DATA_DIR / "day_end_reports"
    target = folder / f"gun_sonu_{day}.html"
    temporary = target.with_suffix(".tmp")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        temporary.write_text(html, encoding="utf-8")
        os.replace(temporary, target)
        backup_path = backups.day_end_backup()
        with db.tx():
            db.conn.execute("DELETE FROM pending_day_ends WHERE business_date=?", (day,))
    except Exception as error:
        raise RuntimeError(
            f"Gün kapanışı veritabanına kaydedildi; rapor/yedek işlemi tamamlanamadı. "
            f"Aynı düğmeyle yeniden deneyebilirsiniz. Ayrıntı: {error}"
        ) from error
    finally:
        temporary.unlink(missing_ok=True)
    return target, backup_path, html
