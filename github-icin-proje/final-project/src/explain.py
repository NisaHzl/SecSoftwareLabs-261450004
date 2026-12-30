"""
explain.py - Modelin kararlarını açıklayan dosya (Explainable AI, XAI)

NE İŞE YARAR?
    İki açıklama üretir:
      1. Genel açıklama (feature importance): Random Forest karar verirken en
         çok hangi feature'lara dayanıyor?
      2. Tekil açıklama (decision path): test verisinden bir NORMAL ve bir
         ATTACK kaydı için Decision Tree hangi soruları sorup o karara vardı?

NEDEN VAR?
    Bir IDS "bu bağlantı saldırı" demekle kalmamalı, nedenini de
    gösterebilmeli; yoksa güvenlik ekibi alarma güvenemez.

İKİ AÇIKLAMA NEDEN AYRI?
    Feature importance modelin GENEL eğilimini gösterir: eğitim sırasında,
    yani sadece train parçasında, hangi feature işe yaramış (validation ve
    test verisi bu hesaba girmez). Tek bir bağlantı için "neden saldırı dedin"
    sorusunu cevaplamaz. O soruyu decision path cevaplar: o kaydın ağaçta
    geçtiği soruları tek tek gösterir.
    Tekil açıklama için Decision Tree kullanıyoruz, çünkü tek bir ağacın
    yolu okunabilir. Random Forest 100 ağacın oylaması olduğu için tek bir
    yolu yoktur.

DİKKAT: IMPORTANCE NEDEN-SONUÇ DEĞİLDİR
    Bir feature'ın önemli çıkması "bu feature saldırıya sebep oluyor" demek
    değildir. Sadece "bu veri setinde saldırıyla normali ayırmaya yaradı"
    demektir. Örneğin sttl (TTL değeri) en önemli feature çıkıyor. Bunun
    sebebi büyük ihtimalle veri setinin üretildiği laboratuvar ağı: train
    verisinde saldırıların %99,7'si sttl 62 ya da üstüyle gelmiş. TTL bir
    saldırının özelliği değil, paketin geldiği makinenin ve yolun özelliği;
    başka bir ağda aynı ipucu işe yaramayabilir.

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/explain.py
"""

import pandas as pd

from data_loader import LABEL_NAMES, load_test, split_features_and_label
from features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, SELECTED_FEATURES
from train_models import load_model


def original_feature_name(column_name):
    """One-Hot Encoding'in açtığı kolonun hangi feature'dan geldiğini bulur.

    Örnek: "state_INT" -> "state", "service_http" -> "service", "sttl" -> "sttl"
    """
    for feature in CATEGORICAL_FEATURES:
        if column_name.startswith(feature + "_"):
            return feature
    return column_name


def get_feature_importance(pipeline):
    """Ağaç tabanlı bir modelin feature importance değerlerini döndürür.

    İki tablo verir:
      - kolon bazında: preprocessing sonrası 27 kolonun her biri
      - feature bazında: One-Hot kolonları toplanıp 9 feature'a indirilmiş hali
    """
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]

    # feature_importances_: modelin her kolona verdiği önem. Toplamları 1 eder.
    # Bir kolon ağaçlardaki sorularda saldırı ile normali ne kadar iyi
    # ayırdıysa o kadar yüksek pay alır.
    by_column = pd.Series(
        model.feature_importances_,
        index=preprocessor.get_feature_names_out(),
    ).sort_values(ascending=False)

    # state_FIN, state_INT... gibi kolonları tek bir "state" satırında topluyoruz.
    by_feature = by_column.groupby(original_feature_name).sum()
    by_feature = by_feature.sort_values(ascending=False)
    return by_column, by_feature


