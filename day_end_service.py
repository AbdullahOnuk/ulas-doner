"""Takvim günü kapanışını kalıcı kaydeder, raporu dışa aktarır ve yedekler."""

import os
from paths import DATA_DIR
from print_service import make_dayend_receipt


def save_day_end(db, backups):
    # BEGIN IMMEDIATE: açık hesap kontrolü ile kapanış kaydı birlikte yapılır.
    # Aynı güne tekrar basılması yeni kayıt üretmez; mevcut raporu tekrar verir.
    with db.tx():
        day = db.now()[:10]
        closure = db.day_closure(day)
        if closure:
            html = closure["report_html"]
        else:
            opened = db.open_orders()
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
                ("GÜN KAPATILDI", day, db.now()),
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
    except Exception as error:
        raise RuntimeError(
            f"Gün kapanışı veritabanına kaydedildi; rapor/yedek işlemi tamamlanamadı. "
            f"Aynı düğmeyle yeniden deneyebilirsiniz. Ayrıntı: {error}"
        ) from error
    finally:
        temporary.unlink(missing_ok=True)
    return target, backup_path, html
