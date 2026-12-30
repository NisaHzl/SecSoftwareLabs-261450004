"""
overfitting_check.py - Modeller ezberliyor mu diye bakan dosya

NE İŞE YARAR?
    İki kontrol yapar:
      1. Üç modelin train parçasındaki skoru ile validation parçasındaki
         skorunu yan yana koyar.
      2. Decision Tree'yi farklı max_depth değerleriyle tekrar tekrar eğitir
         ve her derinlikte train / validation skorunu gösterir.

OVERFITTING NE?
    Modelin genel kuralı öğrenmek yerine train verisindeki satırları
    ezberlemesi. Sınava soruları ezberleyerek hazırlanan öğrenci gibi:
    bildiği sorularda (train) çok yüksek alır, yeni soruda (validation, test)
    düşer. Belirtisi: train skoru ile validation skoru arasındaki fark (gap).
    Fark küçükse model genelleme yapıyor, büyükse ezberliyor.
    DİKKAT: bu veri setinde feature değerleri birebir aynı olan çok satır var.
    Validation satırlarının yaklaşık yarısının (%50) train parçasında bir
    ikizi bulunuyor; model o satırları ezberden de bilebilir. Bu yüzden
    validation skoru iyimserdir ve buradaki gap ezberlemeyi olduğundan küçük
    gösterir.

SEÇTİĞİMİZ MODELİN FARKI NEDEN EN BÜYÜK?
    İlk tabloda farkı en büyük olan model Random Forest (accuracy farkı 0.037),
    yine de onu seçtik. Çünkü modeli farka göre değil validation skoruna göre
    seçiyoruz ve validation'da en iyisi o (F1 0.9703). Random Forest'ın
    ağaçları sınırsız büyüdüğü için train parçasını neredeyse ezberliyor
    (0.9963), ama 100 ağacın oylaması tek tek ağaçların ezberini dengeliyor:
    sınırsız tek ağaç validation'da 0.9507 accuracy alırken Random Forest
    0.9594 alıyor. Fark bize sadece train skoruna güvenmememiz gerektiğini
    söylüyor.

MAX_DEPTH NE?
    Decision Tree'nin art arda en fazla kaç soru sorabileceği. Sınır yoksa
    ağaç her satırı ayrı ayrı ayırana kadar derinleşir, yani ezberler.
    Sınırı küçülttükçe ağaç daha genel kurallar öğrenmek zorunda kalır.

NEDEN VAR?
    train_models.py'daki DECISION_TREE_MAX_DEPTH değeri buradaki denemeden
    geliyor. Bu bir hyperparameter seçimi; test verisine bakılarak yapılamaz,
    o yüzden validation parçasıyla yapıyoruz. Bu dosya test verisine dokunmaz.

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/overfitting_check.py
"""

import pandas as pd
from sklearn.tree import DecisionTreeClassifier

from data_loader import load_train, split_features_and_label
from metrics import calculate_metrics
from preprocessing import RANDOM_STATE, split_train_validation
from train_models import build_models, build_pipeline, load_model

# Denenecek max_depth değerleri. None = sınır yok.
DEPTHS_TO_TRY = [2, 5, 10, 15, 20, 25, 30, None]


def compare_train_and_validation(pipeline, X_train, y_train, X_val, y_val):
    """Bir modelin train ve validation skorlarını ve aradaki farkı (gap) döndürür."""
    train_result = calculate_metrics(y_train, pipeline.predict(X_train))
    val_result = calculate_metrics(y_val, pipeline.predict(X_val))
    return {
        "train_accuracy": train_result["accuracy"],
        "val_accuracy": val_result["accuracy"],
        # gap: train skoru validation skorundan ne kadar yüksek?
        "accuracy_gap": round(train_result["accuracy"] - val_result["accuracy"], 4),
        "train_f1": train_result["f1"],
        "val_f1": val_result["f1"],
        "f1_gap": round(train_result["f1"] - val_result["f1"], 4),
    }


if __name__ == "__main__":
    X_all, y_all = split_features_and_label(load_train())
    X_train, X_val, y_train, y_val = split_train_validation(X_all, y_all)

    print("=== 1. TRAIN ve VALIDATION SKORLARI (kaydedilmiş modeller) ===")
    rows = {}
    for name in build_models():
        pipeline = load_model(name)
        rows[name] = compare_train_and_validation(pipeline, X_train, y_train, X_val, y_val)
    print(pd.DataFrame.from_dict(rows, orient="index").to_string())

    print()
    print("=== 2. DECISION TREE: max_depth DENEMESİ ===")
    rows = {}
    for depth in DEPTHS_TO_TRY:
        # Her derinlik için ağacı sıfırdan, sadece train parçasıyla eğitiyoruz.
        tree = DecisionTreeClassifier(max_depth=depth, random_state=RANDOM_STATE)
        pipeline = build_pipeline(tree)
        pipeline.fit(X_train, y_train)

        row = compare_train_and_validation(pipeline, X_train, y_train, X_val, y_val)
        # Ağacın gerçekte kaç seviyeye indiğini de yazıyoruz.
        row["gercek_derinlik"] = pipeline.named_steps["model"].get_depth()
        label = "sinirsiz" if depth is None else str(depth)
        rows[label] = row
    depth_table = pd.DataFrame.from_dict(rows, orient="index")
    depth_table.index.name = "max_depth"
    print(depth_table.to_string())

    # Validation F1'i en yüksek olan derinlik. idxmax en büyük değerin satır adını verir.
    best_depth = depth_table["val_f1"].idxmax()
    print()
    print("Validation F1'i en yüksek olan max_depth:", best_depth)
