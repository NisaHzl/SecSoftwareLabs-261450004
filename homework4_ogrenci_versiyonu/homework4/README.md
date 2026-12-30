# Ödev 5 - Mini WAF ve Web Attack Detector

**Ders:** Yazılım Laboratuvarı I  
**Ad Soyad:** ................................  
**Öğrenci No:** ................................

> Not: Ödevin başlığında **Ödev 5** yazıyor ama hocanın verdiği klasör yapısı **homework4** olduğu için klasör adını `homework4` yaptım.

## 1. Projenin Amacı

Bu ödevde basit bir güvenlik kontrol programı yazdım. Program, `test_requests.json` dosyasındaki HTTP isteklerinin URL kısmını okuyor. URL'de SQL Injection, XSS veya Path Traversal örneklerinden biri varsa saldırı olarak işaretliyor.

- Saldırı yoksa **ALLOW** yazıyor.
- Saldırı varsa **BLOCK** yazıyor ve `alerts.csv` dosyasına kaydediyor.
- Eksik veya hatalı kayıt varsa programın kapanması yerine **INVALID** yazıyor.

Bu program gerçek bir sunucuya bağlı değil. Ödev için hazırlanmış, örnek URL'leri inceleyen bir Mini WAF çalışmasıdır.

## 2. Dosyaların Görevleri

```text
homework4/
├── main.py             -> JSON okuma, sonuçlar, CSV ve istatistikler
├── normalizer.py       -> URL decode, küçük harf ve boşluk düzeltme
├── detector.py         -> Saldırı tespit fonksiyonları
├── signatures.py       -> SQLi, XSS ve traversal kuralları
├── test_requests.json  -> 12 örnek HTTP isteği
├── alerts.csv          -> Engellenen istekler
├── README.md           -> Proje açıklaması
└── tests/
    └── test_waf.py     -> Otomatik testler
```

## 3. Nasıl Çalıştırılır?

Bilgisayarda **Python 3** kurulu olması yeterli. Ek paket gerekmiyor.

Terminalde `homework4` klasörüne gelip şu komutu yazdım:

```bash
python main.py
```

Testleri çalıştırmak için:

```bash
python -m unittest discover -s tests -v
```

Windows'ta `python` komutu çalışmazsa `py` kullanılabilir.

## 4. Program Nasıl Çalışıyor?

```text
HTTP Request (JSON'daki URL)
        ↓
URL Decode
        ↓
Normalization
        ↓
Signature Kontrolü
        ↓
Saldırı Türü + Severity
        ↓
ALLOW veya BLOCK
        ↓
Saldırı varsa alerts.csv
```

Örneğin `%27%20OR%201%3D1` ifadesi URL decode sonrasında `' OR 1=1` olur. Sonra tüm harfler küçültülür, fazladan boşluklar azaltılır. Böylece `OR     1=1` ve `or 1=1` benzer hale gelir. Kodlanmış bir URL de açık yazılmış bir URL gibi kontrol edilir.

Saldırı kontrolünde Python'un `re.search()` fonksiyonunu kullandım. Bir kural bulunursa o saldırının türü döndürülüyor. Bir URL'de birden fazla saldırı türü varsa kontrol sırasına göre ilk bulunan tür kullanılıyor: SQLi, XSS, Path Traversal.

## 5. Kullanılan Signature'lar

| Saldırı | Kontrol edilen örnekler | Kendi eklediğim kural |
|---|---|---|
| SQL Injection | `or 1=1`, `union select` | `drop table` |
| XSS | `<script`, `javascript:` | `onerror=` |
| Path Traversal | `../`, `..\` | URL sonunda `/..` |

Bu örnekler `signatures.py` içinde regex (düzenli ifade) olarak bulunuyor. Regex sayesinde bazı boşluk değişiklikleri de yakalanabiliyor.

### Severity seçimi

- **SQL Injection - HIGH:** Veritabanındaki verilere izinsiz erişim veya veri değiştirme gibi sonuçlar doğurabilir.
- **XSS - HIGH:** Kullanıcının tarayıcısında zararlı kod çalıştırılmasına yol açabilir.
- **Path Traversal - MEDIUM:** Normalde erişilmemesi gereken dosyalara ulaşmak için kullanılabilir. Sisteme göre etkisi daha yüksek de olabilir.
- **Normal istek - NONE:** Saldırı imzası bulunmadı.

## 6. Test Verileri ve Sonuçlar

`test_requests.json` dosyasına 12 istek ekledim. Bunların içinde 3 normal istek, 3 açık SQL Injection, 2 XSS, 2 Path Traversal, 1 ayrıca URL encoded SQL Injection ve 1 false-positive örneği var.

| Test | Girilen URL (kısaltılmış) | Programın sonucu |
|---|---|---|
| 1 - Normal | `/products?id=15` | NONE / ALLOW |
| 2 - SQLi | `/products?id=1' OR 1=1--` | SQL_INJECTION / BLOCK |
| 3 - Encoded SQLi | `/products?id=1%27%20OR%201%3D1--` | SQL_INJECTION / BLOCK |
| 4 - XSS | `/search?q=%3Cscript%3Ealert(1)...` | XSS / BLOCK |
| 5 - Path Traversal | `/download?file=../../etc/passwd` | PATH_TRAVERSAL / BLOCK |
| 6 - False Positive | `/search?q=SQL UNION SELECT tutorial` | SQL_INJECTION / BLOCK |

