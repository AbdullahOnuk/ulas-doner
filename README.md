<p align="center">
  <img src="assets/ulas_mark.svg" width="105" alt="Ulaş Döner logosu">
</p>

<h1 align="center">Ulaş Döner</h1>
<p align="center"><strong>Masa ve gel-al siparişleri · Adisyon takibi · Gün sonu raporları</strong></p>
<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/PySide6-185B42?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6">
  <img src="https://img.shields.io/badge/SQLite-074B70?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
</p>

---

Ulaş Döner’i dönem projem olarak, bir dönercide siparişin alınmasından kasanın kapatılmasına kadar geçen süreci tek ekrandan yönetebilmek için geliştirdim. Ana ekranda hangi masaların dolu olduğunu, açık hesapların tutarını ve günün nakit ve kart satışlarını görebilirsiniz.

Uygulama kayıtları bilgisayarda tutar. Sipariş almak için internet bağlantısı veya ayrı bir veritabanı sunucusu gerekmez.

![Salon görünümünde açık ve boş masalar ile günlük kasa özeti](docs/screens/salon.png)

## ✨ Özellikler

| Özellik | Nasıl çalışır? |
| --- | --- |
| 🪑 Masa takibi | Salon ve dışarıdaki masaları ayrı sekmelerden izleyebilir, dolu bir masaya tıklayarak adisyona dönebilirsiniz. |
| 🥡 Gel-al | Masa seçmeden sipariş açabilir, siparişe özel not ekleyebilirsiniz. |
| 🍽️ Menü yönetimi | Yemek, yan ürün ve içecekleri düzenleyebilir, fiyatlarını güncelleyebilirsiniz. |
| 💳 Parçalı ödeme | Aynı adisyonda nakit ve kart ödemelerini ayrı ayrı kaydedebilirsiniz. Uygulama para üstünü ve kalan hesabı hesaplar. |
| 🧾 Fiş ve geçmiş | Fiş yazdırabilir, geçmiş adisyonların ürünlerini ve ödeme kayıtlarını inceleyebilirsiniz. |
| 📊 Satış raporları | Belirli bir tarih aralığındaki satışları inceleyebilir ve gün sonu raporunu kaydedebilirsiniz. |
| 💾 Otomatik yedekleme | Uygulama SQLite veritabanını düzenli olarak ZIP dosyasına yedekler. |

## 🥙 Bir siparişin adımları

**1. Masayı seçin.** Salon bölümünde Masa 2’yi açın. Başlangıç menüsünden iki Döner Dürüm ve iki Ayran ekleyin. Dürümlerden biri soğansız istenirse bunu sipariş notuna yazın.

![Masa 2 adisyonunda iki dürüm ve iki ayran](docs/screens/adisyon.png)

**2. İlk ödemeyi alın.** Hesap 290 TL. Müşteri 150 TL’sini nakit ödemek için 200 TL verirse *Ödeme* alanına 150, *Alınan* alanına 200 girin. Uygulama 50 TL para üstü gösterir.

<p align="center">
  <img src="docs/screens/odeme.png" width="520" alt="150 TL nakit ödeme için 200 TL alındığında hesaplanan 50 TL para üstü">
</p>

**3. Hesabı kapatın.** Kalan 140 TL’yi kartla kaydedin. Geçmişte aynı adisyonun altında iki ödeme görürsünüz. Bu siparişin ciroya katkısı 290 TL’dir.

> İlk ödemeden sonra ürünler değiştirilemez. Ödemeyi onaylamadan önce ürünleri ve adetleri kontrol edin.

## 🚀 Kurulum ve demo

Windows ve Python 3.12 ile test ettim. Projeyi indirin ve `main.py` dosyasının bulunduğu klasörde PowerShell açın.

**İlk kurulum**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Demo verileriyle çalıştırma**

```powershell
$env:ULAS_DONER_DATA_DIR = Join-Path $PWD 'demo_verileri'
.\.venv\Scripts\python.exe main.py
```

Her yeni terminalde bu son iki komutu birlikte çalıştırın. Deneme kayıtları `demo_verileri` klasöründe kalır. Ortam değişkeni ayarlanmazsa Windows’ta varsayılan veri klasörü `%PROGRAMDATA%\UlasDoner` olur.

## 🌙 Gün sonu

**Otomatik kapanış** — Uygulama açıksa bilgisayarın yerel saatiyle 00.00’da önceki günün raporu ve yedeği kaydedilir. Kayıttan sonra gün sonu fişini yazdırmak isteyip istemediğiniz sorulur. Hayır seçerseniz veya soruyu kapatırsanız yalnızca yazdırma atlanır. Yanıt beklenirken yeni gün başlar. Program kapalıysa bekleyen kapanış bir sonraki açılışta, bilgisayar uykudaysa uyandığında tamamlanır. Raporları veri klasöründeki `day_end_reports` altında bulabilirsiniz.

Açık hesaplar yeni güne taşınır. Örneğin 290 TL’lik bir hesabın 150 TL’si gece yarısından önce, 140 TL’si sonra ödenirse 290 TL’nin tamamı son ödeme gününün cirosuna bir kez eklenir.

**Elle kapanış** — Önce açık adisyonları tamamlayın. Günü erken kapatırsanız yeni sipariş için 00.00’ı beklemeniz gerekir. Gece aynı gün ikinci kez kapatılmaz.

## 🛠️ Teknolojiler ve proje yapısı

| Bileşen | Görevi |
| --- | --- |
| Python · `main.py` | Uygulamayı başlatır ve temayı yükler. |
| PySide6 · `ui/` | Ana pencereyi, sipariş ve ödeme ekranlarını, ortak bileşenleri içerir. |
| SQLite · `db.py` | Masaları, ürünleri, adisyonları ve ödemeleri saklar. |
| `report_service.py` · `day_end_service.py` | Rapor dönemlerini hesaplar ve gün sonunu kaydeder. |
| `print_service.py` · `backup_service.py` | Fiş yazdırma ve veritabanı yedekleme işlemlerini yürütür. |
| `paths.py` | Veri, yedek ve rapor klasörlerini belirler. |

**Yedek kapsamı** — ZIP arşivleri SQLite veritabanını içerir. Başka bilgisayara taşırken ürün görsellerini ve ayarları ayrıca kopyalayın.

## 🧪 Testler

```powershell
.\.venv\Scripts\python.exe tools/run_tests.py
```

Testler geçici veri klasörlerinde çalışır. Ödeme tutarlılığı, gün sonu, yedekten geri yükleme, rapor tarihleri ve arayüz davranışları kontrol edilir. [GitHub Actions](.github/workflows/tests.yml) her push ve pull request için aynı komutu Windows üzerinde çalıştırır.

[Mimari ve iş kuralları](docs/ARCHITECTURE.md) · [Planlanan geliştirmeler](docs/ROADMAP.md)

---

<p align="center">Geliştiren · <a href="https://github.com/AbdullahOnuk">Abdullah Onuk</a></p>
