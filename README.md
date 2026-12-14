# DersTakip · MEB çerçeve planları

Kaynaklar: [Temel eğitim](https://tymm.meb.gov.tr/taslak-cerceve-planlari/temel-egitim),
[Ortaöğretim](https://tymm.meb.gov.tr/taslak-cerceve-planlari/ortaogretim),
[Din Öğretimi](https://dogm.meb.gov.tr/www/cerceve-yillik-planlar/icerik/2257).
Bu, resmî bir MEB servisi değildir.

GitHub Actions ağustos–ekim arasında her gün, diğer aylarda pazartesi günleri
kontrol eder. İki kademenin eğitim yılı aynı olmalıdır. Haftalar Excel satırlarındaki
tarihlerin ortak dağılımından, tam gün tatiller Türkiye tatil takviminden alınır.
Eksik ders veya tanınmayan şablon kontrolü başarısız olursa önceki paket korunur.
Hata ayrıntıları ve elle yeniden çalıştırma: Actions → MEB planlarını güncelle.

Windows, Node 22 ve Python 3.12 ile yerelde:

```sh
python -m pip install openpyxl==3.1.5 xlrd==2.0.2 holidays==0.110
node tools/fetch-plans.mjs downloads
python tools/plans.py downloads data
```

`data/index.json` her yılın en güncel dosya adını ve SHA-256 özetini içerir.
Eski yıllar arşivde tutulur. Uygulama yalnızca bu dizinden veri okur.
