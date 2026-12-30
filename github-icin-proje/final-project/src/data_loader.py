"""
data_loader.py - Veriyi okuyan ortak dosya

NE İŞE YARAR?
    Train ve test CSV dosyalarını okur ve bir tabloyu ikiye ayırır:
      X = feature'lar, yani kuralın ya da modelin bakacağı kolonlar (girdi)
      y = target, yani label kolonu (doğru cevap: 0 = NORMAL, 1 = ATTACK)

NEDEN VAR?
    Veriyi okuma işi kurallarda, modellerde ve testlerde hep lazım olacak.
    Her dosyada tekrar tekrar yazmak yerine bir kere burada yazıyoruz,
    diğer dosyalar buradan çağırıyor.
    Ayrıca data leakage'ı (cevabın modele girdi olarak sızması) tek yerden
    engelliyoruz: id, attack_cat ve label kolonları X'e hiç girmiyor.

NASIL KULLANILIR?
    Başka bir dosyadan:
        from data_loader import load_train, split_features_and_label
        train = load_train()
        X_train, y_train = split_features_and_label(train)

    Tek başına denemek için:
        python3 src/data_loader.py
"""

from pathlib import Path

import pandas as pd

# Veri dosyalarının yeri (final-project/data).
DATA_DIR = Path(__file__).parent.parent / "data"
TRAIN_FILE = DATA_DIR / "UNSW_NB15_training-set.csv"
TEST_FILE = DATA_DIR / "UNSW_NB15_testing-set.csv"

# Target: tahmin etmeye çalıştığımız kolon.
TARGET_COLUMN = "label"

# label kolonundaki 0 / 1 değerlerinin okunabilir karşılıkları.
LABEL_NAMES = {0: "NORMAL", 1: "ATTACK"}

# Modele girdi olarak verilmeyecek kolonlar:
#   id         = sadece satır numarası, trafik hakkında bir şey söylemiyor
#   attack_cat = saldırının türü, yani cevabı doğrudan söylüyor
#   label      = cevabın kendisi
LEAKAGE_COLUMNS = ["id", "attack_cat", "label"]


def load_csv(file_path):
    """Verilen CSV dosyasını okuyup tablo (DataFrame) olarak döndürür."""
    # Dosya yoksa program anlaşılmaz bir hatayla çökmesin diye önce kontrol
    # ediyoruz. Mesajda sadece dosya adını yazıyoruz, bilgisayardaki tam yolu değil.
    if not file_path.exists():
        raise FileNotFoundError(
            f"Veri dosyası bulunamadı: {file_path.name}. "
            "Dosyayı final-project/data klasörüne koyun."
        )
    return pd.read_csv(file_path)


def load_train():
    """Training set'i okur: kuralların ve modellerin öğreneceği veri."""
    return load_csv(TRAIN_FILE)


def load_test():
    """Test set'i okur: en sonda başarıyı ölçeceğimiz veri."""
    return load_csv(TEST_FILE)


def split_features_and_label(data):
    """Tabloyu X (feature'lar) ve y (target) olarak ikiye ayırır."""
    # .drop(columns=...) verilen kolonları atıp geri kalanını döndürür.
    # Böylece id, attack_cat ve label X'in içinde kalmaz.
    X = data.drop(columns=LEAKAGE_COLUMNS)
    # y sadece label kolonu.
    y = data[TARGET_COLUMN]
    return X, y


# Bu blok sadece dosyayı doğrudan çalıştırınca devreye girer
# (python3 src/data_loader.py). Başka bir dosya import ettiğinde çalışmaz.
# Fonksiyonların doğru çalıştığını hızlıca görmek için koyduk.
if __name__ == "__main__":
    train = load_train()
    X_train, y_train = split_features_and_label(train)

    print("Train tablosu      :", train.shape)
    print("X (feature'lar)    :", X_train.shape)
    print("y (target)         :", y_train.shape)
    print("X'te kalan yasak kolon var mı:",
          [column for column in LEAKAGE_COLUMNS if column in X_train.columns])
