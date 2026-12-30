# Hibrit Network Intrusion Detection System

Yazılım Laboratuvarı I, Final Projesi 5

Etiketli ağ trafiği kayıtlarını NORMAL ya da ATTACK olarak sınıflandıran bir IDS. Elle yazılmış iki kuralı üç makine öğrenmesi modeliyle (Logistic Regression, Decision Tree, Random Forest) karşılaştırır, en iyi modeli kurallarla birleştirip hybrid bir karar üretir ve sonucu REST API üzerinden sunar.

| Yaklaşım (82.332 test kaydı) | Accuracy | Precision | Recall | F1 | FPR | Not |
|---|---|---|---|---|---|---|
| Rule-Based | 0.7837 | 0.7211 | 0.9902 | 0.8345 | 0.4694 | Baseline |
| Logistic Regression | 0.7882 | 0.7397 | 0.9494 | 0.8316 | 0.4093 | |
| Decision Tree | 0.8631 | 0.8280 | 0.9483 | 0.8841 | 0.2413 | `max_depth = 20` |
| **Random Forest** | **0.8675** | 0.8235 | 0.9664 | **0.8893** | 0.2537 | Validation'da seçilen model |
| Hybrid | 0.8415 | 0.7835 | 0.9840 | 0.8724 | 0.3332 | Random Forest + kurallar |

## Kurulum

Python 3.11 ya da üstü önerilir (Python 3.13 ile geliştirildi).

```bash
git clone https://github.com/beraxw/SecSoftwareLabs-231450001.git
cd SecSoftwareLabs-231450001/final-project

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
```

Veri seti büyük olduğu için repoda yok. İki CSV dosyasını `final-project/data/` klasörüne koyun:

- `UNSW_NB15_training-set.csv`
- `UNSW_NB15_testing-set.csv`

