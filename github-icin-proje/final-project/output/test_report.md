# Test Raporu

Bu dosyayı `python3 -m pytest tests` komutu otomatik üretir.
Senaryo numaraları proje dokümanındaki "Minimum Teknik Test Senaryoları" sırasındadır.

Toplam 63 kontrol, 63 başarılı, 0 başarısız.

| Senaryo | Kontrol | Beklenen | Gerçekleşen | Sonuç |
|---|---|---|---|---|
| 1 | Train kayıt sayısı | 175341 | 175341 | Geçti |
| 1 | Test kayıt sayısı | 82332 | 82332 | Geçti |
| 1 | Etiket değerleri | [0, 1] | [0, 1] | Geçti |
| 1 | label = 0 olan kayıtların türü | ['Normal'] | ['Normal'] | Geçti |
| 1 | X ve y aynı sayıda satır | 175341 | 175341 | Geçti |
| 2 | Preprocessing sonrası kolon sayısı | 27 | 27 | Geçti |
| 2 | Preprocessing sonrası boş ya da sonsuz değer | 0 | 0 | Geçti |
| 2 | Bozuk veri (5 satırda negatif bayt) | Sayısal feature'larda 5 negatif değer var. | Sayısal feature'larda 5 negatif değer var. | Geçti |
| 3 | X içindeki yasak kolonlar | [] | [] | Geçti |
| 3 | logistic_regression modeline giren kolonlar | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | Geçti |
| 3 | decision_tree modeline giren kolonlar | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | Geçti |
| 3 | random_forest modeline giren kolonlar | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | dur, sbytes, dbytes, smean, sttl, ct_srv_dst, ct_srv_src, state, service | Geçti |
| 4 | Cevapsız bağlantı, 10 paket (R1) | ATTACK | ATTACK | Geçti |
| 4 | Tamamlanmış bağlantı, TTL 254 (R2) | ATTACK | ATTACK | Geçti |
| 4 | Sıradan bağlantı, TTL 31 | NORMAL | NORMAL | Geçti |
| 4 | Tek paketlik cevapsız bağlantı (R1 sınırı) | NORMAL | NORMAL | Geçti |
| 4 | TTL 61, eşiğin hemen altı (R2 sınırı) | NORMAL | NORMAL | Geçti |
| 4 | TTL 62, tam eşikte (R2 sınırı) | ATTACK | ATTACK | Geçti |
| 5 | Elle sayılan örnek (TP, FP, FN, TN, accuracy, precision, recall, FPR) | [3, 2, 1, 4, 0.7, 0.6, 0.75, 0.3333] | [3, 2, 1, 4, 0.7, 0.6, 0.75, 0.3333] | Geçti |
| 5 | rule_based: değerlendirilen kayıt sayısı | 82332 | 82332 | Geçti |
| 5 | rule_based: kayıtlı F1 ile yeniden hesaplanan F1 | 0.8345 | 0.8345 | Geçti |
| 5 | logistic_regression: değerlendirilen kayıt sayısı | 82332 | 82332 | Geçti |
| 5 | logistic_regression: kayıtlı F1 ile yeniden hesaplanan F1 | 0.8316 | 0.8316 | Geçti |
| 5 | decision_tree: değerlendirilen kayıt sayısı | 82332 | 82332 | Geçti |
| 5 | decision_tree: kayıtlı F1 ile yeniden hesaplanan F1 | 0.8841 | 0.8841 | Geçti |
| 5 | random_forest: değerlendirilen kayıt sayısı | 82332 | 82332 | Geçti |
| 5 | random_forest: kayıtlı F1 ile yeniden hesaplanan F1 | 0.8893 | 0.8893 | Geçti |
| 5 | hybrid: değerlendirilen kayıt sayısı | 82332 | 82332 | Geçti |
| 5 | hybrid: kayıtlı F1 ile yeniden hesaplanan F1 | 0.8724 | 0.8724 | Geçti |
| 6 | Kural ATTACK, model olasılığı 0.9 | ATTACK | ATTACK | Geçti |
| 6 | Kural NORMAL, model olasılığı 0.9 | ATTACK | ATTACK | Geçti |
| 6 | Kural ATTACK, model olasılığı 0.4 | ATTACK | ATTACK | Geçti |
| 6 | Kural ATTACK, model olasılığı 0.3 | ATTACK | ATTACK | Geçti |
| 6 | Kural ATTACK, model olasılığı 0.29 | NORMAL | NORMAL | Geçti |
| 6 | Kural NORMAL, model olasılığı 0.4 | NORMAL | NORMAL | Geçti |
| 6 | Kural NORMAL, model olasılığı 0.05 | NORMAL | NORMAL | Geçti |
| 7 | İlk false positive (test sırası 0) | gerçek NORMAL, tahmin ATTACK | gerçek NORMAL, tahmin ATTACK | Geçti |
| 7 | İlk false negative (test sırası 252) | gerçek ATTACK, tahmin NORMAL | gerçek ATTACK, tahmin NORMAL | Geçti |
| 7 | Türlere göre kaçan saldırıların toplamı | 2345 | 2345 | Geçti |
| 8 | Kaydedip yükleyince değişen tahmin sayısı | 0 | 0 | Geçti |
| 8 | logistic_regression dosyadan yüklenip 100 kayıt tahmin ediyor | 100 | 100 | Geçti |
| 8 | decision_tree dosyadan yüklenip 100 kayıt tahmin ediyor | 100 | 100 | Geçti |
| 8 | random_forest dosyadan yüklenip 100 kayıt tahmin ediyor | 100 | 100 | Geçti |
| 9 | Sayı yerine yazı (dur) | 400 | 400 | Geçti |
| 9 | Boş değer (null) (sbytes) | 400 | 400 | Geçti |
| 9 | Sayı yerine true (spkts) | 400 | 400 | Geçti |
| 9 | Negatif sayı (dbytes) | 400 | 400 | Geçti |
| 9 | NaN (dur) | 400 | 400 | Geçti |
| 9 | TTL 255'ten büyük (sttl) | 400 | 400 | Geçti |
| 9 | Yarım paket (spkts) | 400 | 400 | Geçti |
| 9 | Tanınmayan kategori (state) | 400 | 400 | Geçti |
| 9 | Eksik alan: HTTP kodu | 400 | 400 | Geçti |
| 9 | Eksik alan: mesaj | Eksik alanlar: sttl, spkts | Eksik alanlar: sttl, spkts | Geçti |
| 9 | Bozuk JSON | 400 | 400 | Geçti |
| 9 | Beklenmeyen hata: HTTP kodu | 500 | 500 | Geçti |
| 9 | Beklenmeyen hata: ayrıntı sızıyor mu | False | False | Geçti |
| 10 | normal.json (kural / model / hybrid) | NORMAL / NORMAL / NORMAL | NORMAL / NORMAL / NORMAL | Geçti |
| 10 | attack.json (kural / model / hybrid) | ATTACK / ATTACK / ATTACK | ATTACK / ATTACK / ATTACK | Geçti |
| 10 | kararsiz_attack.json (kural / model / hybrid) | ATTACK / NORMAL / ATTACK | ATTACK / NORMAL / ATTACK | Geçti |
| 10 | kural_var_normal.json (kural / model / hybrid) | ATTACK / NORMAL / NORMAL | ATTACK / NORMAL / NORMAL | Geçti |
| 10 | label / attack_cat gönderilince sonuç aynı kalıyor | True | True | Geçti |
| 10 | model-stats: seçilen model | random_forest | random_forest | Geçti |
| 10 | model-stats: ML modeli sayısı | 3 | 3 | Geçti |
