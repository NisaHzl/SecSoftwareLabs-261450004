# Yazılım Laboratuvarı I - Homework 3
## Mini Security Event API

### 1. Ödevin amacı

Bu ödevde küçük bir güvenlik olay API'si yaptım. `server.py` güvenlik olaylarını tutuyor ve HTTP üzerinden JSON olarak gönderiyor. `client.py` ise bu verilere GET isteği göndererek ulaşıyor. Gelen olayların sayılarını hesaplıyor, sadece `high` seviyesindekileri ekrana yazdırıyor ve CSV dosyasına kaydediyor.

Bu şekilde server, client, HTTP, JSON, endpoint, status code, timeout ve hata yönetimi konularını uygulamış oldum.

### 2. Dosyalar

```text
homework3/
├── server.py          -> API sunucusu ve 8 güvenlik olayı
├── client.py          -> API'ye bağlanıp verileri işleyen program
├── high_events.csv    -> high seviyesindeki olayların kaydı
├── README.md          -> Bu açıklama dosyası
├── tests/             -> Kontrol için yazdığım otomatik testler (ek)
│   └── test_homework3.py
└── .gitignore         -> Python'un geçici dosyalarını Git'e eklemez (ek)
```

### 3. Nasıl çalıştırılır?

Python 3 kurulu olması yeterli. Ek kütüphane kurmak gerekmiyor.

1. VS Code veya terminalde `homework3` klasörünü açıyorum.
2. İlk terminalde server'ı başlatıyorum:

   ```bash
   python server.py
   ```

3. **Server açık kalırken** ikinci terminali açıyorum ve client'ı çalıştırıyorum:

   ```bash
   python client.py
   ```

4. Sonuçlar terminalde görünüyor. `high_events.csv` dosyası da `homework3` içinde oluşturuluyor/güncelleniyor.
5. Server'ı kapatmak için ilk terminalde `Ctrl+C` kullanıyorum.

Sunucu adresi: `http://127.0.0.1:8000`

**Not:** 8000 portunu başka bir program kullanıyorsa önce o program kapatılmalıdır. CSV dosyası başarılı bir client çalıştırmasında güncellenir.

### 4. Server'daki olaylar

Server içinde 8 olay bulunuyor. Olayların hepsinde `id`, `severity`, `type` bilgileri var.

| ID | Severity | Type |
|---|---|---|
| 1 | low | port-scan |
| 2 | high | bruteforce |
| 3 | medium | failed-login |
| 4 | low | unknown-device |
| 5 | high | malware |
| 6 | medium | suspicious-traffic |
| 7 | low | unusual-request |
| 8 | high | suspicious-login |

### 5. Kullanılan endpointler

| HTTP yöntemi | Endpoint | Görevi | Status code |
|---|---|---|---|
| GET | `/api/events` | Tüm olayları JSON olarak gönderir. | 200 |
| GET | `/api/events/high` | Sadece high seviyesindeki olayları gönderir. | 200 |
| GET | `/api/summary` | Toplam ve seviyelere göre olay sayısını gönderir. | 200 |
| GET | `/api/abc` gibi tanımsız yol | JSON hata mesajı verir. | 404 |

`/api/summary` cevabı:

```json
{
  "total": 8,
  "low": 3,
  "medium": 2,
  "high": 3
}
```

Yanlış endpoint cevabı:

```json
{"error": "Endpoint not found"}
```

### 6. Client nasıl çalışıyor?

1. `urllib.request` ile `/api/events` adresine GET isteği gönderiyorum.
2. Gelen JSON verisini Python listesine çeviriyorum.
3. `for` döngüsü ile low, medium ve high sayılarını buluyorum.
4. High seviyesindeki olayları ayrı bir listeye ekliyorum.
5. `csv` kütüphanesi ile bu listeyi `high_events.csv` dosyasına kaydediyorum.

Client'taki istek için **5 saniye timeout** belirledim. HTTP hatalarını, bağlantı hatalarını, zaman aşımını ve okunamayan JSON verilerini `try / except` ile kontrol ettim.