def explain_with_decision_tree(pipeline, record):
    """Decision Tree'nin tek bir kayıt için izlediği karar yolunu açıklar.

    record: tek satırlık tablo (ham kolonlarla).
    Döndürdüğü şey: (yoldaki adımların listesi, yaprak hakkında açıklama)
    """
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]
    column_names = preprocessor.get_feature_names_out()

    # Ağaç ham veriyi değil, preprocessing'den geçmiş halini görüyor.
    transformed = preprocessor.transform(record)

    # Scaling'i geri almak için scaler'ın train parçasından öğrendiği
    # ortalama (mean_) ve standard deviation (scale_) değerleri lazım.
    scaler = preprocessor.named_transformers_["numeric"]

    # tree_: eğitilmiş ağacın iç yapısı. Her düğümde (node) bir soru var:
    # "şu kolonun değeri şu eşikten küçük ya da eşit mi?"
    tree = model.tree_
    # decision_path: bu kaydın kökten yaprağa kadar geçtiği düğümler.
    visited_nodes = model.decision_path(transformed).indices

    steps = []
    for node in visited_nodes:
        # Yaprak (leaf) düğümde soru yoktur, karar vardır. Yaprakta sol ve sağ
        # çocuk aynı değeri (-1) taşır.
        if tree.children_left[node] == tree.children_right[node]:
            leaf = node
            continue

        column = tree.feature[node]
        name = column_names[column]
        threshold = tree.threshold[node]
        value = transformed[0, column]
        # Değer eşikten küçük ya da eşitse ağaç sola, büyükse sağa gider.
        # Yönü kendimiz hesaplamıyoruz, ağacın gerçekten gittiği yola bakıyoruz:
        # sol çocuk düğüm yolun üzerindeyse ağaç sola gitmiştir. (Ağaç sayıları
        # daha az basamakla karşılaştırıyor; değer tam eşiğin üstündeyken kendi
        # "value <= threshold" hesabımız ağaçla ters düşebiliyor.)
        went_left = tree.children_left[node] in visited_nodes

        if name in NUMERIC_FEATURES:
            # Ağaç scaling uygulanmış sayıları görüyor (örneğin sttl = 0.72).
            # Okunabilsin diye değeri ve eşiği gerçek birimine geri çeviriyoruz:
            # gerçek değer = scaled değer * standard deviation + ortalama
            position = NUMERIC_FEATURES.index(name)
            threshold = threshold * scaler.scale_[position] + scaler.mean_[position]
            value = value * scaler.scale_[position] + scaler.mean_[position]
            sign = "<=" if went_left else ">"
            # :.6g sayıyı en fazla 6 anlamlı basamakla yazar.
            value_text = f"{value:.6g}"
            threshold_text = f"{threshold:.6g}"
            step = f"{name} = {value_text}  {sign}  {threshold_text}"
            if value_text == threshold_text:
                # Nadir durum: değer tam eşiğin üstüne denk gelmiş (örneğin eşik
                # 194 ile 198'in ortası olan 196, kaydın değeri de 196). Yönü
                # ağacın yuvarlaması belirliyor, o yüzden satır tuhaf görünür.
                step += "  (değer tam eşikte, yönü ağacın yuvarlaması belirledi)"
            steps.append(step)
        else:
            # One-Hot kolonu sadece 0 ya da 1 olur, eşik hep 0.5'tir.
            # Yani soru aslında "bu kategori mi?" sorusudur.
            answer = "hayır" if went_left else "evet"
            steps.append(f"{name} mi?  {answer}")

    # Yaprakta train parçasından kaç kayıt toplanmış ve ne kadarı saldırı?
    sample_count = tree.n_node_samples[leaf]
    attack_share = tree.value[leaf][0][1]
    leaf_text = (
        f"Yaprak: train parçasından {sample_count} kayıt bu yaprağa düşmüş, "
        f"%{attack_share * 100:.1f}'i ATTACK."
    )
    return steps, leaf_text


def print_single_explanation(pipeline, X, y, row_position):
    """Verilen sıradaki test kaydı için tahmini, gerçeği ve karar yolunu yazdırır."""
    # iloc[[n]]: n. satırı tek satırlık tablo olarak al (çift köşeli parantez
    # tablo olarak kalmasını sağlar).
    record = X.iloc[[row_position]]
    true_label = int(y.iloc[row_position])
    prediction = int(pipeline.predict(record)[0])
    probability = pipeline.predict_proba(record)[0][1]

    print("Kaydın feature değerleri:")
    print(record[SELECTED_FEATURES].iloc[0].to_string())
    print("Gerçek etiket   :", LABEL_NAMES[true_label])
    print("Modelin tahmini :", LABEL_NAMES[prediction], f"(ATTACK olasılığı {probability:.3f})")
    print("Tahmin doğru mu :", "evet" if prediction == true_label else "hayır")

    steps, leaf_text = explain_with_decision_tree(pipeline, record)
    print(f"Karar yolu ({len(steps)} soru):")
    for number, step in enumerate(steps, start=1):
        print(f"  {number:>2}. {step}")
    print(" ", leaf_text)


if __name__ == "__main__":
    print("=== 1. GENEL AÇIKLAMA: Random Forest feature importance ===")
    by_column, by_feature = get_feature_importance(load_model("random_forest"))
    print("9 feature'ın önemi (One-Hot kolonları toplanmış):")
    # .round(4): okunması kolay olsun diye 4 basamağa yuvarlayarak yazdırıyoruz.
    print(by_feature.round(4).to_string())
    print()
    print("Preprocessing sonrası kolonlar içinde ilk 10:")
    print(by_column.head(10).round(4).to_string())
    print()
    print("Not: importance neden-sonuç göstermez, sadece bu veri setinde")
    print("hangi feature'ın ayırmaya yaradığını gösterir.")

    # Tekil açıklama için test verisinden kayıt seçiyoruz. Elle "güzel" örnek
    # seçmemek için kural basit: testteki ilk NORMAL ve ilk ATTACK kaydı.
    X_test, y_test = split_features_and_label(load_test())
    decision_tree = load_model("decision_tree")
    first_normal = int((y_test == 0).to_numpy().argmax())
    first_attack = int((y_test == 1).to_numpy().argmax())

    print()
    print("=== 2. TEKİL AÇIKLAMA: bir NORMAL test kaydı (Decision Tree) ===")
    print_single_explanation(decision_tree, X_test, y_test, first_normal)

    print()
    print("=== 3. TEKİL AÇIKLAMA: bir ATTACK test kaydı (Decision Tree) ===")
    print_single_explanation(decision_tree, X_test, y_test, first_attack)