Kaynak için [Veri Seti](#veri-seti) bölümüne bakın.

## Çalıştırma

Komutlar `final-project` klasöründe, bu sırayla çalıştırılır:

| Sıra | Komut | Ne yapar |
|---|---|---|
| 1 | `python3 src/explore_data.py` | Veri setini tanıtır: boyut, tipler, eksik değerler, sınıf dağılımı |
| 2 | `python3 src/explore_features.py` | Normal ve saldırı trafiğini karşılaştırır |
| 3 | `python3 src/rules.py` | İki kuralın train verisindeki davranışı |
| 4 | `python3 src/preprocessing.py` | Scaling ve encoding'i adım adım gösterir |
| 5 | **`python3 src/train_models.py`** | Üç modeli eğitir, validation'da en iyisini seçer, kaydeder (yaklaşık 10 saniye) |
| 6 | `python3 src/overfitting_check.py` | Train / validation farkı ve `max_depth` denemesi |
| 7 | `python3 src/hybrid.py` | Hybrid kararın eşiğinin nasıl seçildiği |
| 8 | **`python3 src/evaluate.py`** | Beş yaklaşımı test verisinde ölçer, sonucu kaydeder |
| 9 | `python3 src/explain.py` | Feature importance ve tekil tahmin açıklaması |
| 10 | `python3 src/error_analysis.py` | Her model için yanlış sınıflandırılmış kayıtlar |
| 11 | **`python3 -m pytest tests -v`** | Testler ve test raporu |
| 12 | **`python3 src/api.py`** | API'yi `http://127.0.0.1:5001` adresinde açar |

Sadece API'yi çalıştırmak için 5, 8 ve 12 yeterlidir. Eğitilmiş model dosyaları repoda tutulmaz, 5. adım onları yeniden üretir.

### API kullanımı

API açıkken ikinci bir terminalde:

```bash
curl -X POST http://127.0.0.1:5001/api/predict \
  -H "Content-Type: application/json" \
  -d @docs/ornek_istekler/kararsiz_attack.json

curl http://127.0.0.1:5001/api/model-stats
```

İstek:

```json
{
  "features": {
    "dur": 0.409782, "sbytes": 852, "dbytes": 1336, "smean": 85, "sttl": 62,
    "ct_srv_dst": 2, "ct_srv_src": 2, "state": "FIN", "service": "http", "spkts": 10
  }
}
```

Cevap:

```json
{
  "rule_prediction": "ATTACK",
  "ml_prediction": "NORMAL",
  "ml_probability": 0.48,
  "hybrid_decision": "ATTACK",
  "reason": "ML modeli NORMAL dedi ama emin değil (olasılık 0.48) ve R2 (alışılmadık TTL) tetiklendi; şüpheli bulundu."
}
```

`docs/ornek_istekler` içindeki hazır istekler (ilk dördü test verisinden alınmış gerçek kayıtlardır):

| Dosya | Gerçek sınıf | Kural | Model | Hybrid |
|---|---|---|---|---|
| `normal.json` | NORMAL | NORMAL | NORMAL (0.00) | NORMAL |
| `attack.json` | ATTACK | ATTACK (R1) | ATTACK (1.00) | ATTACK |
| `kararsiz_attack.json` | ATTACK | ATTACK (R2) | NORMAL (0.48) | ATTACK |
| `kural_var_normal.json` | NORMAL | ATTACK (R1) | NORMAL (0.14) | NORMAL |
| `eksik_alan.json` | | | | 400: eksik alanlar |
| `hatali_tip.json` | | | | 400: sayı yerine yazı |

Hatalı girdide API `{"error": "..."}` ve uygun HTTP kodunu döndürür: eksik alan, yanlış tip, aralık dışı sayı, tanınmayan `state` / `service` değeri ve bozuk JSON için 400; çok büyük istek için 413. Beklenmeyen hatalarda (500) ayrıntı cevaba yazılmaz.

## Mimari

```text
data/*.csv ──> data_loader.py ──> preprocessing.py ──> train_models.py ──> output/*.joblib
                    │              (features.py)      (LR, DT, RF; seçim)        │
                    v                                                            v
                rules.py ────────────────────────────────────────────────> hybrid.py
              (R1, R2)                                                           │
                                      ┌──────────────────┬───────────────────────┤
                                      v                  v                       v
                                 evaluate.py     explain.py,              api.py
                                (metrics.py)     error_analysis.py   (input_validation.py)
```

```text
final-project/
├── src/      kaynak kod (her dosyanın başında ne işe yaradığı yazar)
├── data/     CSV dosyaları (repoda yok)
├── tests/    pytest testleri
├── output/   eğitilmiş modeller (repoda yok), sonuç dosyaları, test raporu
└── docs/     örnek API istekleri
```

- **Preprocessing ve model tek pakettedir** (scikit-learn `Pipeline`). Kaydedilen dosyada scaler, encoder ve model birlikte bulunur; API aynı dönüşümü yeniden öğrenmeden uygular.
- **Karar mantığı tek yerdedir.** Test değerlendirmesi de API de `hybrid.py` içindeki `hybrid_decision` fonksiyonunu kullanır.

## Veri Seti

[UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) veri setinin hazır training ve testing bölümleri kullanıldı. Resmî sayfa geliştirme sırasında yıl sonu kapanışındaydı, bu yüzden dosyalar dersin 4. hafta materyallerinden alındı; kayıt sayıları proje dokümanındakilerle aynıdır.

| | Kayıt | NORMAL | ATTACK |
|---|---|---|---|
| Training | 175.341 | 56.000 (%31,9) | 119.341 (%68,1) |
| Testing | 82.332 | 37.000 (%44,9) | 45.332 (%55,1) |

**Verinin kullanımı**

- Training verisi tabakalı (stratified) olarak ikiye bölündü: 140.272 kayıt train parçası, 35.069 kayıt validation parçası.
- Modeller sadece train parçasıyla eğitildi. Model seçimi, `max_depth` ve hybrid eşiği validation parçasıyla belirlendi.
- Kuralların eşikleri ve feature seçimi training verisine bakılarak yapıldı.
- Testing verisi hiçbir seçimde kullanılmadı, sadece sonuçları raporlamak için kullanıldı. Test sonuçları görüldükten sonra hiçbir ayar değiştirilmedi.

**Data leakage önlemi:** `label`, `attack_cat` ve `id` kolonları `data_loader.py` içinde girdiden çıkarılır. Scaler ve encoder sadece train parçasından öğrenir (`fit`), diğer veriler yalnızca dönüştürülür (`transform`).

**Veri temizleme:** 45 kolonda eksik değer, sayısal kolonlarda negatif değer yok; bu yüzden hiçbir kayıt silinmedi ya da doldurulmadı. `service` kolonundaki `-` değeri "servis tanınmadı" anlamına gelir (94.168 train kaydı) ve ayrı bir kategori olarak bırakıldı. Training verisinde `id` dışında birebir aynı 67.601 tekrar satırı (%38,6) var; silinmediler, etkileri [Bilinen Sınırlılıklar](#bilinen-sınırlılıklar) bölümünde açıklandı.

## Seçilen Özellikler ve Gerekçeleri

Üç model de aynı 9 feature'ı kullanır. Seçim, Random Forest'ın validation başarısına bakılarak yapıldı: 42 kolonun tamamıyla accuracy 0.9595, bu 9 kolonla 0.9594. Yani geri kalan 33 kolon bu modele ölçülebilir bir şey katmıyor.

| Feature | Anlamı | Saldırı tespitine olası katkısı (training verisinden) |
|---|---|---|
| `dur` | Bağlantı süresi (sn) | Saldırılar çok kısa: median 0,000009 sn, normalde 0,039 sn |
| `sbytes` | Kaynaktan giden bayt | Saldırı araçları küçük ve sabit boyutlu veri yollar: median 200, normalde 1.470 |
| `dbytes` | Hedeften dönen bayt | Saldırıların %65'inde cevap yok, normalde %12 |
| `smean` | Kaynak paketlerin ortalama boyutu | Araçlar hep aynı boyda paket yollar |
| `sttl` | Kaynak TTL değeri | 31 olan kayıtların hepsi normal; saldırıların %99,7'sinde 62 ya da üstü |
| `ct_srv_dst` | Son 100 bağlantıda aynı servis ve aynı hedef sayısı | Yüksekse bir sunucuya yüklenme var |
| `ct_srv_src` | Son 100 bağlantıda aynı servis ve aynı kaynak sayısı | Yüksekse bir makine sürekli deniyor |
| `state` | Bağlantının durumu | `INT` kayıtların %93'ü, `CON` kayıtların %8'i saldırı |
| `service` | Servis (http, dns, ...) | Diğer sayılara bağlam verir |

Sayısal 7 feature `StandardScaler` ile ölçeklenir, `state` ve `service` One-Hot Encoding ile 0/1 kolonlarına çevrilir. Sonuçta modele 27 kolon girer.

## Rule-Based Kurallar ve Eşikler

Kurallardan biri tutarsa ATTACK, hiçbiri tutmazsa NORMAL kararı verilir. Eşikler sadece training verisinden belirlendi.

| | R1: Cevapsız bağlantı | R2: Alışılmadık TTL ile tamamlanmış bağlantı |
|---|---|---|
| **Feature'lar** | `dbytes`, `spkts` | `sttl`, `state` |
| **ATTACK koşulu** | `dbytes == 0` ve `spkts >= 2` | `sttl >= 62` ve `state == "FIN"` |
| **Neden saldırı olabilir** | Tarama ve flood saldırılarında saldırgan paket yollar, cevap almaz ya da beklemez | Bağlantı düzgün kapanmış ama ağdaki sıradan cihazlardan farklı bir makineden geliyor |
| **Eşiğin gerekçesi** | Saldırıların %65'inde cevap yok. Tek paketlik cevapsız bağlantıların çoğu normal olduğu için en az 2 paket aranıyor | `sttl` 31 olan kayıtların hepsi normal, saldırıların %99,7'si 62 ya da üstünde. Cevapsız bağlantılara R1 baktığı için R2 sadece `FIN` durumuna bakıyor |
| **Tuttuğu training kaydı** | 81.344 (%95'i saldırı) | 49.356 (%82'si saldırı) |

`spkts` modelin feature'ları arasında yoktur, sadece R1 kullanır. API bu yüzden 9 feature'a ek olarak `spkts` alanını da ister.

## Sonuçlar

### Model seçimi (validation)

| Yaklaşım (35.069 kayıt) | Accuracy | Precision | Recall | F1 | FPR | Kaçan saldırı (FN) | Yanlış alarm (FP) |
|---|---|---|---|---|---|---|---|
| Rule-Based | 0.9210 | 0.9047 | 0.9880 | 0.9445 | 0.2217 | 287 | 2.483 |
| Logistic Regression | 0.9166 | 0.9117 | 0.9716 | 0.9407 | 0.2005 | 679 | 2.246 |
| Decision Tree | 0.9517 | 0.9646 | 0.9644 | 0.9645 | 0.0754 | 849 | 844 |
| **Random Forest** | 0.9594 | 0.9649 | 0.9757 | **0.9703** | 0.0755 | 579 | 846 |

**Seçilen model Random Forest.** Seçim ölçütü F1; recall ve FPR değerlerine de ayrıca bakıldı. Güvenlik açısından gerekçe: Decision Tree ile neredeyse aynı sayıda yanlış alarm üretirken (846 ve 844) 270 saldırıyı daha az kaçırıyor.

Accuracy tek başına yeterli değil: training verisinin %68'i saldırı olduğu için her kayda "saldırı" diyen bir sistem bile 0.68 accuracy alır.

### Test sonuçları ve confusion matrix

ATTACK pozitif sınıftır.

| Yaklaşım | TP | FP | FN | TN |
|---|---|---|---|---|
| Rule-Based | 44.890 | 17.366 | 442 | 19.634 |
| Logistic Regression | 43.040 | 15.143 | 2.292 | 21.857 |
| Decision Tree | 42.987 | 8.927 | 2.345 | 28.073 |
| Random Forest | 43.811 | 9.388 | 1.521 | 27.612 |
| Hybrid | 44.606 | 12.327 | 726 | 24.673 |

- **False positive (yanlış alarm):** normal trafiğe saldırı denmesi. Çok olursa güvenlik ekibi boş alarmlarla uğraşır ve gerçek alarmları gözden kaçırır.
- **False negative (kaçan saldırı):** saldırıya normal denmesi. Saldırı fark edilmeden geçer.
- **Kurallar ve en iyi model:** Kurallar daha az saldırı kaçırıyor (442'ye karşı 1.521), ama normal trafiğin %47'sine alarm veriyor. Random Forest yanlış alarmı neredeyse yarıya indiriyor.

**Test skorları neden validation'dan düşük?** Test verisindeki normal trafik saldırıya daha çok benziyor. TTL değeri 31 olan normal kayıtların oranı training'de %70,5, testing'de %45,1; saldırıların tipik değeri olan 254 ise training'deki normal kayıtların %20,1'inde, testing'dekilerin %40,7'sinde görülüyor. Hiçbir şey öğrenmeyen iki kuralın accuracy değeri de aynı şekilde düşüyor (0.92'den 0.78'e). Bu yüzden düşüşün ana sebebinin model değil, iki veri bölümü arasındaki fark olduğunu düşünüyoruz.

### Overfitting kontrolü

| Model | Train accuracy | Validation accuracy | Fark |
|---|---|---|---|
| Logistic Regression | 0.9160 | 0.9166 | -0.0006 |
| Decision Tree (`max_depth = 20`) | 0.9772 | 0.9517 | 0.0255 |
| Decision Tree (sınırsız, 43 seviye) | 0.9963 | 0.9507 | 0.0456 |
| Random Forest | 0.9963 | 0.9594 | 0.0369 |

Sınırsız Decision Tree train parçasını neredeyse ezberliyor ama validation'da daha iyi değil. Denenen 8 derinlik içinde validation F1'i en yüksek olan 20 seçildi. Random Forest'ta da belirgin bir fark var; yine de seçildi, çünkü validation başarısı en yüksek model o.

### Feature importance (Random Forest)

| Feature | Importance | Yorum |
|---|---|---|
| `sttl` | 0.304 | Bu ağda saldırı trafiği farklı TTL değerleriyle geliyor |
| `dur` | 0.169 | Otomatik araçların bağlantıları çok kısa |
| `sbytes` | 0.106 | Saldırı araçlarının sabit boyutlu paketleri |
| `dbytes` | 0.105 | Cevap dönmeyen bağlantılar |
| `state` | 0.092 | Yarım kalan bağlantılar (`INT`) çoğunlukla saldırı |

Kalan dört feature: `ct_srv_dst` 0.073, `smean` 0.070, `ct_srv_src` 0.057, `service` 0.025.

Importance neden-sonuç göstermez; sadece modelin bu veride hangi kolondan yararlandığını söyler. `sttl` saldırının bir özelliği değil, paketin geldiği makinenin ve yolun özelliğidir.

### Tekil tahmin açıklaması (Decision Tree karar yolu)

Örnekler elle seçilmedi, testing verisindeki ilk ATTACK ve ilk NORMAL kaydı alındı. Yolun tamamını `python3 src/explain.py` yazdırır.

- **ATTACK kaydı (sıra 243), tahmin ATTACK (1.000), doğru.** 16 soru soruldu. Belirleyici olanlar: `sttl = 254 > 61`, `sbytes = 1280 > 201`, `dbytes = 0`, `dur = 0.92 > 0.70`. Kaydın düştüğü yaprakta train parçasından 864 kayıt var ve hepsi saldırı.
- **NORMAL kaydı (sıra 0), tahmin ATTACK (0.839), yanlış.** 20 soru soruldu: `sttl = 254`, `dbytes = 0`, `dur = 0.000011`. Kayıt normal olduğu halde her yönüyle tipik saldırıya benziyor; düştüğü yapraktaki 31 kaydın %83,9'u saldırı.

### Yanlış sınıflandırılan kayıtlar

| Model | Kayıt | Hata | Kararda etkili olabilecek feature'lar |
|---|---|---|---|
| Üçü de | 0 | FP | `sttl` 254, cevap yok, süre çok kısa, `state` INT: tipik saldırı görünümü |
| Logistic Regression | 258 (Exploits) | FN, olasılık 0.056 | `sttl` 62, `state` FIN, cevap dönmüş: normal bağlantıya benziyor |
| Decision Tree | 252 (Exploits) | FN, olasılık 0.000 | Tipik saldırıya benzediği halde tek bir normal train kaydının bulunduğu yaprağa düşmüş; overfitting'in somut örneği |
| Random Forest | 254 (Exploits) | FN, olasılık 0.480 | `sttl` 62, http, cevap dönmüş: model kararsız kalmış. Hybrid bu kaydı R2 sayesinde yakalıyor |

Random Forest'ın testte kaçırdığı 1.521 saldırının 1.335'i Fuzzers türünde. `attack_cat` yalnızca bu incelemede, tahmin yapıldıktan sonra kullanılır.

### Hybrid karar

| Durum | Karar |
|---|---|
| Model ATTACK diyor (olasılık > 0.5) | ATTACK |
| Model NORMAL diyor ama emin değil (0.3 – 0.5) ve bir kural tetiklendi | ATTACK |
| Model NORMAL olduğundan emin (< 0.3), kural tetiklendi | NORMAL |
| Model NORMAL diyor, kural tetiklenmedi | NORMAL |

**Neden bu yöntem?** Dokümandaki örnek politika ("biri ATTACK derse ATTACK") validation'da kaçan saldırıyı 579'dan 1'e indiriyor ama yanlış alarmı 846'dan 2.484'e çıkarıyor. Bu yüzden kurallara sadece modelin kararsız kaldığı bölgede söz verdik.

**0.3 eşiği nereden geldi?** Bir saldırıyı kaçırmayı iki yanlış alarm kadar kötü kabul ettik ve validation'da eşiği adım adım düşürdük. Fazladan yakalanan her saldırının bedeli 0.4'e inerken 0,99, 0.3'e inerken 1,42, 0.2'ye inerken 2,90 yanlış alarm. 2'nin altında kalan son adım 0.3.

**Testteki etkisi (Random Forest'a göre):** kaçan saldırı 1.521'den 726'ya iniyor, yanlış alarm 9.388'den 12.327'ye çıkıyor. Yakalanan her ek saldırının bedeli 3,7 yanlış alarm; validation'da bu oran 1,2 idi. Hybrid accuracy ve F1'de Random Forest'ın altında kalıyor. Bu, daha az saldırı kaçırmak için daha çok yanlış alarmı kabul eden bilinçli bir tercihtir.

## Testler

```bash
python3 -m pytest tests -v
```

Proje dokümanındaki 10 minimum senaryonun hepsi test ediliyor. Beklenen ve gerçekleşen değerler her çalıştırmada otomatik yazılır: [output/test_report.md](output/test_report.md).

| Senaryo | Test dosyası |
|---|---|
| 1. Veri okuma ve etiketler, 2. Preprocessing, 3. Data leakage kontrolü | `tests/test_data_and_preprocessing.py` |
| 4. Kurallar, 5. Aynı test verisinde değerlendirme, 6. Hybrid karar, 7. FP / FN incelemesi, 8. Model kaydetme ve yükleme | `tests/test_detection.py` |
| 9. API'nin kontrollü hataları, 10. API'nin geçerli cevabı | `tests/test_api.py` |

Testler için veri dosyaları ve eğitilmiş modeller gerekir (önce 5. ve 8. adımlar).

## Bilinen Sınırlılıklar

- **Laboratuvar verisi.** UNSW-NB15 kontrollü bir ortamda üretildi. En önemli feature olan `sttl` ve R2 kuralı büyük ölçüde bu ortamın TTL değerlerine dayanıyor. Sistem bu ağdaki saldırı trafiğini ayırmayı öğrendi; başka bir ağda aynı başarı beklenmemeli. Validation'da sadece `sttl >= 62` koşulu bile 0.922 accuracy alıyor.
- **Yanlış alarm oranı yüksek.** Test verisinde Random Forest normal trafiğin %25'ine, hybrid %33'üne alarm veriyor. Gerçek bir ağda trafiğin çoğu normal olduğu için bu, kullanılamayacak kadar çok alarm demek.
- **Tekrar eden kayıtlar.** Validation kayıtlarının yaklaşık yarısının 9 feature'ı aynı olan bir kopyası train parçasında da var. Validation skorları bu yüzden iyimser.
- **Kurallar hybrid'e doğruluk katmıyor.** Modelin eşiğini kurallar olmadan 0.3'e indirmek, validation'daki 35.069 kaydın 2'si dışında aynı kararı veriyor. Kuralların katkısı açıklama: modele ek olarak verilen her alarmda hangi kuralın tetiklendiği yazıyor.
- **Tanınmayan kategoriler.** API, modelin eğitimde görmediği `state` ve `service` değerlerini reddeder. Test verisinde böyle 5 kayıt var (`ACC`, `CLO`); toplu değerlendirmede encoder bunları yok sayar.
- **Sadece binary sınıflandırma.** Saldırının türü tahmin edilmiyor.
- **API geliştirme amaçlı.** Flask'ın geliştirme sunucusuyla, sadece yerel bilgisayarda çalışır; kimlik doğrulama yok.

## Görev Dağılımı

Bera ([@beraxw](https://github.com/beraxw)) ve Emre ([@emo-123](https://github.com/emo-123)) projeyi iş bölümü yapmadan, tek bilgisayardan birlikte yürüttü. Commit'ler bu yüzden tek hesaptan görünür.

## Yapay Zekâ Kullanımı

Projede Claude Code (Anthropic) yoğun olarak kullanıldı.

**Hangi işlerde kullanıldı**

- Kodun, açıklama satırlarının, testlerin ve bu README'nin yazılması
- Feature seçimi, kural eşikleri ve hybrid karar için seçeneklerin denenmesi ve karşılaştırılması
- Yazılan kodun hata ve data leakage açısından incelenmesi

Geliştirme adım adım yürütüldü: her adımda dosyanın ne yaptığı ve çıktının ne anlama geldiği ekibe açıklandı, anlaşılmayan yerler soruldu.

**Çıktı nasıl doğrulandı**

- Her dosya yazıldıktan sonra çalıştırıldı ve çıktısı kontrol edildi.
- Sonuç dosyalarındaki bütün metric'ler, projenin kodundan bağımsız yazılmış bir hesapla yeniden üretildi ve aynı çıktı.
- Proje iki kez sıfırdan çalıştırıldı, aynı sonuç dosyaları elde edildi.
- `label`, `attack_cat` ve `id` kolonları değiştirilip yeniden tahmin alındı; tahminlerin değişmediği görüldü.
- 10 senaryoyu kapsayan otomatik testler yazıldı. Testlerin gerçekten hata yakaladığını görmek için kod bilerek bozuldu (örneğin bir kuralın eşiği değiştirildi) ve testlerin başarısız olduğu doğrulandı.
- Bu kontroller de yapay zekâ yardımıyla yapıldı ve gerçek hatalar buldu. Örneğin karar yolu açıklaması, değer tam eşiğe denk geldiğinde büyük/küçük işaretini ters yazabiliyordu; düzeltildi.
