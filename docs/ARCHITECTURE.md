# Mimari ve iş kuralları

## Katmanlar

- `main.py`: uygulama başlangıcı.
- `ui/views`: ana ekran ve sipariş görünümü.
- `ui/dialogs`: kullanıcı etkileşimi ve küçük pencereler.
- `db.py`: SQLite veri erişimi, transaction ve veri doğrulamaları.
- Servis dosyaları: rapor tarihi, gün kapanışı, yedek ve yazdırma.

```mermaid
flowchart LR
    Main[main.py] --> UI[PySide6 pencereleri]
    UI --> DB[Database]
    UI --> Services[Gün sonu / yedek / yazdırma]
    Services --> DB
    DB --> SQLite[(SQLite)]
```

## Gün kapanışı

Uygulama açılışta ve yerel tarih değiştiğinde `pending_day_ends` tablosuna
aktif günü ekler. Önceki günlere ait bekleyen kayıtları tarih sırasıyla işler.
Programın hiç açılmadığı ve satış olmayan günlere boş rapor oluşturmaz.
Otomatik kapanış açık hesapları değiştirmez. Satış, son ödeme tarihinde
raporlanır. Rapor ve yedek yazılınca bekleyen kayıt kaldırılır. Hata olursa
bir dakika sonra veya sonraki açılışta yeniden denenir.

### Elle kapanış

1. Kullanıcı kapatmayı onaylar.
2. `BEGIN IMMEDIATE` işleminde mevcut kapanış ve açık adisyonlar kontrol edilir.
3. Açık hesap varsa kapanış yapılmaz. Ürünsüz ve ödemesiz hesaplar ayrıca iptal edilir.
4. Rapor HTML'i `day_closures` tablosuna takvim tarihi anahtarıyla kaydedilir.
5. Transaction tamamlandıktan sonra rapor dışa aktarılır ve yedek alınır.
6. Kullanıcıya fiş sorulur. Yazdırma iptali kapanış kaydını değiştirmez.

Dosya/yedek hatası kapanış kaydını geri almaz. Kullanıcıya bu durum açıkça
söylenir; aynı işlemi tekrarlamak mevcut raporu kullanır. Yeni kapanış oluşmaz.
Tekrar başlatma kapanışı kaldırmaz. Ertesi takvim günü yeni sipariş açılabilir.
Bu bir vardiya yönetimi veya mali Z raporu sistemi değildir.

## Geçmiş

Hazır filtreler ile özel tarih alanı bağımsızdır. Özel alanlar, “Özel tarihi
getir” tıklanana kadar sorguyu değiştirmez. Tüm kayıtlar sorgusunda tarih
sınırı uygulanmaz; kullanıcıya 1752–9999 gibi teknik uç değerler gösterilmez.
Açık gel-al siparişleri de geçmişten yeniden açılabilir.

## Ödeme bütünlüğü

Kapalı adisyon ve tahsilat başlamış adisyonun ürünleri değiştirilemez.
Kısmi ödeme sonrası kalan tutar ayrı ödeme satırıyla tamamlanır.
Bu basit iş kuralı ödeme/ürün toplamının sonradan tutarsızlaşmasını önler.
İade ve tahsilat geri alma ayrı bir özellik olarak henüz uygulanmamıştır.

## Test sınırları

`tools/run_tests.py` her dosyayı ayrı süreçte ve geçici veritabanıyla çalıştırır.
Testler kapanışın tekrarını, sonraki günü, ödeme bütünlüğünü, geçmiş filtrelerini,
raporları, yedek içeriğini ve bazı hata durumlarını kapsar.
Gerçek yazıcı, farklı Windows makineleri ve güç kesintisi ayrı saha testleridir.
