"""
train_models.py - Üç modeli eğiten, karşılaştıran ve kaydeden dosya

NE İŞE YARAR?
    1. Train verisini train parçası (%80) ve validation parçası (%20) olarak böler.
    2. Üç modeli train parçasıyla eğitir:
       Logistic Regression, Decision Tree, Random Forest.
    3. Üçünü de validation parçasında ölçer ve en iyisini seçer (model selection).
    4. Eğitilmiş modelleri output klasörüne kaydeder. API ve diğer dosyalar
       modeli tekrar eğitmeden buradan yükler.

NEDEN VAR?
    Buraya kadar veriyi hazırladık; öğrenen kısım bu dosya. Üç model de aynı
    9 feature'ı, aynı preprocessing'i ve aynı train parçasını kullanıyor,
    böylece aralarındaki fark sadece algoritmadan geliyor.
    Bu dosya test verisine hiç dokunmaz. Model seçimi validation ile yapılır,
    test verisi en sonda evaluate.py'da kullanılır.

ÜÇ MODEL NE?
    Logistic Regression: her feature'a bir katsayı (ağırlık) verir, hepsini
        toplayıp bir olasılığa çevirir. Basit ve hızlıdır ama sadece düz
        ilişkileri öğrenir ("sttl arttıkça saldırı ihtimali artar" gibi).
    Decision Tree: "sttl 61'den büyük mü? Evetse sbytes 201'den büyük mü?" gibi
        art arda sorular soran bir karar ağacı. Kararını adım adım okuyabiliriz.
    Random Forest: birbirinden biraz farklı 100 Decision Tree'nin oylaması.
        Tek ağaca göre daha dengeli karar verir.

PIPELINE NE?
    Preprocessing ile modeli tek pakette birleştirir. Pipeline'a ham tabloyu
    veririz; o önce preprocessing'i uygular, sonra sonucu modele verir.
    Kaydederken de tek dosya olur: scaler, encoder ve model birlikte gider.

NASIL ÇALIŞTIRILIR?
    python3 src/train_models.py
    (Yaklaşık 10 saniye sürer. Modeller final-project/output klasörüne yazılır.)
"""

import json
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from data_loader import load_train, split_features_and_label
from metrics import build_comparison_table, calculate_metrics
from preprocessing import (
    RANDOM_STATE,
    build_preprocessor,
    check_data,
    split_train_validation,
)
from rules import predict_with_rules

# Eğitilmiş modellerin ve sonuçların yazılacağı klasör (final-project/output).
OUTPUT_DIR = Path(__file__).parent.parent / "output"
VALIDATION_RESULTS_FILE = OUTPUT_DIR / "validation_results.json"

# Decision Tree en fazla kaç soru derinliğine inebilir?
# Sınır koymazsak ağaç 43 seviyeye kadar iniyor ve train parçasını ezberliyor
# (overfitting). 20, denediğimiz 8 değer (2, 5, 10, 15, 20, 25, 30, sınırsız)
# içinde validation'da en iyi F1'i veren değer.
# Bu sayı overfitting_check.py'daki denemeden geliyor, test verisinden değil.
DECISION_TREE_MAX_DEPTH = 20

# Random Forest'taki ağaç sayısı.
# Random Forest'ın ağaçlarına derinlik sınırı koymadık (ağaçlar 36-50 seviyeye
# iniyor). Bu yüzden train / validation farkı en büyük model o: train accuracy
# 0.9963, validation 0.9594 (overfitting_check.py). Yine de 100 ağacın oylaması
# tek ağaçtan daha dengeli: validation F1'i en yüksek model Random Forest,
# o yüzden o seçildi.
RANDOM_FOREST_TREES = 100

# Model seçiminde bakılan metric. Sadece accuracy'ye bakmıyoruz, çünkü accuracy
# kaçan saldırı (FN) ile yanlış alarmı (FP) ayırmaz. F1, recall (saldırıların
# ne kadarını yakaladık) ile precision'a (alarmların ne kadarı gerçek) birlikte
# bakar.
# F1 de tek başına yetmez: train verisinin %68'i saldırı olduğu için her şeye
# "saldırı" diyen işe yaramaz bir sistem accuracy'de 0.68, F1'de 0.81 alır.
# Onu ele veren FPR'dır (1.0). O yüzden seçilen modelin recall ve FPR değerine
# de bakıyoruz: validation'da Random Forest'ın recall'u üç model içinde en
# yüksek (0.9757), FPR'ı da Decision Tree ile neredeyse aynı (0.0755 ve 0.0754).
SELECTION_METRIC = "f1"


def build_models():
    """Henüz eğitilmemiş üç modeli kurar."""
    # random_state: modelin içindeki rastgelelik her çalıştırmada aynı olsun,
    # yani sonuçlar tekrar üretilebilsin.
    return {
        # max_iter=1000: katsayıları ararken en fazla 1000 tur atabilirsin.
        "logistic_regression": LogisticRegression(max_iter=1000),
        "decision_tree": DecisionTreeClassifier(
            max_depth=DECISION_TREE_MAX_DEPTH,
            random_state=RANDOM_STATE,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=RANDOM_FOREST_TREES,
            random_state=RANDOM_STATE,
        ),
    }


