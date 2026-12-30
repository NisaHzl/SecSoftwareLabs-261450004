"""
test_detection.py - Kurallar, modeller ve hybrid karar testleri

Senaryo 4: kurallar hem NORMAL hem ATTACK kararı üretebiliyor mu?
Senaryo 5: üç model aynı test verisinde değerlendiriliyor mu?
Senaryo 6: hybrid karar, kural ve model sonuçlarını doğru birleştiriyor mu?
Senaryo 7: en az bir false positive ve bir false negative örneği inceleniyor mu?
Senaryo 8: kaydedilen model geri yüklenince aynı tahmini üretiyor mu?
"""

import json

import pandas as pd
import pytest
from sklearn.tree import DecisionTreeClassifier

import train_models
from error_analysis import missed_attack_types
from evaluate import TEST_RESULTS_FILE, evaluate_all
from explain import explain_with_decision_tree
from hybrid import hybrid_decision
from metrics import calculate_metrics
from rules import predict_with_rules
from train_models import build_models, build_pipeline, load_model

NAMES = {0: "NORMAL", 1: "ATTACK"}


# ---------- Senaryo 4: kurallar ----------
# parametrize: aynı testi listedeki her satır için ayrı ayrı çalıştırır.
# Değerler elle yazılmış sentetik kayıtlar.
@pytest.mark.parametrize("description, record, expected", [
    ("Cevapsız bağlantı, 10 paket (R1)",
     {"dbytes": 0, "spkts": 10, "sttl": 31, "state": "INT"}, "ATTACK"),
    ("Tamamlanmış bağlantı, TTL 254 (R2)",
     {"dbytes": 500, "spkts": 10, "sttl": 254, "state": "FIN"}, "ATTACK"),
    ("Sıradan bağlantı, TTL 31",
     {"dbytes": 500, "spkts": 10, "sttl": 31, "state": "FIN"}, "NORMAL"),
    ("Tek paketlik cevapsız bağlantı (R1 sınırı)",
     {"dbytes": 0, "spkts": 1, "sttl": 31, "state": "INT"}, "NORMAL"),
    ("TTL 61, eşiğin hemen altı (R2 sınırı)",
     {"dbytes": 500, "spkts": 10, "sttl": 61, "state": "FIN"}, "NORMAL"),
    ("TTL 62, tam eşikte (R2 sınırı)",
     {"dbytes": 500, "spkts": 10, "sttl": 62, "state": "FIN"}, "ATTACK"),
])
def test_rules(description, record, expected, check):
    prediction = predict_with_rules(pd.DataFrame([record])).iloc[0]
    check(4, description, expected, NAMES[int(prediction)])


# ---------- Senaryo 5: aynı test verisi ----------
def test_metrics_with_hand_counted_example(check):
    # 4 saldırının 3'ü yakalandı, 6 normalin 2'sine yanlış alarm verildi.
    # FP ile FN bilerek farklı: eşit olsalardı ikisinin karıştığını fark edemezdik.
    y_true = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
    y_pred = [1, 1, 1, 0, 1, 1, 0, 0, 0, 0]
    result = calculate_metrics(y_true, y_pred)
    actual = [result[key] for key in ("tp", "fp", "fn", "tn", "accuracy", "precision", "recall", "fpr")]
    check(5, "Elle sayılan örnek (TP, FP, FN, TN, accuracy, precision, recall, FPR)",
          [3, 2, 1, 4, 0.7, 0.6, 0.75, 0.3333], actual)


def test_all_approaches_on_same_test_set(X_test, y_test, check):
    results = evaluate_all(X_test, y_test, "random_forest")
    with open(TEST_RESULTS_FILE, encoding="utf-8") as file:
        saved = json.load(file)["test_results"]
    for name, result in results.items():
        total = result["tp"] + result["fp"] + result["fn"] + result["tn"]
        check(5, f"{name}: değerlendirilen kayıt sayısı", 82332, total)
        # README'deki ve API'deki sayılar bu dosyadan geliyor, hâlâ doğru mu?
        check(5, f"{name}: kayıtlı F1 ile yeniden hesaplanan F1", saved[name]["f1"], result["f1"])
        assert result == saved[name]   # F1 dışındaki bütün metric'ler de aynı olmalı


