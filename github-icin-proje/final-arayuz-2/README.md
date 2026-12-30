# Arayüz

`final-project`'in nasıl çalıştığını adım adım gösteren sayfa. "Modeli eğit"e basınca altı dosya sırayla çalışır, her adımda dosyaya ne girdiği, dosyanın ne yaptığı ve ne çıktığı görünür. Bir adımdan çıkan sonraki adıma girer. Eğitim bitince bir bağlantı denenir, sonuç NORMAL ya da SALDIRI çıkar.

Öne çıkanlar:

- Görünüş. IDS'ler rafa takılan siyah bir kutu olarak satılır, sayfa o kutunun ön paneline benziyor. Işıklı sınıf için açık tema da var.
- Bir kod satırı çalışırken o satırın yaptığı parça da yanıyor. İş bittikten sonra satırın üstüne gelince yeniden yanar.
- Alttaki "Kayıt" bölümü hangi dosyanın ne yaptığını ve kaç saniye sürdüğünü yazıyor.
- "Dene" ekranında modelin verdiği olasılık bir cetvelin üstünde görünüyor: %30'a kadar NORMAL, %50'den sonra SALDIRI, arada kurallara bakılıyor.

Sayılar hazır yazılmış değil, dosyalar o anda gerçekten çalışıyor. `final-project`'te hiçbir şey değişmiyor.

## Açmak için

**Windows:** `baslat.bat` dosyasına çift tıkla. İlk açılışta paketleri kurar, birkaç dakika sürebilir. Sonra internet gerekmez.

**Mac / Linux:** `final-arayuz-2` klasöründe:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r ../final-project/requirements.txt
.venv/bin/python sunucu.py
```

Sayfa `http://127.0.0.1:5004` adresinde kendiliğinden açılır. `final-project/data` klasöründe iki CSV dosyası olmalı ([nasıl konur](../final-project/README.md#kurulum)).

## Altı adım

| Adım | Dosya | Giren | Çıkan |
|---|---|---|---|
| 1. Oku | `data_loader.py` | CSV dosyası | Tablo: bilgiler (X) ve gerçek etiketler (y) |
| 2. Kural uygula | `rules.py` | Tablo | Her satır için kuralların kararı |
| 3. Hazırla | `preprocessing.py` | Tablo | Aynı tablo, ama hepsi sayı |
| 4. Eğit | `train_models.py` | Sayılar ve gerçek etiketler | Üç model, en iyisi Random Forest |
| 5. Birleştir | `hybrid.py` | Random Forest ve kurallar | Hibrit sistem |
| 6. Test et | `evaluate.py` | Hibrit sistem ve test dosyası | Kaç saldırı yakaladı, kaç yanlış alarm verdi |

Sonra **Dene** (`api.py`): tek bir bağlantı girer, NORMAL ya da SALDIRI çıkar.

## Sunarken

- → sonraki ekran, ← önceki ekran. Sunum kumandası da çalışır.
- "Dosya ağacı" ekranında projenin bütün dosyaları var. Numaralı bir dosyaya basınca onun adımı açılır.
- Sağ üstteki "Açıklamalar", o ekrandaki iki konunun açıklamasını ve terimleri açar.
- Projektörde siyah zemin iyi görünmezse sağ üstten "Açık tema"ya bas.
- Altı adım yaklaşık yarım dakika sürüyor. En uzunu Eğit: Random Forest 7-8 saniyede eğitiliyor.
- "Normal" seçilince bazen SALDIRI çıkar. Bu arayüzün hatası değil: sistem normal bağlantıların üçte birine yanlış alarm veriyor. Ekranda gerçek etiket de yazıyor.
- Sayılar `final-project/README.md`'dekilerden çok az farklı olabilir. O tablo başka bir bilgisayarda üretildi.

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `sunucu.py` | Sayfayı açar, isteklerini karşılar |
| `adimlar.py` | Her adım için `final-project`'teki gerçek fonksiyonu çağırır |
| `metinler.py` | Dosya ağacı, dosyaların açıklamaları, kod satırları, açıklamalar ve terimler |
| `sayfa/` | Tarayıcıda açılan sayfa |
| `testler/` | Ekrandaki sayılar projeyle aynı mı, gösterilen kod satırları gerçekten var mı, ağaç klasörün aynısı mı |

Testler: `.venv\Scripts\python -m pytest testler` (Mac'te `.venv/bin/python -m pytest testler`).

Yazı tipleri [Saira](https://github.com/Omnibus-Type/Saira) ve [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), lisansları `sayfa/yazi/` içinde.
