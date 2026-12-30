"""
features.py - Feature selection sonucu: modellerin kullanacağı kolonlar

NE İŞE YARAR?
    Üç makine öğrenmesi modelinin (Logistic Regression, Decision Tree,
    Random Forest) girdi olarak kullanacağı 9 feature'ın listesini tutar.

NEDEN VAR?
    Üç model de AYNI feature'ları kullanmak zorunda, yoksa karşılaştırma adil
    olmaz. Listeyi tek yerde tutunca bütün dosyalar buradan okur.
    Feature'ları iki gruba ayırıyoruz, çünkü preprocessing'de (ön işleme)
    farklı işlem görecekler:
      - numerical feature'lar   -> scaling  (sayıları aynı ölçeğe getirme)
      - categorical feature'lar -> encoding (yazıyı sayıya çevirme)

NASIL SEÇİLDİ?
    Sadece train verisine bakılarak seçildi, test verisine hiç bakılmadı.
    45 kolonun 3'ü yasak (id, attack_cat, label), geriye 42 kolon kalıyor.
    Train'in %20'sini validation olarak ayırıp denedik: Random Forest 42 kolonun
    hepsiyle 0.9595, bu 9 kolonla 0.9594 accuracy alıyor. Yani 9 kolon 42 kolonun
    işini görüyor, üstelik her birinin ne olduğunu açıklayabiliyoruz.

NASIL KULLANILIR?
    Başka bir dosyadan:
        from features import NUMERIC_FEATURES, CATEGORICAL_FEATURES
    Listeyi görmek için:
        python3 src/features.py
"""

# Sayı olan feature'lar. Yanlarındaki rakamlar train verisinden.
NUMERIC_FEATURES = [
    # Bağlantının süresi (saniye). Saldırılar çok kısa sürüyor:
    # tipik saldırı 0.000009 sn, tipik normal bağlantı 0.039 sn.
    "dur",
    # Kaynaktan hedefe giden bayt. Saldırı araçları küçük ve sabit boyutlu
    # veri yolluyor: tipik saldırı 200 bayt, tipik normal bağlantı 1470 bayt.
    "sbytes",
    # Hedeften kaynağa dönen bayt, yani cevap. Saldırıların %65'inde hiç
    # cevap dönmüyor, normal bağlantılarda bu oran %12.
    "dbytes",
    # Kaynağın gönderdiği paketlerin ortalama boyutu (yaklaşık sbytes / spkts).
    # Saldırı aracı hep aynı boyda paket yollar, normal uygulamalar karışık.
    "smean",
    # Kaynak TTL değeri. 31 olan bağlantıların hepsi normal,
    # saldırıların %99,7'sinde 62 ya da üstü.
    "sttl",
    # Son 100 bağlantı içinde, bununla aynı servise ve aynı hedefe giden
    # bağlantı sayısı. Yüksekse tek bir sunucuya yüklenme var demek.
    "ct_srv_dst",
    # Son 100 bağlantı içinde, bununla aynı servisi kullanan ve aynı kaynaktan
    # gelen bağlantı sayısı. Yüksekse tek bir makine sürekli deniyor demek.
    "ct_srv_src",
]

# Yazı olan feature'lar.
CATEGORICAL_FEATURES = [
    # Bağlantının durumu (FIN, INT, CON...). INT olanların, yani cevap
    # gelmeyenlerin %93'ü saldırı; CON olanların sadece %8'i saldırı.
    "state",
    # Bağlantının servisi (http, dns, ssh... ya da tanınmadıysa "-").
    # Diğer sayılara bağlam veriyor: aynı bayt miktarı bir serviste normal,
    # başka bir serviste şüpheli olabilir.
    "service",
]

# İki listenin birleşimi: modele girecek 9 feature'ın tamamı.
SELECTED_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


# Dosyayı doğrudan çalıştırınca listeyi ve hepsinin veride var olduğunu gösterir.
if __name__ == "__main__":
    from data_loader import load_train, split_features_and_label

    X_train, y_train = split_features_and_label(load_train())

    print("Numerical feature'lar  :", NUMERIC_FEATURES)
    print("Categorical feature'lar:", CATEGORICAL_FEATURES)
    print("Toplam feature sayısı  :", len(SELECTED_FEATURES))

    # Listedeki her kolon gerçekten X'in içinde var mı?
    missing = [name for name in SELECTED_FEATURES if name not in X_train.columns]
    print("Veride bulunmayan feature var mı:", missing)