def build_pipeline(model):
    """Preprocessing ile modeli tek pakette (Pipeline) birleştirir."""
    return Pipeline([
        ("preprocessor", build_preprocessor()),
        ("model", model),
    ])


def train_all_models(X_train, y_train):
    """Üç modeli de aynı train parçasıyla eğitir, eğitilmiş pipeline'ları döndürür."""
    trained_models = {}
    for name, model in build_models().items():
        pipeline = build_pipeline(model)
        # fit: önce preprocessor train parçasından öğrenir (ortalama, kategori
        # listesi), sonra model dönüştürülmüş veriyle eğitilir.
        pipeline.fit(X_train, y_train)
        trained_models[name] = pipeline
    return trained_models


def select_best_model(validation_results):
    """Validation'da SELECTION_METRIC değeri en yüksek olan modelin adını döndürür."""
    best_name = None
    best_score = -1
    for name, result in validation_results.items():
        if result[SELECTION_METRIC] > best_score:
            best_name = name
            best_score = result[SELECTION_METRIC]
    return best_name


def model_file(name):
    """Bir modelin kaydedileceği dosyanın yolunu verir."""
    return OUTPUT_DIR / f"{name}.joblib"


def save_model(name, pipeline):
    """Eğitilmiş pipeline'ı (preprocessing + model) dosyaya kaydeder."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    # joblib, Python nesnelerini dosyaya yazan kütüphane. compress=3 dosyayı
    # sıkıştırır (Random Forest sıkıştırılmadan 95 MB, sıkıştırılınca 17 MB).
    joblib.dump(pipeline, model_file(name), compress=3)


def load_model(name):
    """Daha önce kaydedilmiş pipeline'ı dosyadan yükler."""
    # Güvenlik notu: joblib dosyası yüklenirken içindeki kod çalışabilir.
    # O yüzden sadece kendi ürettiğimiz, output klasöründeki dosyaları yüklüyoruz.
    path = model_file(name)
    if not path.exists():
        raise FileNotFoundError(
            f"Model dosyası bulunamadı: {path.name}. "
            "Önce modelleri eğitin: python3 src/train_models.py"
        )
    return joblib.load(path)


def load_best_model_name():
    """Validation'da seçilen en iyi modelin adını sonuç dosyasından okur."""
    if not VALIDATION_RESULTS_FILE.exists():
        raise FileNotFoundError(
            f"Sonuç dosyası bulunamadı: {VALIDATION_RESULTS_FILE.name}. "
            "Önce modelleri eğitin: python3 src/train_models.py"
        )
    with open(VALIDATION_RESULTS_FILE, encoding="utf-8") as file:
        return json.load(file)["best_model"]


if __name__ == "__main__":
    # 1) Veriyi oku, kontrol et, train / validation olarak böl.
    X_all, y_all = split_features_and_label(load_train())
    check_data(X_all)
    X_train, X_val, y_train, y_val = split_train_validation(X_all, y_all)
    print("Train parçası:", len(X_train), "satır | Validation parçası:", len(X_val), "satır")

    # 2) Üç modeli train parçasıyla eğit.
    print("Modeller eğitiliyor...")
    trained_models = train_all_models(X_train, y_train)

    # 3) Hepsini validation parçasında ölç. Bu satırlar eğitimde kullanılmadı
    #    (ama yaklaşık yarısının birebir aynısı train parçasında da var,
    #    bkz. overfitting_check.py).
    validation_results = {}
    for name, pipeline in trained_models.items():
        predictions = pipeline.predict(X_val)
        validation_results[name] = calculate_metrics(y_val, predictions)

    # Karşılaştırma için rule-based baseline'ı da aynı validation satırlarında ölçüyoruz.
    rule_result = calculate_metrics(y_val, predict_with_rules(X_val))

    print()
    print("=== VALIDATION SONUÇLARI ===")
    table = build_comparison_table({"rule_based": rule_result, **validation_results})
    print(table.to_string())

    # 4) En iyi modeli seç (sadece üç ML modeli arasından).
    best_model = select_best_model(validation_results)
    print()
    print(f"Seçilen model ({SELECTION_METRIC} en yüksek olan):", best_model)

    # 5) Modelleri ve validation sonuçlarını kaydet.
    for name, pipeline in trained_models.items():
        save_model(name, pipeline)
    saved = {
        "best_model": best_model,
        "selection_metric": SELECTION_METRIC,
        "validation_results": {"rule_based": rule_result, **validation_results},
    }
    with open(VALIDATION_RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(saved, file, indent=2)
    print("Modeller ve validation sonuçları kaydedildi: final-project/output")
