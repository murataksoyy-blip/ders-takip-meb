# DersTakip · MEB çerçeve planları ve seçmeli dersler

[2026–2027: Tüm seçmeli dersler, sınıflar ve kaynak türleri](data/secmeli-2026.md)

Kaynaklar: [Temel eğitim](https://tymm.meb.gov.tr/taslak-cerceve-planlari/temel-egitim),
[Ortaöğretim](https://tymm.meb.gov.tr/taslak-cerceve-planlari/ortaogretim),
[Din Öğretimi](https://dogm.meb.gov.tr/www/cerceve-yillik-planlar/icerik/2257),
[TYMM](https://tymm.meb.gov.tr/ogretim-programlari) ve [öğretim programı PDF’leri](https://mufredat.meb.gov.tr/).
Bu, resmî bir MEB servisi değildir.

GitHub Actions ağustos–ekim arasında her gün, diğer aylarda pazartesi günleri
kontrol eder. İki kademenin eğitim yılı aynı olmalıdır. Haftalar Excel satırlarındaki
tarihlerin ortak dağılımından, tam gün tatiller Türkiye tatil takviminden alınır.
Eksik ders veya tanınmayan şablon kontrolü başarısız olursa önceki paket korunur.
Hata ayrıntıları ve elle yeniden çalıştırma: Actions → MEB planlarını güncelle.

Seçmeli derslerde tarihli planlara öncelik verilir. Tarihsiz öğretim programları
ünite sürelerine göre o yılın öğretim haftalarına dağıtılır. **Otomatik dağılım**
bir öneridir. 12. sınıf Seçmeli Tarih önerisi Antalya ÖDM 2024 tablosuna,
İslam Kültür ve Medeniyeti 9–11 önerisi 12. sınıf planına dayanır.
Adabımuaşeret süreleri ve kazanımları PDF’den, 11–12. sınıf seçmeli alan
derslerinin kazanımları TYMM’den alınır. Program adresleri, sınıf aralıkları ve PDF şablonları
değiştiğinde dönüştürücüyü kontrol edin.

Windows, Node 24 ve Python 3.12 ile yerelde (her kontrol için boş `downloads` klasörü):

```sh
python -m pip install openpyxl==3.1.5 xlrd==2.0.2 holidays==0.110 pypdf==7.4.0 requests==2.33.0
node tools/fetch-plans.mjs downloads
python -X utf8 tools/elective-pdfs.py downloads
python -X utf8 tools/plans.py downloads data
```

`data/index.json` her yılın en güncel dosya adını ve SHA-256 özetini içerir.
`electives: true` olan yıllarda sınıf ve modül planları `plans`, öğretim
haftaları `teachingWeeks`, seçmeli kazanımları `electiveGoals` içindedir.
87 seçenek ve 291 ders–sınıf eşleşmesi denetlenir. Eksilen kazanımlar
yayımı durdurur. Eski yıllar arşivde tutulur.
