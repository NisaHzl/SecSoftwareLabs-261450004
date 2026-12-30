"""
preprocessing.py - Veriyi modelin anlayacağı hale getiren dosya

NE İŞE YARAR?
    İki iş yapar:
      1. Train verisini ikiye böler: train parçası (%80) ve validation
         parçası (%20).
      2. Preprocessor'ı kurar. Preprocessor, seçtiğimiz 9 feature'ı modelin
         anlayacağı sayılara çevirir:
           - numerical feature'lar   -> scaling  (StandardScaler)
           - categorical feature'lar -> encoding (One-Hot Encoding)

NEDEN VAR?
    Model sadece sayıdan anlar; "FIN" ya da "http" gibi yazıları okuyamaz.
    Sayıların ölçeği de birbirinden çok farklı: sbytes 12 milyona kadar
    çıkıyor, dur en fazla 60. Ölçekler bu kadar farklı olunca Logistic
    Regression zor öğrenir, o yüzden hepsini aynı ölçeğe getiriyoruz.
    (Decision Tree ve Random Forest scaling'e ihtiyaç duymaz ama zarar da
    görmez. Üç model de aynı preprocessing'den geçsin diye hepsine uyguluyoruz.)

    Validation parçası neden var? Hangi modelin daha iyi olduğuna test
    verisine bakarak karar vermek yasak; test verisi en sonda başarıyı ölçmek
    için duruyor. O yüzden train'in %20'sini kenara ayırıyoruz ve modelleri
    onunla karşılaştırıyoruz. Bu %20 eğitimde hiç kullanılmıyor.

EN ÖNEMLİ KURAL
    Preprocessor sadece train parçasından öğrenir (fit). Validation ve test
    verisi sadece dönüştürülür (transform). Ortalamayı ya da kategori
    listesini validation/test verisinden öğrenirsek o verinin bilgisi eğitime
    sızmış olur. Buna data leakage denir.

NASIL KULLANILIR?
    Başka bir dosyadan:
        from preprocessing import build_preprocessor, split_train_validation
    Ne yaptığını adım adım görmek için:
        python3 src/preprocessing.py
"""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from data_loader import load_train, split_features_and_label
from features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, SELECTED_FEATURES

# Train verisinin ne kadarı validation için ayrılacak (0.2 = %20).
VALIDATION_SIZE = 0.2

# Bölme işlemi rastgele yapılıyor. Bu sayıyı sabit tutunca her çalıştırmada
# aynı satırlar aynı parçaya düşer, yani sonuçlar her seferinde aynı çıkar.
RANDOM_STATE = 42


def check_data(X):
    """Seçtiğimiz feature'larda eksik ya da geçersiz değer var mı diye bakar."""
    # 1) Seçtiğimiz 9 kolonun hepsi tabloda var mı?
    missing_columns = [name for name in SELECTED_FEATURES if name not in X.columns]
    if missing_columns:
        raise ValueError(f"Veride şu feature'lar yok: {missing_columns}")

    # 2) Boş (missing) hücre var mı? .isnull() boş hücreleri işaretler,
    #    iki kere .sum() hepsini sayar.
    missing_count = X[SELECTED_FEATURES].isnull().sum().sum()
    if missing_count > 0:
        raise ValueError(f"Seçilen feature'larda {missing_count} eksik değer var.")

    # 3) Negatif sayı var mı? Süre, bayt, TTL ve bağlantı sayısı eksi olamaz,
    #    eksi bir değer varsa veri bozuk demektir.
    negative_count = (X[NUMERIC_FEATURES] < 0).sum().sum()
    if negative_count > 0:
        raise ValueError(f"Sayısal feature'larda {negative_count} negatif değer var.")


def split_train_validation(X, y):
    """Train verisini train parçası (%80) ve validation parçası (%20) olarak böler."""
    # stratify=y: saldırı/normal oranı iki parçada da aynı kalsın demek.
    # Yazmasaydık şans eseri bir parçaya daha çok saldırı düşebilirdi.
    X_train, X_val, y_train, y_val = train_test_split(
        X,
        y,
        test_size=VALIDATION_SIZE,
        stratify=y,
        random_state=RANDOM_STATE,
    )
    return X_train, X_val, y_train, y_val