### 7. Gerçek çalışma çıktısı

Server açıkken `python client.py` komutuyla aldığım çıktı:

```text
API baglantisi basarili.

Toplam olay: 8

Severity dagilimi:
LOW   : 3
MEDIUM: 2
HIGH  : 3

HIGH SEVERITY EVENTS
ID: 2
Type: bruteforce

ID: 5
Type: malware

ID: 8
Type: suspicious-login

High severity olaylari high_events.csv dosyasina kaydedildi.
```

Oluşan `high_events.csv` içeriği:

```csv
id,severity,type
2,high,bruteforce
5,high,malware
8,high,suspicious-login
```

### 8. Yaptığım testler

**Test 1 - Normal çalışma:** Server'ı açıp client'ı çalıştırdım. Bağlantı başarılı oldu, 8 olay geldi. LOW=3, MEDIUM=2, HIGH=3 bulundu. **Başarılı.**

**Test 2 - Yanlış endpoint:** `GET /api/abc` isteği gönderildi. Server **404** status code ve `{"error":"Endpoint not found"}` döndürdü. Client da `HTTP hatasi: 404` mesajını verdi. **Başarılı.**

**Test 3 - Server kapalı:** Server kapatıldıktan sonra client çalıştırıldı. `API sunucusuna baglanilamadi.` mesajı gösterildi; program kontrolsüz kapanmadı. **Başarılı.**

**Test 4 - High filtreleme:** `GET /api/events/high` isteğinde yalnızca ID 2, 5 ve 8 döndü. Üçü de high seviyesinde. **Başarılı.**

**Test 5 - Özet endpointi:** `GET /api/summary` için toplam 8, low 3, medium 2, high 3 sonucu geldi. **Başarılı.**

**Test 6 - CSV kontrolü:** `high_events.csv` başlıkları `id,severity,type` şeklinde ve içinde sadece 3 high olayı var. **Başarılı.**

**Test 7 - Timeout ve hatalı veri:** Otomatik testlerde zaman aşımı, hatalı JSON ve eksik alanlar denendi. Program bu durumlarda anlaşılır hata mesajı verdi. **Başarılı.**

Otomatik testleri tekrar çalıştırmak için:

```bash
python -m unittest discover -s tests -v
```

Kontrol sırasında **23 testin tamamı geçti.**

### 9. Kısa kavram açıklamaları

- **Server:** İstekleri bekleyen ve istenen veriyi gönderen uygulamadır. Bu ödevde `server.py`.
- **Client:** Server'a istek gönderen ve cevabı kullanan uygulamadır. Bu ödevde `client.py`.
- **HTTP:** Client ve server'ın haberleşmesini sağlayan iletişim kurallarıdır.
- **REST API:** Verilere belirli URL adresleri ve HTTP yöntemleriyle erişmeyi sağlayan yapıdır.
- **Endpoint:** API'deki bir işleme ulaşmak için kullanılan adrestir. Örneğin `/api/events`.
- **JSON:** Verilerin anahtar-değer şeklinde gönderilmesini sağlayan metin biçimidir.
- **Status code:** İsteğin sonucunu gösteren HTTP kodudur. `200` başarılı, `404` adres bulunamadı demektir.
- **Timeout:** Client'ın cevap gelmesi için bekleyeceği en uzun süredir. Burada 5 saniye kullandım.
- **Hata yönetimi:** Sorun olduğunda programın kontrolsüz kapanması yerine uygun mesaj göstermesidir.

### 10. GitHub'a yükleme

Bu klasörü ders repository'sinin içine `homework3` adıyla ekliyorum. Diğer ödev klasörlerinin içine koymuyorum. Git ile yüklemek için repository klasöründe:

```bash
git add homework3
git commit -m "Complete homework 3"
git push
```

**Not:** Buradaki çalışma dosyaları hazırlandı ve test edildi, ancak GitHub hesabıma otomatik yüklenmedi. Yükleme işlemini ayrıca yapmam gerekiyor.