**Açık ve encoded SQLi karşılaştırması:**

```text
Açık   : /products?id=1' OR 1=1--
Encoded: /products?id=1%27%20OR%201%3D1--
Sonuç  : İkisinde de SQL_INJECTION / HIGH / BLOCK
```

Programın 12 istek için verdiği istatistikler:

```text
Toplam Request : 12
Allowed        : 3
Blocked        : 9
Invalid        : 0
SQL Injection  : 5
XSS            : 2
Path Traversal : 2
```

SQL Injection sayısının **5** çıkmasının nedeni: 3 açık SQLi, 1 encoded SQLi ve 1 yanlış alarm (false positive) bulunmasıdır. Program bütün işaretlenen istekleri saldırı sayıyor.

## 7. False Positive Çalışması

**Hangi request?**

`/search?q=SQL UNION SELECT tutorial`

Bu istek, bir kişinin SQL hakkında eğitim videosu veya yazısı araması olabilir. Yani gerçek bir saldırı olmak zorunda değil.

**Hangi signature yakaladı?**

`union select` kuralı yakaladı. Çünkü program URL'de bu iki kelimeyi gördüğünde saldırı olabileceğini düşünüyor.

**Bu hata nasıl azaltılabilir?**

`union select` kuralını tamamen silmek yerine, bulunduğu parametreye ve yanındaki diğer şüpheli ifadelere bakılabilir. Örneğin tek başına arama metninde geçmesi ile SQL sorgusuna eklenmeye çalışılması farklı değerlendirilebilir. Ama arama alanlarında da gerçek saldırı olabileceği için bu alanlar tamamen güvenli kabul edilmemelidir. Bu geliştirme önerisidir; bu ödevde false positive örneğini göstermek için kuralı değiştirmedim.

## 8. Hatalı Veri Yönetimi

Aşağıdaki durumları da kontrol ettim:

- `url` eksikse veya boşsa `INVALID` oluyor.
- `src_ip` veya `method` eksikse `INVALID` oluyor.
- URL sayı/liste gibi beklenmeyen tipteyse `INVALID` oluyor.
- JSON listesindeki bir eleman hatalıysa sonraki istekler kontrol edilmeye devam ediyor.
- JSON dosyası bozuksa ekrana anlaşılır bir hata mesajı yazılıyor, kontrolsüz çökme olmuyor.

Geçersiz kayıtlar **ALLOW** sayılmıyor ve saldırı CSV'sine eklenmiyor. Sadece saldırı olarak tespit edilen istekler `alerts.csv` dosyasına yazılıyor.

## 9. Git ve GitHub

Projeyi geliştirirken dosyaları aşama aşama kaydetmek için örnek commit mesajları:

```bash
git add homework4/normalizer.py
git commit -m "Add URL normalization"

git add homework4/signatures.py
git commit -m "Add attack signatures"

git add homework4/detector.py
git commit -m "Add attack detection"

git add homework4/main.py homework4/test_requests.json
git commit -m "Add main program and test requests"

git add homework4/README.md homework4/tests homework4/alerts.csv
git commit -m "Add tests and README"

git push
```

Bu komutlar ders repository'sinin ana klasöründeyken kullanılabilir. Kendi çalışma sürecinde yapılan değişikliklerin uygun aşamalarda commit edilmesi gerekir.

## 10. Kısa Değerlendirme

Bu ödevde URL decode, metin normalizasyonu, regex ile arama, JSON dosyası okuma ve CSV dosyası oluşturma işlemlerini kullandım. Program örnek saldırıları tespit edebiliyor. Fakat sadece belirlenen kelimelere ve kurallara baktığı için bazen normal bir isteği de saldırı sanabiliyor. Bu nedenle basit imza kontrolünün tek başına yeterli olmadığını gördüm.
