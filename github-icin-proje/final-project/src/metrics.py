"""
metrics.py - Başarıyı ölçen fonksiyonlar

NE İŞE YARAR?
    Bir yaklaşımın (kurallar, bir model ya da hybrid sistem) tahminlerini doğru
    cevaplarla karşılaştırır ve başarı ölçütlerini (metric) hesaplar:
    Confusion Matrix, Accuracy, Precision, Recall, F1 ve False Positive Rate.

NEDEN VAR?
    Rule-based baseline, üç model ve hybrid sistem AYNI fonksiyonla ölçülmeli,
    yoksa karşılaştırma adil olmaz. Hesabı bir kere burada yazıyoruz, herkes
    buradan çağırıyor.

TEMEL KAVRAMLAR (pozitif sınıf = ATTACK)
    Her tahmin dört kutudan birine düşer:
      TP (True Positive)  : saldırıya "saldırı" dedik  -> doğru alarm
      TN (True Negative)  : normale "normal" dedik     -> doğru sessizlik
      FP (False Positive) : normale "saldırı" dedik    -> yanlış alarm
      FN (False Negative) : saldırıya "normal" dedik   -> kaçan saldırı
    Bu dört sayının tablosuna confusion matrix denir. Diğer bütün metric'ler
    bu dört sayıdan hesaplanır:

      Accuracy  = (TP + TN) / hepsi    Tahminlerin ne kadarı doğru?
      Precision = TP / (TP + FP)       "Saldırı" dediklerimizin ne kadarı gerçekten saldırı?
      Recall    = TP / (TP + FN)       Gerçek saldırıların ne kadarını yakaladık?
      F1        = 2 * Precision * Recall / (Precision + Recall)
                                       Precision ile recall'un ortak notu.
      FPR       = FP / (FP + TN)       Normal trafiğin ne kadarına yanlış alarm verdik?
                  (False Positive Rate)

    Bir IDS'te FN tehlikelidir (saldırı fark edilmeden geçer), FP ise yorucudur
    (güvenlik ekibi boş alarmlarla uğraşır). Accuracy bu ikisini ayırmaz,
    o yüzden tek başına accuracy'ye bakılmaz.

NASIL KULLANILIR?
    Başka bir dosyadan:
        from metrics import calculate_metrics
        result = calculate_metrics(y_true, y_pred)
    Küçük bir örnekle denemek için:
        python3 src/metrics.py
"""

import pandas as pd
from sklearn.metrics import confusion_matrix


def safe_divide(numerator, denominator):
    """Bölme yapar; payda 0 ise hata vermek yerine 0 döndürür."""
    # Örnek: hiç "saldırı" tahmini yoksa TP + FP = 0 olur ve precision
    # hesaplanamaz. Program çökmesin diye o durumda 0 kabul ediyoruz.
    if denominator == 0:
        return 0.0
    return numerator / denominator


def calculate_metrics(y_true, y_pred):
    """Doğru cevaplar (y_true) ile tahminleri (y_pred) karşılaştırıp metric'leri döndürür."""
    # confusion_matrix şu tabloyu verir (labels=[0, 1] sırayı sabitler):
    #                 tahmin 0   tahmin 1
    #   gerçek 0         TN         FP
    #   gerçek 1         FN         TP
    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1])
    # .ravel() tabloyu tek sıraya dizer: TN, FP, FN, TP.
    # int(...) ile normal Python sayısına çeviriyoruz (dosyaya yazarken lazım).
    tn, fp, fn, tp = [int(value) for value in matrix.ravel()]

    accuracy = safe_divide(tp + tn, tp + tn + fp + fn)
    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)
    f1 = safe_divide(2 * precision * recall, precision + recall)
    fpr = safe_divide(fp, fp + tn)

    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def build_comparison_table(results):
    """Yaklaşım adı -> metric sözlüğü şeklindeki sonuçları tek tabloya çevirir."""
    # orient="index": sözlüğün anahtarları (yaklaşım adları) satır olsun.
    return pd.DataFrame.from_dict(results, orient="index")


# Dosyayı doğrudan çalıştırınca elle sayılabilecek küçük bir örnekle dener.
if __name__ == "__main__":
    # 10 bağlantı: ilk 6'sı gerçekte saldırı (1), son 4'ü normal (0).
    y_true = [1, 1, 1, 1, 1, 1, 0, 0, 0, 0]
    # Tahminler: 6 saldırının 5'ini yakaladık (1 FN), 4 normalin 1'ine
    # yanlış alarm verdik (1 FP).
    y_pred = [1, 1, 1, 1, 1, 0, 1, 0, 0, 0]

    result = calculate_metrics(y_true, y_pred)
    print("Beklenen: TP 5, FN 1, FP 1, TN 3")
    print("Hesaplanan:", result)
    # Elle hesap: accuracy 8/10 = 0.8, precision 5/6 = 0.8333,
    # recall 5/6 = 0.8333, f1 = 0.8333, fpr 1/4 = 0.25
