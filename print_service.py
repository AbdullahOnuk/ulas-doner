"""Fiş ve rapor için HTML oluşturur; yazıcı iletişimini yönetir."""

from html import escape
from datetime import datetime
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrintDialog


def tr_money(v):
    return f"{float(v):.2f} ₺"


def _brand_block_bw():
    return """
    <div style='text-align:center;margin-bottom:6px;'>
      <svg width='108' height='92' viewBox='0 0 108 92' xmlns='http://www.w3.org/2000/svg' aria-label='Ulaş Döner logosu'>
        <circle cx='54' cy='18' r='7' fill='white' stroke='black' stroke-width='4'/>
        <line x1='54' y1='25' x2='54' y2='72' stroke='black' stroke-width='4'/>
        <path d='M40 25 C34 29, 32 38, 32 48 C32 63, 40 72, 54 72 C68 72, 76 63, 76 48 C76 38, 74 29, 68 25 Z' fill='white' stroke='black' stroke-width='3'/>
        <path d='M39 31 C48 28,60 28,69 31' stroke='black' stroke-width='2.2' fill='none'/>
        <path d='M37 39 C47 36,61 36,71 39' stroke='black' stroke-width='2.2' fill='none'/>
        <path d='M36 47 C47 44,61 44,72 47' stroke='black' stroke-width='2.2' fill='none'/>
        <path d='M37 55 C48 52,60 52,71 55' stroke='black' stroke-width='2.2' fill='none'/>
        <path d='M40 63 C49 61,59 61,68 63' stroke='black' stroke-width='2.2' fill='none'/>
        <path d='M22 28 L31 67' stroke='black' stroke-width='4' stroke-linecap='round'/>
        <path d='M86 28 L77 67' stroke='black' stroke-width='4' stroke-linecap='round'/>
      </svg>
      <div style='font-size:22px;font-weight:900;letter-spacing:1px;margin-top:2px;'>ULAŞ DÖNER</div>
      <div style='font-size:10px;color:#444;'>ADİSYON & KASA YÖNETİMİ</div>
    </div>
    """


def make_receipt(title, oid, order, items, total, payments):
    rows = "".join(
        f"<tr><td>{escape(i['product_name'])}</td><td class='qty'>{i['quantity']}</td>"
        f"<td class='price'>{tr_money(i['unit_price'] * i['quantity'])}</td></tr>"
        for i in items
    )
    pays = "".join(
        f"<div class='line'><span>{'Nakit' if p['method']=='NAKIT' else 'Kart'}</span><span>{tr_money(p['amount'])}</span></div>"
        + (
            f"<div class='small'>Alınan: {tr_money(p['received'])} &nbsp; • &nbsp; Para üstü: {tr_money(p['change_amount'])}</div>"
            if p["method"] == "NAKIT"
            else ""
        )
        for p in payments
    )
    if payments and order and order["status"] == "OPEN":
        remaining = total - sum(payment["amount"] for payment in payments)
        pays += f"<div><b>KALAN: {tr_money(remaining)}</b></div>"
    extra = ""
    if order and order["note"]:
        extra += f"<div class='meta'><b>Sipariş Notu:</b><br>{escape(order['note']).replace(chr(10), '<br>')}</div>"
    if order and order["order_type"] == "GEL_AL" and order["address"]:
        extra += f"<div class='meta'><b>Adres / Müşteri Bilgisi:</b><br>{escape(order['address']).replace(chr(10), '<br>')}</div>"
    return f"""<!doctype html><html><head><meta charset='utf-8'>
    <style>
      body{{font-family:Arial,sans-serif;color:#111;background:#fff;width:290px;margin:0 auto;font-size:12px;}}
      .center{{text-align:center;}}
      .muted{{color:#555;font-size:10px;}}
      hr{{border:0;border-top:1px dashed #555;margin:9px 0;}}
      table{{width:100%;border-collapse:collapse;}}
      th{{text-align:left;border-bottom:1px solid #222;padding:4px 0;}}
      td{{padding:4px 0;vertical-align:top;}}
      .qty{{width:35px;text-align:center;}}
      .price{{width:75px;text-align:right;white-space:nowrap;}}
      .grand{{font-size:17px;font-weight:bold;}}
      .line{{display:flex;justify-content:space-between;margin:4px 0;}}
      .small{{font-size:9px;color:#555;text-align:right;}}
      .thanks{{text-align:center;margin-top:12px;font-weight:bold;}}
      .meta{{font-size:10px; margin:6px 0; white-space:normal;}}
    </style></head><body>
      {_brand_block_bw()}
      <div class='center'>{escape(title)}<br>Adisyon #{oid}</div>
      <div class='center muted'>{datetime.now():%d.%m.%Y %H:%M}</div>
      <hr>
      <table><tr><th>Ürün</th><th class='qty'>Ad.</th><th class='price'>Tutar</th></tr>{rows}</table>
      <hr><div class='line grand'><span>TOPLAM</span><span>{tr_money(total)}</span></div>
      <hr>{pays}
      {extra}
      <div class='thanks'>Teşekkür ederiz.</div>
    </body></html>"""


def make_sales_report_receipt(report_title, period_text, sums, order_count, products):
    rows = "".join(
        f"<tr><td>{escape(x['product_name'])}</td><td class='qty'>{x['qty']}</td><td class='price'>{tr_money(x['revenue'])}</td></tr>"
        for x in products
    )
    total_qty = sum(int(x["qty"]) for x in products)
    return f"""<!doctype html><html><head><meta charset='utf-8'>
    <style>
      body{{font-family:Arial,sans-serif;color:#111;background:#fff;width:310px;margin:0 auto;font-size:12px;}}
      hr{{border:0;border-top:1px dashed #555;margin:9px 0;}}
      .line{{display:flex;justify-content:space-between;margin:4px 0;}}
      .muted{{font-size:10px;color:#555;text-align:center;}}
      table{{width:100%;border-collapse:collapse;}}
      th{{text-align:left;border-bottom:1px solid #222;padding:4px 0;}}
      td{{padding:4px 0;vertical-align:top;}}
      .qty{{width:35px;text-align:center;}}
      .price{{width:85px;text-align:right;white-space:nowrap;}}
    </style></head><body>
      {_brand_block_bw()}
      <div style='text-align:center;font-weight:900;'>{escape(report_title)}</div>
      <div class='muted'>{escape(period_text)}</div>
      <hr>
      <div class='line'><span>Toplam Ciro</span><span><b>{tr_money(sums['revenue'])}</b></span></div>
      <div class='line'><span>Nakit</span><span>{tr_money(sums['cash'])}</span></div>
      <div class='line'><span>Kart</span><span>{tr_money(sums['card'])}</span></div>
      <div class='line'><span>Ödenen Adisyon</span><span>{order_count}</span></div>
      <div class='line'><span>Satılan Ürün</span><span>{total_qty}</span></div>
      <hr>
      <div style='font-weight:900;margin-bottom:4px;'>ÜRÜN SATIŞLARI</div>
      <table><tr><th>Ürün</th><th class='qty'>Ad.</th><th class='price'>Kazanç</th></tr>{rows}</table>
    </body></html>"""


def make_dayend_receipt(day_text, sums, order_count, products):
    return make_sales_report_receipt("GÜN SONU", day_text, sums, order_count, products)


def print_html(parent, html):
    doc = QTextDocument()
    doc.setHtml(html)
    dlg = QPrintDialog(parent)
    if dlg.exec():
        doc.print(dlg.printer())
