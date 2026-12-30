"""
hybrid.py - Kurallar ile ML modelini birleştiren karar mekanizması
            (hybrid decision engine)

NE İŞE YARAR?
    Rule-based IDS'in çıktısını ve validation'da seçilen modelin (Random
    Forest) çıktısını birleştirip tek bir nihai karar üretir: NORMAL ya da
    ATTACK. Kararla birlikte sebebini de yazar: hangi kural tetiklendi,
    model ne dedi.

KARAR MANTIĞI
    Kısaca: model karar verir. Model "NORMAL" deyip emin değilse ve
    kurallardan biri tetiklendiyse alarm veririz. Kural tek başına, modelin
    emin olduğu bir NORMAL kararını bozamaz.

      1. ATTACK olasılığı 0.5'ten büyük                      -> ATTACK
         (model saldırı diyor, kurala bakmaya gerek yok)
      2. olasılık 0.3 ile 0.5 arası VE bir kural tetiklendi  -> ATTACK
         (model normal diyor ama emin değil, kural şüpheyi destekliyor)
      3. olasılık 0.3'ten küçük VE bir kural tetiklendi      -> NORMAL
         (model emin, kural tek başına yetmez)
      4. hiçbir kural tetiklenmedi, model de normal diyor    -> NORMAL

NEDEN BÖYLE?
    Proje dokümanındaki örnek politika "ikisinden biri ATTACK derse ATTACK"
    (plain OR). Validation'da denedik: model tek başına 579 saldırı kaçırıyor,
    plain OR sadece 1 saldırı kaçırıyor; ama yanlış alarm 846'dan 2484'e
    çıkıyor, çünkü kuralların bütün yanlış alarmları da sisteme giriyor.
    Öte yandan modelin kaçırdığı 579 saldırının 578'inde bir kural
    tetiklenmiş. Yani kural işe yarar bir ipucu, ama tek başına güvenilir
    değil. Bu yüzden kurala sadece modelin kararsız kaldığı yerde söz veriyoruz.

EŞİKLER (THRESHOLD) NEREDEN GELDİ?
    ML_THRESHOLD = 0.5: ayarlanmadı, modelin kendi karar çizgisi.
    UNSURE_THRESHOLD = 0.3: sadece validation parçasıyla seçildi.
      Bu eşiği düşürdükçe daha çok saldırı yakalanıyor ama yanlış alarm da
      artıyor. Kabulümüz: bir saldırıyı kaçırmak, iki yanlış alarm kadar kötü.
      Fazladan yakalanan her saldırı için 2'den az yanlış alarm ödediğimiz
      sürece eşiği düşürdük:
        0.5 -> 0.4 : yakalanan saldırı başına 0.99 yanlış alarm  (devam)
        0.4 -> 0.3 : yakalanan saldırı başına 1.42 yanlış alarm  (devam)
        0.3 -> 0.2 : yakalanan saldırı başına 2.90 yanlış alarm  (dur)
      Bu tablo dosyayı çalıştırınca yeniden üretiliyor.

SONUÇ BİR TAKAS (validation sayıları)
    Modele göre kaçan saldırı 579'dan 246'ya iniyor (recall 0.9757 -> 0.9897),
    yanlış alarm 846'dan 1240'a çıkıyor (FPR 0.0755 -> 0.1107). F1 neredeyse
    aynı kalıyor (0.9703 -> 0.9695). Yani hybrid modelden "daha iyi" değil;
    daha az saldırı kaçırmak için daha çok yanlış alarmı kabul eden bilinçli
    bir tercih.

DÜRÜST NOT (BİLİNEN SINIRLILIK)
    Bu hybrid, modelin eşiğini kurallar olmadan 0.3'e indirmekle neredeyse
    aynı kararları veriyor (validation'daki 35.069 satırın sadece 2'sinde
    fark var). Sebebi: olasılığın 0.3 ile 0.5 arasında olduğu satırların
    neredeyse hepsinde zaten bir kural tetikleniyor. Kurallar dbytes, spkts,
    sttl ve state'e bakıyor; spkts hariç hepsini model de zaten görüyor
    (spkts 9 feature'ın içinde yok). Yani kurallar ek
    doğruluk getirmiyor. Getirdikleri şey açıklama: hybrid'in modele ek olarak
    verdiği her alarmın yanında hangi kuralın tetiklendiği yazıyor.

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/hybrid.py
    (Sadece validation parçasını kullanır, test verisine dokunmaz.)
"""