def build_preprocessor():
    """Preprocessor'ı kurar. Döndürdüğü şey henüz hiçbir şey öğrenmemiştir (fit edilmemiştir)."""
    # StandardScaler: her kolondan o kolonun ortalamasını çıkarır ve standard
    # deviation'ına (standart sapma) böler. Sonuçta her kolonun ortalaması 0,
    # standard deviation'ı 1 olur; hepsi aynı ölçeğe gelir.
    scaler = StandardScaler()

    # OneHotEncoder: her kategori için ayrı bir kolon açar. Örneğin state için
    # state_FIN, state_INT, state_CON... Satırın kategorisi hangisiyse o kolon 1,
    # diğerleri 0 olur.
    #   handle_unknown="ignore": train'de hiç görmediği bir kategori gelirse
    #       hata verme, o feature'ın bütün kolonlarını 0 yap.
    #   sparse_output=False: sonucu sıkıştırılmış halde değil, normal bir sayı
    #       tablosu olarak ver (ekrana basıp incelemesi kolay).
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)

    # ColumnTransformer: hangi kolona hangi işlemin yapılacağını söyler.
    # Listede adı geçmeyen kolonlar atılır, yani X'teki 42 kolondan sadece
    # bizim seçtiğimiz 9 feature modele gider.
    #   verbose_feature_names_out=False: yeni kolon adları kısa olsun
    #       ("numeric__dur" yerine "dur").
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", scaler, NUMERIC_FEATURES),
            ("categorical", encoder, CATEGORICAL_FEATURES),
        ],
        verbose_feature_names_out=False,
    )
    return preprocessor


# Dosyayı doğrudan çalıştırınca preprocessing'in ne yaptığını adım adım gösterir.
if __name__ == "__main__":
    pd.set_option("display.float_format", "{:.3f}".format)
    # Tabloları ekrana basarken kolonları "..." ile kırpma, hepsini göster.
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)

    X_all, y_all = split_features_and_label(load_train())
    check_data(X_all)

    print("=== 1. TRAIN / VALIDATION SPLIT ===")
    X_train, X_val, y_train, y_val = split_train_validation(X_all, y_all)
    print("Train parçası      :", X_train.shape, "saldırı oranı:", round(y_train.mean(), 4))
    print("Validation parçası :", X_val.shape, "saldırı oranı:", round(y_val.mean(), 4))

    print()
    print("=== 2. FIT (sadece train parçası) ve TRANSFORM ===")
    preprocessor = build_preprocessor()
    # fit: ortalamaları, standard deviation'ları ve kategori listelerini
    # SADECE train parçasından öğren.
    preprocessor.fit(X_train)
    # transform: öğrendiklerini kullanarak veriyi dönüştür. Validation parçası
    # da train parçasından öğrenilen değerlerle dönüştürülüyor.
    X_train_ready = preprocessor.transform(X_train)
    X_val_ready = preprocessor.transform(X_val)

    # Sonuç isimsiz bir sayı tablosu. İncelemek kolay olsun diye yeni kolon
    # adlarıyla birlikte tekrar DataFrame'e çeviriyoruz.
    new_names = preprocessor.get_feature_names_out()
    X_train_ready = pd.DataFrame(X_train_ready, columns=new_names)
    X_val_ready = pd.DataFrame(X_val_ready, columns=new_names)
    print("Train parçası      :", X_train.shape, "->", X_train_ready.shape)
    print("Validation parçası :", X_val.shape, "->", X_val_ready.shape)

    print()
    print("=== 3. SCALING: numerical feature'ların önceki ve sonraki hali ===")
    scaling_table = pd.DataFrame({
        "once_ortalama": X_train[NUMERIC_FEATURES].mean(),
        "once_std": X_train[NUMERIC_FEATURES].std(),
        "sonra_ortalama": X_train_ready[NUMERIC_FEATURES].mean(),
        "sonra_std": X_train_ready[NUMERIC_FEATURES].std(),
        # Validation'da tam 0 çıkmaz, çünkü ortalama validation'dan öğrenilmedi.
        "validation_ortalama": X_val_ready[NUMERIC_FEATURES].mean(),
    })
    print(scaling_table)

    print()
    print("=== 4. ENCODING: One-Hot Encoding'in açtığı yeni kolonlar ===")
    encoded_names = [name for name in new_names if name not in NUMERIC_FEATURES]
    print(len(encoded_names), "kolon:", encoded_names)

    print()
    print("=== 5. TEK BİR SATIRIN ÖNCEKİ VE SONRAKİ HALİ ===")
    print("Önce:")
    print(X_train[SELECTED_FEATURES].iloc[0].to_string())
    print("Sonra (sadece 0 olmayan kolonlar):")
    first_row = X_train_ready.iloc[0]
    print(first_row[first_row != 0].to_string())

    print()
    print("=== 6. TRAIN PARÇASINDA HİÇ GÖRÜLMEYEN KATEGORİ ===")
    seen_states = set(X_train["state"])
    unseen_states = sorted(set(X_val["state"]) - seen_states)
    print("Validation'da olup train parçasında olmayan state değerleri:", unseen_states)
    # Bu satırlarda state kolonlarının hepsi 0 olmalı (handle_unknown="ignore").
    state_columns = [name for name in new_names if name.startswith("state_")]
    is_unseen = (~X_val["state"].isin(seen_states)).to_numpy()
    print("Bu satırlarda state kolonlarının toplamı:",
          X_val_ready.loc[is_unseen, state_columns].sum(axis=1).tolist())
