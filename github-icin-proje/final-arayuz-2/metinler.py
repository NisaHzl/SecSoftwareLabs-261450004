"""
metinler.py - Ekranda okunan yazılar

NE İŞE YARAR?
    Sayfada gösterdiğimiz yedi dosyanın adını, ne iş yaptığını ve önemli
    satırlarını tutar. Bir açıklamayı değiştirmek için buraya bakmak yeter.

HER DOSYADA NE VAR?
    name     : ekrandaki kısa adı
    file     : final-project/src içindeki dosya
    summary  : açılıştaki ve dosya ağacındaki cümle
    text     : kendi ekranındaki cümle
    code     : (satırın asıl işi yapan parçası, Türkçe açıklaması)
               Parça dosyada aynen geçmeli. "..." kısalttığımız yer demek.
    helpers  : aynı işe yardım eden diğer dosyalar
    notes    : (konu, açıklaması) - "Açıklamalar" düğmesiyle açılıyor
    terms    : (o ekranda geçen terim, bir cümlelik anlamı)
    raw      : veri dosyasının içi (sadece dosya okuyan iki adımda). Satırlar gerçek.

    En üstteki HOME açılış ekranı, en alttaki TREE "Dosya ağacı" ekranı.
"""

HOME = {
    "text": "Ağ bağlantılarını inceleyen ve saldırıları bildiren hibrit bir saldırı tespit sistemi.",
    "notes": [
        ("IDS (saldırı tespit sistemi)",
         "Ağ trafiğini izler, saldırı belirtisi gördüğünde uyarı verir. Trafiği engellemez, engelleyen sistemlere IPS denir."),
        ("WAF ile farkı",
         "WAF yalnızca web uygulamasına gelen istekleri inceler. IDS ağın tamamını izler. Örneğin iç ağdaki bir bilgisayarın yaptığı taramayı WAF görmez, IDS görebilir."),
    ],
    "terms": [
        ("Hibrit", "İki yöntem bir arada: makine öğrenmesi ve elle yazılmış kurallar."),
        ("Trafiğin kopyası", "Ağ cihazı, geçen trafiğin kopyasını IDS'e gönderir (port mirroring)."),
        ("Firewall", "Hangi trafiğin geçebileceğine kurallarla karar verir. IDS ise geçen trafikte saldırı arar."),
    ],
}