import pandas as pd

from data_loader import load_train, split_features_and_label
from metrics import build_comparison_table, calculate_metrics
from preprocessing import split_train_validation
from rules import predict_with_rules, rule_r1_no_reply, rule_r2_unusual_ttl
from train_models import load_best_model_name, load_model

# Modelin kendi karar çizgisi: ATTACK olasılığı bundan büyükse model "ATTACK" der.
ML_THRESHOLD = 0.5

# Olasılık bu değer ile ML_THRESHOLD arasındaysa model "NORMAL" diyor ama
# emin değil sayıyoruz. Validation parçasıyla seçildi (yukarıdaki açıklamaya bakın).
UNSURE_THRESHOLD = 0.3


def fired_rule_names(r1_fired, r2_fired):
    """Tetiklenen kuralların adını yazı olarak verir (sebep cümlesinde kullanılır)."""
    names = []
    if r1_fired:
        names.append("R1 (cevapsız bağlantı)")
    if r2_fired:
        names.append("R2 (alışılmadık TTL)")
    return " ve ".join(names)


def hybrid_decision(r1_fired, r2_fired, ml_probability, unsure_threshold=UNSURE_THRESHOLD):
    """TEK bir kayıt için nihai kararı ve sebebini döndürür.

    r1_fired, r2_fired : kurallar tetiklendi mi (True / False)
    ml_probability     : modelin verdiği ATTACK olasılığı (0 ile 1 arası)
    Döndürdüğü şey     : (karar, sebep) -> karar 1 = ATTACK, 0 = NORMAL
    """
    # Olasılığı 4 basamağa yuvarlıyoruz. Böylece ekranda gösterdiğimiz sayı ile
    # karar verirken kullandığımız sayı aynı olur (0.29999999 gibi değerler
    # kafa karıştırmaz).
    probability = round(float(ml_probability), 4)
    rule_fired = r1_fired or r2_fired
    rules = fired_rule_names(r1_fired, r2_fired)

    if probability > ML_THRESHOLD:
        # 1) Model saldırı diyor. Kural tetiklense de tetiklenmese de ATTACK.
        if rule_fired:
            rule_text = f"Tetiklenen kural: {rules}."
        else:
            rule_text = "Hiçbir kural tetiklenmedi."
        return 1, f"ML modeli ATTACK dedi (olasılık {probability}). {rule_text}"

    elif rule_fired and probability >= unsure_threshold:
        # 2) Model normal diyor ama emin değil, üstüne bir kural da tetiklendi.
        return 1, (
            f"ML modeli NORMAL dedi ama emin değil (olasılık {probability}) "
            f"ve {rules} tetiklendi; şüpheli bulundu."
        )

    elif rule_fired:
        # 3) Kural tetiklendi ama model normal olduğundan emin.
        return 0, (
            f"{rules} tetiklendi ama ML modeli NORMAL olduğundan emin "
            f"(olasılık {probability}); kural tek başına yeterli sayılmadı."
        )

    else:
        # 4) Ne kural tetiklendi ne de model saldırı dedi.
        return 0, f"Hiçbir kural tetiklenmedi ve ML modeli NORMAL dedi (olasılık {probability})."


def predict_hybrid(data, pipeline, unsure_threshold=UNSURE_THRESHOLD):
    """Tablodaki HER satır için hybrid kararı döndürür: 1 = ATTACK, 0 = NORMAL.

    data: modelin 9 feature'ına ek olarak spkts kolonunu da içermeli
    (R1 kuralı spkts'ye bakıyor).
    """
    r1 = rule_r1_no_reply(data)
    r2 = rule_r2_unusual_ttl(data)
    # predict_proba her satır için iki olasılık verir: [NORMAL, ATTACK].
    # [:, 1] ile ikinci kolonu, yani ATTACK olasılığını alıyoruz.
    probabilities = pipeline.predict_proba(data)[:, 1]

    # Her satır için yukarıdaki tek kayıtlık fonksiyonu çağırıyoruz. Böylece
    # karar mantığı tek bir yerde duruyor; API de aynı fonksiyonu kullanacak.
    decisions = []
    for r1_fired, r2_fired, probability in zip(r1, r2, probabilities):
        decision, reason = hybrid_decision(r1_fired, r2_fired, probability, unsure_threshold)
        decisions.append(decision)
    return pd.Series(decisions, index=data.index)