# ---------- Senaryo 6: hybrid karar ----------
@pytest.mark.parametrize("r1, r2, probability, expected", [
    (True, False, 0.90, "ATTACK"),    # ikisi de saldırı diyor
    (False, False, 0.90, "ATTACK"),   # sadece model saldırı diyor
    (True, False, 0.40, "ATTACK"),    # model kararsız, R1 tetiklendi
    (False, True, 0.30, "ATTACK"),    # tam eşikte, R2 tetiklendi
    (False, True, 0.29, "NORMAL"),    # model emin, kural tek başına yetmez
    (False, False, 0.40, "NORMAL"),   # model kararsız ama kural da yok
    (False, False, 0.05, "NORMAL"),   # ikisi de normal diyor
])
def test_hybrid_decision(r1, r2, probability, expected, check):
    decision, reason = hybrid_decision(r1, r2, probability)
    rule = "ATTACK" if (r1 or r2) else "NORMAL"
    check(6, f"Kural {rule}, model olasılığı {probability}", expected, NAMES[decision])
    # Karar açıklanabilir olmalı: sebepte olasılık ve tetiklenen kural yazmalı.
    assert str(probability) in reason
    assert ("R1" in reason) == r1
    assert ("R2" in reason) == r2


# ---------- Senaryo 7: hata örnekleri ----------
def test_false_positive_and_false_negative_examples(test_data, X_test, y_test, check):
    pipeline = load_model("decision_tree")
    predictions = pipeline.predict(X_test)
    is_fp = ((predictions == 1) & (y_test == 0)).to_numpy()
    is_fn = ((predictions == 0) & (y_test == 1)).to_numpy()

    for title, mask, expected in [
        ("İlk false positive (test sırası {})", is_fp, "gerçek NORMAL, tahmin ATTACK"),
        ("İlk false negative (test sırası {})", is_fn, "gerçek ATTACK, tahmin NORMAL"),
    ]:
        position = int(mask.argmax())
        # Kaydı tek başına yeniden tahmin ettirip etiketini ham tablodan okuyoruz:
        # toplu tahminde bulduğumuz hata tek kayıtta da aynı mı çıkıyor?
        record = X_test.iloc[[position]]
        true_label = int(test_data["label"].iloc[position])
        prediction = int(pipeline.predict(record)[0])
        check(7, title.format(position), expected,
              f"gerçek {NAMES[true_label]}, tahmin {NAMES[prediction]}")
        # İnceleme için kaydın karar yolu çıkarılabiliyor mu? (en az bir soru olmalı)
        steps, leaf_text = explain_with_decision_tree(pipeline, record)
        assert len(steps) > 0

    # Türlere göre kaçan saldırıların toplamı, toplam FN sayısını vermeli.
    check(7, "Türlere göre kaçan saldırıların toplamı", int(is_fn.sum()),
          int(missed_attack_types(test_data, is_fn)["kacan"].sum()))


# ---------- Senaryo 8: kaydet ve geri yükle ----------
def test_save_and_load(X_test, y_test, tmp_path, monkeypatch, check):
    # monkeypatch: sadece bu test boyunca kayıt klasörünü geçici klasör yapıyor,
    # böylece gerçek model dosyalarımıza dokunmuyoruz.
    monkeypatch.setattr(train_models, "OUTPUT_DIR", tmp_path)
    sample, labels = X_test.head(2000), y_test.head(2000)
    # Bu küçük ağaç sadece kaydetme/yükleme denemesi için, projede kullanılmıyor.
    pipeline = build_pipeline(DecisionTreeClassifier(max_depth=3, random_state=42))
    pipeline.fit(sample, labels)

    train_models.save_model("deneme", pipeline)
    loaded = train_models.load_model("deneme")
    different = int((pipeline.predict(sample) != loaded.predict(sample)).sum())
    check(8, "Kaydedip yükleyince değişen tahmin sayısı", 0, different)


def test_saved_models_can_predict(X_test, check):
    for name in build_models():
        prediction = load_model(name).predict(X_test.head(100))
        check(8, f"{name} dosyadan yüklenip 100 kayıt tahmin ediyor", 100, len(prediction))


def test_missing_model_gives_clear_error():
    with pytest.raises(FileNotFoundError, match="Önce modelleri eğitin"):
        load_model("olmayan_model")
