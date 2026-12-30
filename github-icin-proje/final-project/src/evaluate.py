"""
evaluate.py - Bütün yaklaşımları test verisinde ölçen dosya

NE İŞE YARAR?
    Beş yaklaşımı AYNI test kayıtlarında ölçer ve karşılaştırma tablosunu çıkarır:
      rule_based, logistic_regression, decision_tree, random_forest, hybrid
    Sonuçları output/test_results.json dosyasına yazar. API'nin
    /api/model-stats ucu sonuçları bu dosyadan okuyacak.

NEDEN VAR?
    Test verisi final sınavı gibi. Kuralların eşikleri, feature'lar, modeller,
    max_depth ve hybrid kararın eşikleri hep train verisiyle (train parçası +
    validation parçası) belirlendi. Test verisi o kararların hiçbirinde
    kullanılmadı, o yüzden buradaki skorlar sistemin daha önce hiç görmediği
    veride ne yaptığını gösteriyor.
    Bu dosyadaki sonuçlara bakıp geri dönerek eşik ya da model değiştirmek
    yasak; o zaman test verisi de karara karışmış olur (data leakage).

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/evaluate.py
"""

import json

from data_loader import load_test, split_features_and_label
from features import SELECTED_FEATURES
from hybrid import predict_hybrid
from metrics import build_comparison_table, calculate_metrics
from preprocessing import check_data
from rules import RULE_FEATURES, predict_with_rules
from train_models import OUTPUT_DIR, build_models, load_best_model_name, load_model

TEST_RESULTS_FILE = OUTPUT_DIR / "test_results.json"


def evaluate_all(X_test, y_test, best_model_name):
    """Beş yaklaşımı aynı test kayıtlarında ölçer, sonuçları sözlük olarak döndürür."""
    results = {}

    # 1) Rule-based baseline.
    results["rule_based"] = calculate_metrics(y_test, predict_with_rules(X_test))

    # 2) Üç ML modeli. Kaydedilmiş dosyadan yükleniyor, yeniden eğitilmiyor.
    for name in build_models():
        pipeline = load_model(name)
        results[name] = calculate_metrics(y_test, pipeline.predict(X_test))

    # 3) Hybrid: kurallar + validation'da seçilen en iyi model.
    best_pipeline = load_model(best_model_name)
    results["hybrid"] = calculate_metrics(y_test, predict_hybrid(X_test, best_pipeline))

    return results


if __name__ == "__main__":
    X_test, y_test = split_features_and_label(load_test())
    check_data(X_test)
    best_model_name = load_best_model_name()

    results = evaluate_all(X_test, y_test, best_model_name)

    print("Test kaydı sayısı:", len(X_test),
          "| saldırı:", int((y_test == 1).sum()),
          "| normal:", int((y_test == 0).sum()))
    print("Validation'da seçilen model:", best_model_name)
    print()
    print("=== TEST SONUÇLARI ===")
    print(build_comparison_table(results).to_string())

    # FN ve FP'yi ayrıca yazıyoruz, çünkü güvenlik açısından asıl bakılan bunlar.
    print()
    print("=== HATA TÜRLERİ ===")
    for name, result in results.items():
        print(f"{name:<20} kaçan saldırı (FN): {result['fn']:>6}   yanlış alarm (FP): {result['fp']:>6}")

    saved = {
        "algorithms": list(build_models()),
        "best_model": best_model_name,
        "features": SELECTED_FEATURES,
        # Kuralların baktığı kolonlar (spkts modelin feature'ları arasında yok).
        "rule_features": RULE_FEATURES,
        "test_rows": len(X_test),
        "test_results": results,
    }
    with open(TEST_RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(saved, file, indent=2)
    print()
    print("Sonuçlar kaydedildi: final-project/output/test_results.json")