# Dosyayı doğrudan çalıştırınca hybrid kararın VALIDATION parçasında ne yaptığını
# ve UNSURE_THRESHOLD değerinin nereden geldiğini gösterir.
if __name__ == "__main__":
    X_all, y_all = split_features_and_label(load_train())
    X_train, X_val, y_train, y_val = split_train_validation(X_all, y_all)

    best_model_name = load_best_model_name()
    pipeline = load_model(best_model_name)

    rule_prediction = predict_with_rules(X_val)
    ml_prediction = pd.Series(pipeline.predict(X_val), index=X_val.index)
    probabilities = pipeline.predict_proba(X_val)[:, 1]
    hybrid_prediction = predict_hybrid(X_val, pipeline)
    # Plain OR: kural ya da model, biri ATTACK derse ATTACK.
    plain_or = ((rule_prediction == 1) | (ml_prediction == 1)).astype(int)

    print("=== 1. VALIDATION'DA KARŞILAŞTIRMA ===")
    results = {
        "rule_based": calculate_metrics(y_val, rule_prediction),
        best_model_name: calculate_metrics(y_val, ml_prediction),
        "plain_or": calculate_metrics(y_val, plain_or),
        "hybrid": calculate_metrics(y_val, hybrid_prediction),
    }
    print(build_comparison_table(results).to_string())

    print()
    print("=== 2. UNSURE_THRESHOLD DENEMESİ ===")
    # Eşiği adım adım düşürüyoruz. Her adımda: fazladan kaç saldırı yakalandı,
    # fazladan kaç yanlış alarm geldi, saldırı başına kaç yanlış alarm ödedik?
    previous = results[best_model_name]   # eşik 0.5 = modelin kendisi
    rows = {}
    for threshold in [0.4, 0.3, 0.2, 0.1]:
        result = calculate_metrics(y_val, predict_hybrid(X_val, pipeline, threshold))
        extra_caught = previous["fn"] - result["fn"]
        extra_alarms = result["fp"] - previous["fp"]
        rows[threshold] = {
            "fn": result["fn"],
            "fp": result["fp"],
            "recall": result["recall"],
            "fpr": result["fpr"],
            "f1": result["f1"],
            "ek_yakalanan_saldiri": extra_caught,
            "ek_yanlis_alarm": extra_alarms,
            "saldiri_basina_alarm": round(extra_alarms / extra_caught, 2),
        }
        previous = result
    threshold_table = pd.DataFrame.from_dict(rows, orient="index")
    threshold_table.index.name = "unsure_threshold"
    print(threshold_table.to_string())

    print()
    print("=== 3. KURALLAR NE KADAR İŞE KARIŞIYOR? ===")
    missed_by_model = (ml_prediction == 0) & (y_val == 1)
    print("Modelin kaçırdığı saldırı:", missed_by_model.sum(),
          "| bunların kaçında bir kural tetiklenmiş:",
          (rule_prediction[missed_by_model] == 1).sum())

    escalated = (hybrid_prediction == 1) & (ml_prediction == 0)
    print("Model NORMAL deyip hybrid'in ATTACK'a çevirdiği satır:", escalated.sum(),
          "| gerçekten saldırı olan:", y_val[escalated].sum())

    ignored = (rule_prediction == 1) & (hybrid_prediction == 0)
    print("Kural tetiklendiği halde hybrid'in NORMAL dediği satır:", ignored.sum(),
          "| gerçekten saldırı olan:", y_val[ignored].sum())

    # Kontrol: kuralları hiç kullanmadan sadece modelin eşiğini 0.3'e indirsek?
    threshold_only = (probabilities >= UNSURE_THRESHOLD).astype(int)
    print("Kuralsız, sadece eşiği 0.3 yapınca hybrid'den farklı çıkan satır:",
          (threshold_only != hybrid_prediction).sum(), "/", len(X_val))