PAGES = [
    {
        "id": "oku",
        "name": "Oku",
        "file": "data_loader.py",
        "summary": "Veri setini okur, tabloya dönüştürür.",
        "text": "Veri seti okunur ve tabloya dönüştürülür. Her satır bir ağ bağlantısıdır.",
        "code": [
            ("pd.read_csv(file_path)",
             "Dosya okunur, tabloya dönüştürülür."),
            ("X = data.drop(columns=LEAKAGE_COLUMNS)",
             "Cevabı içeren kolonlar çıkarılır. Kalan bilgiler X."),
            ("y = data[TARGET_COLUMN]",
             "Gerçek etiketler y: 0 normal, 1 saldırı."),
        ],
        "helpers": "explore_data.py ve explore_features.py veri setini incelemek için yazıldı. Eğitimde çalışmazlar.",
        "notes": [
            ("Veri seti",
             "UNSW-NB15. Bir üniversitenin laboratuvar ağında oluşturulmuş, herkese açık bir veri seti. Eğitim dosyasında 175.341, test dosyasında 82.332 bağlantı var."),
            ("Çıkarılan kolonlar",
             "label cevabın kendisi, attack_cat saldırının türü. Modele verilselerdi veri sızıntısı (data leakage) olurdu. id ise yalnızca sıra numarası."),
        ],
        "terms": [
            ("CSV", "Satır satır veri tutan düz metin dosyası."),
            ("Giden paket", "Bağlantıyı başlatan tarafın gönderdiği paket sayısı."),
            ("Dönen bayt", "Karşı taraftan gelen veri miktarı."),
            ("FIN, CON, INT", "Bağlantının durumu. FIN düzgün kapanmış, CON hâlâ açık, INT karşılıklı iletişim kurulmamış."),
        ],
        "raw": [
            "id,dur,proto,service,state,spkts,dpkts,sbytes,dbytes,rate,sttl,dttl,sload",
            "10183,0.004468,udp,-,CON,4,4,568,304,1566.696499,31,29,762757.375",
            "33885,1.786818,tcp,-,FIN,56,90,3722,95042,81.149842,31,29,16368.7627",
            "46793,0.695433,tcp,http,FIN,60,14,68199,612,104.970569,254,252,771467.5625",
            "65916,0.396082,tcp,-,FIN,10,6,1550,268,37.870945,254,252,28175.98242",
            "50484,0.000009,il,-,INT,2,0,200,0,111111.1072,254,0,88888888",
        ],
    },
    {
        "id": "kural",
        "name": "Kural uygula",
        "file": "rules.py",
        "summary": "Yazdığımız iki kuralı uygular.",
        "text": "Eğitim verisini inceleyip iki kural yazdık. Biri sağlanırsa karar saldırıdır.",
        "code": [
            ('(data["dbytes"] == 0) & (data["spkts"] >= MIN_SOURCE_PACKETS)',
             "Cevapsız bağlantı kuralı: en az 2 paket gönderilmiş, yanıt gelmemiş."),
            ('(data["sttl"] >= TTL_THRESHOLD) & (data["state"] == FINISHED_STATE)',
             "Yüksek TTL kuralı: bağlantı düzgün kapanmış ama TTL 62 veya üzeri."),
            ("def predict_with_rules(data):",
             "Kurallardan en az biri sağlanırsa saldırı."),
        ],
        "helpers": "",
        "notes": [
            ("Eşiklerin belirlenmesi",
             "Eşikleri eğitim verisine göre seçtik. TTL'si 31 olan bağlantıların tamamı normal, saldırıların %99,7'sinde ise TTL 62 veya üzeri. Tek paketlik cevapsız bağlantıların çoğu normal olduğu için en az 2 paket şartı koyduk."),
            ("Kuralların sınırı",
             "Kurallar az saldırı kaçırıyor ama modelin yaklaşık üç katı yanlış alarm veriyor. Bu nedenle makine öğrenmesi modeliyle birlikte kullanılıyor."),
        ],
        "terms": [
            ("TTL", "Paketin ağda en fazla kaç yönlendiriciden geçebileceğini belirten sayı. Başlangıç değeri cihaza göre değiştiği için ayırt edici."),
            ("FIN", "Bağlantı düzgün şekilde kapanmış."),
            ("Yanlış alarm", "Normal bir bağlantının saldırı olarak işaretlenmesi."),
        ],
    },
    {
        "id": "hazirla",
        "name": "Hazırla",
        "file": "preprocessing.py",
        "summary": "Tabloyu sayısal hale getirir.",
        "text": "Model yalnızca sayılarla çalışır. Bu adımda tablo sayısal hale getirilir.",
        "code": [
            ("train_test_split(...)",
             "Veri bölünür: %80 eğitim, %20 doğrulama."),
            ("StandardScaler()",
             "Sayılar aynı ölçeğe getirilir. Büyük değerler küçükleri bastırmaz."),
            ("OneHotEncoder(...)",
             "Metinler 0 ve 1'e çevrilir. FIN ise 1, değilse 0."),
        ],
        "helpers": "features.py modele verilen 9 kolonun listesi. spkts listede yok, onu yalnızca cevapsız bağlantı kuralı kullanır.",
        "notes": [
            ("Doğrulama verisi (%20)",
             "En iyi modeli seçmek için ayrıldı. Seçim test verisiyle yapılsaydı test sonucu tarafsız olmazdı."),
            ("9 kolonun seçimi",
             "42 kolonun tamamıyla da denedik, sonuç neredeyse aynı çıktı. Daha sade olduğu ve her birini açıklayabildiğimiz için 9 kolon kullandık."),
        ],
        "terms": [
            ("Ölçekli", "Değerin ortalamadan uzaklığı. 0, tam ortalama demek."),
            ("0 / 1 kolonu", "Her durum için ayrı bir kolon (one-hot encoding)."),
            ("Shuffle", "Bölmeden önce satırların karıştırılması. Sonuç tekrarlanabilsin diye sabitlendi."),
        ],
    },
    {
        "id": "egit",
        "name": "Eğit",
        "file": "train_models.py",
        "summary": "Üç modeli eğitir, en iyisini seçer.",
        "text": "Modele bağlantılar ve gerçek etiketleri verilir. Model aradaki farkı öğrenir.",
        "code": [
            ("pipeline.fit(X_train, y_train)",
             "Öğrenme bu satırda gerçekleşir. Bilgiler X, etiketler y."),
            ("pipeline.predict(X_val)",
             "Ayrılan %20 ile doğrulama yapılır."),
            ("best_model = select_best_model(...)",
             "F1 skoru en yüksek model seçilir."),
        ],
        "helpers": "metrics.py F1 skorunu hesaplar. overfitting_check.py aşırı öğrenmeyi kontrol eder.",
        "notes": [
            ("Random Forest",
             "Decision Tree ardışık evet/hayır sorularıyla karar verir. Random Forest 100 ayrı Decision Tree kurar ve sonuçlarını birleştirir."),
            ("Model seçimi",
             "Ödevde istenen üç algoritmayı aynı veri ve aynı 9 kolonla eğittik. Doğrulamada F1 skoru en yüksek olanı seçtik."),
        ],
        "terms": [
            ("F1 skoru", "Kaçan saldırıları ve yanlış alarmları birlikte değerlendirir. 1'e yaklaştıkça iyi."),
            ("fit", "Modeli eğitir."),
            ("predict", "Eğitilmiş modelle tahmin yapar."),
        ],
    },
    {
        "id": "birlestir",
        "name": "Birleştir",
        "file": "hybrid.py",
        "summary": "Model ve kuralları birleştirir.",
        "text": "Kararı model verir. Model kararsız kalırsa kurallara başvurulur.",
        "code": [
            ("if probability > ML_THRESHOLD:",
             "Saldırı olasılığı %50'nin üzerindeyse SALDIRI."),
            ("elif rule_fired and probability >= unsure_threshold:",
             "Model kararsızsa (%30 ile %50 arası) ve bir kural sağlanıyorsa yine SALDIRI."),
            ("elif rule_fired:",
             "Olasılık %30'un altındaysa kural sağlansa bile NORMAL."),
        ],
        "helpers": "",
        "notes": [
            ("%30 eşiği",
             "Kaçan bir saldırıyı iki yanlış alarma denk saydık. Eşik %30'a inene kadar yakalanan her ek saldırı 2'den az yanlış alarma mal oldu. %20'de bu değer 3'e yaklaştığı için %30'da durduk."),
            ("Hibrit kararın etkisi",
             "Tek başına modele göre daha az saldırı kaçırır, karşılığında daha fazla yanlış alarm verir. F1 skoru modelden yüksek değildir. Kaçan saldırıyı daha maliyetli gördüğümüz için bu dengeyi seçtik."),
        ],
        "terms": [
            ("Olasılık", "Modelin verdiği saldırı olasılığı. 100 ağacın ortalaması."),
            ("Eşik (threshold)", "Kararın değiştiği sınır. Sistemde %30 ve %50."),
            ("Kaçan saldırı", "Bir saldırının normal olarak işaretlenmesi."),
        ],
    },
    {
        "id": "sina",
        "name": "Test et",
        "file": "evaluate.py",
        "summary": "Eğitimde kullanılmayan veriyle ölçer.",
        "text": "Sistem, eğitimde hiç kullanılmayan bağlantılarla test edilir.",
        "code": [
            ("load_test()",
             "Eğitimde kullanılmayan test dosyası okunur."),
            ("calculate_metrics(y_test, predict_hybrid(...))",
             "Sistemin kararları gerçek etiketlerle karşılaştırılır."),
        ],
        "helpers": "explain.py kararların sebebini gösterir. error_analysis.py hatalı kararları inceler.",
        "notes": [
            ("Yanlış alarmların sebebi",
             "Başlıca sebep TTL. Saldırıların çoğunda TTL 254. Test verisindeki normal bağlantıların %41'inde de 254 görülüyor, eğitim verisinde bu oran %20. Yanlış alarmların %85'i bu bağlantılardan geliyor."),
            ("Test verisinin kullanımı",
             "Kuralları, kolonları ve modeli yalnızca eğitim verisiyle seçtik. Test dosyasının başta sadece boyutuna, boş hücrelerine ve saldırı oranına baktık (explore_data.py)."),
        ],
        "terms": [
            ("Recall", "Gerçek saldırıların tespit edilme oranı."),
            ("False positive", "Yanlış alarm."),
            ("False negative", "Kaçan saldırı."),
        ],
        "raw": [
            "id,dur,proto,service,state,spkts,dpkts,sbytes,dbytes,rate,sttl,dttl,sload",
            "1,0.000011,udp,-,INT,2,0,496,0,90909.0902,254,0,180363632",
            "2,0.000008,udp,-,INT,2,0,1762,0,125000.0003,254,0,881000000",
        ],
    },
    {
        "id": "dene",
        "name": "Dene",
        "file": "api.py",
        "summary": "Yeni bir bağlantı için karar verir.",
        "text": "Bağlantı türü seçilir, sistem test verisinden bir örnek için karar verir.",
        "code": [
            ("rule_r1_no_reply(record)",
             "Cevapsız bağlantı kuralı"),
            ("rule_r2_unusual_ttl(record)",
             "Yüksek TTL kuralı"),
            ("pipeline.predict_proba(record)",
             "Modelin saldırı olasılığı"),
            ("hybrid_decision(...)",
             "Hibrit karar"),
        ],
        "helpers": "input_validation.py gelen bağlantıda eksik veya hatalı değer olup olmadığını denetler.",
        "notes": [
            ("API'nin görevi",
             "Başka programların bağlantı bilgisini gönderip sistemin kararını almasını sağlar."),
            ("Modelin yüklenmesi",
             "Model bir kez eğitilip dosyaya kaydedilir. Her istekte yeniden eğitilmez, kayıtlı model kullanılır."),
        ],
        "terms": [
            ("DoS", "Hizmet engelleme. Sunucuyu aşırı yükleyip çalışamaz hale getirmek."),
            ("Tarama", "Açık port ve servis aramak. Veri setindeki adı Reconnaissance."),
            ("Exploit", "Yazılımdaki bir güvenlik açığından yararlanmak."),
        ],
    },
]

