# Yazılım Laboratuvarı I - Homework 2
## JSON, Regex, CSV ve Veri Doğrulama

### Ödevin amacı
Bu ödevde JSONL biçimindeki güvenlik olaylarını Python ile okumayı, `FAILED` durumundaki olayları ayırmayı, IP adreslerini Regex ile kontrol etmeyi ve uygun kayıtları CSV dosyasına aktarmayı denedim.

### Dosya yapısı

```text
SecSoftwareLabs-OgrenciNo/
├── homework1/                (1. ödev için)
├── homework2/
│   ├── week03_regex_json.py   (asıl Python programı)
│   ├── failed_events.csv      (programın oluşturduğu CSV)
│   ├── README.md              (bu dosya)
│   ├── .gitignore             (geçici Python dosyalarını dışarıda tutar)
│   └── tests/
│       └── test_homework2.py  (ek kontroller)
└── datasets/
    └── events.jsonl          (girdi verisi)
```

**Önemli veri seti notu:** Hocamızın derste verdiği asıl `events.jsonl` dosyası bu ödevi hazırlarken elimde yoktu. Bu yüzden kodun çalışmasını kontrol etmek için `datasets/events.jsonl` içine **10 satırlık kendi oluşturduğum ÖRNEK veri** koydum. Bu dosya **dersin orijinal veri seti değildir**. Teslim etmeden önce bu örnek dosyayı hocanın verdiği gerçek `events.jsonl` ile değiştirmeli ve `python homework2/week03_regex_json.py` komutunu yeniden çalıştırmalıyım. Gerçek verinin olay sayıları farklı olabilir.

### Programı çalıştırma
Bilgisayarımda Python 3 bulunması yeterli. Harici kütüphane kurmak gerekmiyor.

1. ZIP'i açıp `homework2` ve `datasets` klasörlerini aynı ana klasöre koyarım.
2. Terminalde ana klasöre geçerim.
3. Aşağıdaki komutu çalıştırırım:

```bash
python homework2/week03_regex_json.py
```

İsterseniz `homework2` içine girip `python week03_regex_json.py` de çalıştırılabilir; veri yolu program dosyasına göre belirlendiği için sonuç değişmez.

Program sonuçları ekrana yazar ve `homework2/failed_events.csv` dosyasını oluşturur veya günceller.

### Kodun yaptığı işlemler
1. `events.jsonl` dosyasını satır satır açıyorum.
2. Her satırdaki JSON kaydını `json.loads()` ile Python sözlüğüne çeviriyorum.
3. Geçerli JSON nesnelerinin toplamını sayıyorum.
4. `status` değeri **tam olarak `FAILED`** olanları ayırıyorum.
5. `src_ip` için Regex kullanıyorum. Dört sayı grubu ve aralarında nokta olmasını kontrol ediyorum. Sonra sayıların 0-255 arasında olup olmadığını ayrıca kontrol ediyorum. Örneğin `MERHABA` ve `256.1.2.3` geçerli değildir.
6. Geçerli IP'li FAILED olaylarını CSV'ye yazıyorum. Alanlar: `timestamp,event_id,src_ip,user,status`.
7. Hatalı JSON satırı varsa `try/except` ile atlayıp sonraki satıra devam ediyorum.

### Kullanılan konular
- **JSONL:** Her satırda tek bir JSON kaydının bulunması.
- **`json.loads()`:** JSON metnini Python verisine dönüştürme.
- **Regex:** IP adresinin genel yazım biçimini kontrol etme. Regex tek başına `999.999.999.999` gibi değerleri elemediği için ek sayı kontrolü de var.
- **CSV:** Filtrelenmiş kayıtları sütunlar hâlinde kaydetme.
- **`try/except`:** Bozuk JSON satırının programı durdurmasını engelleme.

### Örnek çalıştırma çıktısı
Aşağıdaki sayılar yalnızca ZIP içindeki **örnek veri seti** ile yapılan gerçek çalıştırmaya aittir:

```text
Gecersiz IP atlandi (satir 5).
Gecersiz IP atlandi (satir 6).
Total events: 10
Failed events: 7
Valid IP FAILED events: 5
Invalid JSON lines: 0
CSV olusturuldu: failed_events.csv
```

Burada `Failed events: 7` tüm FAILED kayıtlarının sayısıdır. Bunların 2'sinde IP yanlış olduğu için CSV'ye sadece 5 kayıt yazılmıştır.

### Kontrol ettiğim testler

| Test | Beklenen | Sonuç |
|---|---|---|
| Normal JSONL dosyası | Dosya okunmalı ve sayım yapılmalı | Başarılı |
| `status = FAILED` | İlgili kayıtlar filtrelenmeli | Başarılı |
| `src_ip = MERHABA` | Geçersiz sayılmalı, CSV'ye yazılmamalı | Başarılı |
| `src_ip = 256.1.2.3` | Geçersiz sayılmalı, CSV'ye yazılmamalı | Başarılı |
| `THIS IS NOT JSON` | Satır atlanmalı, sonrakiler işlenmeli | Başarılı |
| `src_ip` alanı eksik | Program çökmemeli | Başarılı |
| Boş satır ve JSON dizi | Program çökmemeli | Başarılı |
| Veri dosyası bulunmuyor | Anlaşılır hata mesajı çıkmalı | Başarılı |

Hatalı JSON testi sırasında gerçek veri dosyasını bozmak yerine geçici bir test dosyası kullandım. Böylece örnek veri seti olduğu gibi kaldı.

Otomatik testleri tekrar çalıştırmak için ana klasörde:

```bash
python -m unittest discover -s homework2/tests -v
```

### GitHub'a yükleme
`homework2` klasöründeki kodu, `failed_events.csv` ve `README.md` dosyalarını repository'ye eklerim. Ayrıca programın okuyabilmesi için `datasets/events.jsonl` dosyası da **homework2 ile aynı seviyede** olmalıdır. Ancak teslimde örnek veri yerine **dersin kendi veri setini** koymak gerekir.

```bash
git add homework2 datasets/events.jsonl
git commit -m "Add homework 2 JSON regex and CSV solution"
git push
```

**Not:** Ödev 1'in `week01_setup_check.py` ve `week02_log_parser.py` dosyaları bu ZIP içinde bulunmuyor. İlk ödev ayrı hazırlanmalıdır. Kodları teslim etmeden önce satır satır inceleyip anlamak önemlidir.
