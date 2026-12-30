"""
error_analysis.py - Modellerin yanlış yaptığı kayıtları inceleyen dosya

NE İŞE YARAR?
    Üç modelin her biri için test verisinden:
      - bir false positive (FP): normal bağlantıya "saldırı" denmiş kayıt
      - bir false negative (FN): saldırıya "normal" denmiş kayıt
    bulur ve gösterir. Ayrıca kaçan saldırıların hangi türden olduğunu sayar.

NEDEN VAR?
    Accuracy gibi sayılar modelin NE KADAR yanıldığını söyler, NEREDE
    yanıldığını söylemez. Yanlış yapılan kayda bakınca modelin neye aldandığını
    görebiliyoruz. Bunun için kaydın değerlerini, train verisindeki tipik
    normal ve tipik saldırı değerlerinin yanına koyuyoruz: kayıt hangisine
    benziyorsa model büyük ihtimalle o yüzden öyle karar vermiştir.
    Bu tablo her hatayı açıklamaz: bir kayıt tipik saldırıya benzediği halde
    model NORMAL diyebilir. Decision Tree'de asıl sebebi karar yolu gösterir,
    o yüzden Decision Tree'nin örneklerinde karar yolunu da yazdırıyoruz.

attack_cat HAKKINDA NOT
    attack_cat (saldırının türü) modele girdi olarak HİÇ verilmiyor.
    Burada sadece tahmin yapıldıktan sonra "kaçırdığımız saldırı hangi
    türdenmiş" diye bakmak için kullanıyoruz. Bu data leakage değildir,
    çünkü modelin kararını etkilemiyor.

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/error_analysis.py
"""

import pandas as pd

from data_loader import load_test, load_train, split_features_and_label
from explain import explain_with_decision_tree
from features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, SELECTED_FEATURES
from train_models import build_models, load_model


def typical_values(train):
    """Train verisinde her feature'ın tipik normal ve tipik saldırı değerini çıkarır."""
    normal = train[train["label"] == 0]
    attack = train[train["label"] == 1]

    table = pd.DataFrame(index=SELECTED_FEATURES, columns=["tipik_normal", "tipik_saldiri"])
    # Sayı olan feature'lar için tipik değer = median (ortadaki değer).
    for name in NUMERIC_FEATURES:
        table.loc[name, "tipik_normal"] = normal[name].median()
        table.loc[name, "tipik_saldiri"] = attack[name].median()
    # Yazı olan feature'lar için tipik değer = en sık görülen kategori (mode).
    for name in CATEGORICAL_FEATURES:
        table.loc[name, "tipik_normal"] = normal[name].mode()[0]
        table.loc[name, "tipik_saldiri"] = attack[name].mode()[0]
    return table


def show_error(title, test, position, probability, typical):
    """Yanlış sınıflandırılmış tek bir kaydı tipik değerlerle yan yana yazdırır."""
    record = test.iloc[position]
    table = typical.copy()
    # Kaydın kendi değerlerini tablonun en başına kolon olarak ekliyoruz.
    table.insert(0, "bu_kayit", record[SELECTED_FEATURES])

    print(title, f"(test verisindeki sıra numarası: {position})")
    print(table.to_string())
    print("Kaydın gerçek türü (attack_cat):", record["attack_cat"])
    print(f"Modelin verdiği ATTACK olasılığı: {probability:.3f}")


def show_decision_path(pipeline, record):
    """Decision Tree'nin tek bir kayıt için sorduğu soruları yazdırır."""
    # Fonksiyon explain.py'dan geliyor: kaydın ağaçta geçtiği soruları verir.
    steps, leaf_text = explain_with_decision_tree(pipeline, record)
    print(f"Decision Tree karar yolu ({len(steps)} soru):")
    for number, step in enumerate(steps, start=1):
        print(f"  {number:>2}. {step}")
    print(" ", leaf_text)


def missed_attack_types(test, is_fn):
    """Saldırı türlerine göre: toplam kaç saldırı var, kaçı kaçmış?"""
    attacks = test[test["label"] == 1]
    table = pd.DataFrame({
        "toplam": attacks["attack_cat"].value_counts(),
        "kacan": test[is_fn]["attack_cat"].value_counts(),
    })
    # Hiç kaçmayan türlerde "kacan" boş kalır, onu 0 yapıyoruz.
    table["kacan"] = table["kacan"].fillna(0).astype(int)
    table["kacirma_orani"] = (table["kacan"] / table["toplam"]).round(4)
    return table.sort_values("kacan", ascending=False)


if __name__ == "__main__":
    train = load_train()
    test = load_test()
    X_test, y_test = split_features_and_label(test)

    # Tipik değerler train verisinden hesaplanıyor, test verisinden değil.
    typical = typical_values(train)

    for name in build_models():
        pipeline = load_model(name)
        predictions = pipeline.predict(X_test)
        probabilities = pipeline.predict_proba(X_test)[:, 1]

        # FP: tahmin saldırı (1) ama gerçek normal (0).
        is_fp = ((predictions == 1) & (y_test == 0)).to_numpy()
        # FN: tahmin normal (0) ama gerçek saldırı (1).
        is_fn = ((predictions == 0) & (y_test == 1)).to_numpy()

        print("=" * 70)
        print(f"MODEL: {name}  |  false positive: {is_fp.sum()}  |  false negative: {is_fn.sum()}")
        print("=" * 70)

        # Elle "güzel" örnek seçmemek için kural basit: listedeki ilk FP ve ilk FN.
        # argmax, True olan ilk satırın sırasını verir. Hiç hata yoksa
        # gösterecek kayıt da yoktur, o yüzden önce sayıya bakıyoruz.
        if is_fp.sum() > 0:
            first_fp = int(is_fp.argmax())
            show_error("FALSE POSITIVE örneği", test, first_fp, probabilities[first_fp], typical)
            if name == "decision_tree":
                show_decision_path(pipeline, X_test.iloc[[first_fp]])
            print()
        if is_fn.sum() > 0:
            first_fn = int(is_fn.argmax())
            show_error("FALSE NEGATIVE örneği", test, first_fn, probabilities[first_fn], typical)
            if name == "decision_tree":
                show_decision_path(pipeline, X_test.iloc[[first_fn]])
            print()
        print("Kaçan saldırıların türlere dağılımı:")
        print(missed_attack_types(test, is_fn).to_string())
        print()