TREE = {
    "id": "agac",
    "name": "Dosya ağacı",
    "file": "final-project",
    "text": "Projenin tüm dosyaları. Numaralı dosyalar sırayla çalışır.",
    # Dosya: (adı, ne işe yaradığı). Klasör: (adı, ne olduğu, [içindekiler]).
    "inside": [
        ("data", "Veri", [
            ("UNSW_NB15_training-set.csv", "Eğitim verisi."),
            ("UNSW_NB15_testing-set.csv", "Test verisi."),
        ]),
        ("src", "Kaynak kod", [
            *[(page["file"], page["summary"]) for page in PAGES],
            ("explore_data.py", "Veri setini tanıtır."),
            ("explore_features.py", "Normal ve saldırı farklarını inceler."),
            ("features.py", "Modele verilen 9 kolon."),
            ("metrics.py", "Başarı ölçütlerini hesaplar."),
            ("overfitting_check.py", "Aşırı öğrenmeyi kontrol eder."),
            ("explain.py", "Kararların sebebini gösterir."),
            ("error_analysis.py", "Hatalı kararları inceler."),
            ("input_validation.py", "Gelen veriyi denetler."),
        ]),
        ("output", "Sonuçlar", [
            ("validation_results.json", "Doğrulama sonuçları."),
            ("test_results.json", "Test sonuçları."),
            ("test_report.md", "Test raporu."),
        ]),
        ("tests", "Testler", [
            ("conftest.py", "Ortak hazırlık."),
            ("test_data_and_preprocessing.py", "Veri testleri."),
            ("test_detection.py", "Karar testleri."),
            ("test_api.py", "API testleri."),
        ]),
        ("docs", "Belgeler", [
            ("ornek_istekler", "API için örnek istekler", [
                ("normal.json", "Normal bağlantı."),
                ("attack.json", "Saldırı."),
                ("kararsiz_attack.json", "Model kararsız."),
                ("kural_var_normal.json", "Kural yanlış alarm veriyor."),
                ("eksik_alan.json", "Eksik alan."),
                ("hatali_tip.json", "Hatalı veri tipi."),
            ]),
        ]),
        ("README.md", "Proje dokümanı."),
        ("requirements.txt", "Gerekli paketler."),
    ],
    "notes": [
        ("tests klasörü",
         "Kodun doğru çalıştığını denetler. Modelin başarısını evaluate.py ölçer."),
        ("Veri dosyaları",
         "Boyutları büyük olduğu için GitHub deposuna eklenmedi. Nereden alınacağı README.md'de yazıyor."),
    ],
    "terms": [
        ("src", "source, yani kaynak kod."),
        ("JSON", "Programların veri alışverişinde kullandığı metin biçimi."),
        ("requirements.txt", "Projenin kullandığı paketler: pandas, scikit-learn, joblib, Flask, pytest."),
    ],
}
