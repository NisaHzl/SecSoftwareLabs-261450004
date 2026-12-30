"""
explore_data.py - Veri setini tanıma dosyası

NE İŞE YARAR?
    UNSW-NB15 veri setini okur ve veri hakkındaki temel bilgileri ekrana yazar:
      1. Kaç satır, kaç kolon var
      2. Kolonların tipleri (sayı mı, yazı mı)
      3. Eksik değer var mı
      4. Kaç normal, kaç saldırı kaydı var
      5. Hangi saldırı türleri var
      6. Yazı olan kolonlarda (proto, service, state) hangi değerler var

NEDEN VAR?
    Bu dosya tahmin yapmaz ve model eğitmez, sadece veriye bakar.
    Burada gördüklerimize göre sonraki adımlarda şunlara karar veriyoruz:
      - hangi kolonları (feature) kullanacağız
      - kural tabanlı sistemde hangi eşikleri seçeceğiz
      - hangi kolonları sayıya çevirmemiz gerekecek

NASIL ÇALIŞTIRILIR?
    python3 src/explore_data.py
"""

from pathlib import Path

import pandas as pd

# Veri dosyalarının durduğu klasör.
# __file__ bu dosyanın yolu. İlk .parent "src" klasörünü, ikinci .parent
# "final-project" klasörünü verir. Onun içindeki "data" klasörüne gidiyoruz.
DATA_DIR = Path(__file__).parent.parent / "data"

# CSV dosyalarını okuyup tabloya çeviriyoruz (pandas'ta tablonun adı DataFrame).
# Her satır bir ağ bağlantısı, her kolon o bağlantının bir özelliği.
#   train: kuralların ve modellerin öğreneceği veri
#   test : en sonda başarıyı ölçeceğimiz veri. Burada sadece boyutuna, eksik
#          değerine ve sınıf dağılımına bakıyoruz; feature ya da eşik seçerken
#          kullanmıyoruz.
train = pd.read_csv(DATA_DIR / "UNSW_NB15_training-set.csv")
test = pd.read_csv(DATA_DIR / "UNSW_NB15_testing-set.csv")


# ---------- 1. Kaç satır, kaç kolon var? ----------
# .shape tablonun boyutunu (satır sayısı, kolon sayısı) olarak verir.
print("=== 1. BOYUT ===")
print("Train boyutu:", train.shape)
print("Test boyutu:", test.shape)


# ---------- 2. Kolonların adları ve tipleri ne? ----------
# .dtypes her kolonun tipini gösterir:
#   int64   = tam sayı        (örnek: paket sayısı)
#   float64 = ondalıklı sayı  (örnek: bağlantı süresi)
#   str     = yazı            (örnek: "tcp")
# Model sadece sayı anlar, bu yüzden yazı olan kolonları ileride sayıya çevireceğiz.
print("\n=== 2. KOLON TİPLERİ ===")
print(train.dtypes)

# .value_counts() aynı değerden kaç tane olduğunu sayar.
# Burada "hangi tipten kaç kolon var" sorusunun cevabını veriyor.
print("\nHangi tipten kaç kolon var:")
print(train.dtypes.value_counts())


# ---------- 3. Eksik değer var mı? ----------
# .isnull() her hücre için "boş mu?" diye bakar ve True/False döndürür.
# İlk .sum() her kolondaki boş hücreleri sayar, ikinci .sum() hepsini toplar.
print("\n=== 3. EKSİK DEĞERLER ===")
print("Train'deki boş hücre sayısı:", train.isnull().sum().sum())
print("Test'teki boş hücre sayısı:", test.isnull().sum().sum())

# Boş hücre çıkmasa da gizli eksik değer olabilir.
# service kolonunda bağlantının servisi tanınmadıysa hücre boş bırakılmamış,
# yerine "-" yazılmış. Aşağıdaki satır bunları sayıyor:
# (train["service"] == "-") her satır için True/False verir, .sum() True'ları sayar.
print('service kolonunda "-" yazan satır sayısı:', (train["service"] == "-").sum())


# ---------- 4. Kaç normal, kaç saldırı var? ----------
# label kolonu cevabın kendisi: 0 = NORMAL, 1 = ATTACK.
print("\n=== 4. SINIF DAĞILIMI (0 = normal, 1 = saldırı) ===")
print("Train'de sayılar:")
print(train["label"].value_counts())
print("Test'te sayılar:")
print(test["label"].value_counts())

# normalize=True sayı yerine oran verir (0.68 demek %68 demek).
print("Train'de oranlar:")
print(train["label"].value_counts(normalize=True))
print("Test'te oranlar:")
print(test["label"].value_counts(normalize=True))


# ---------- 5. Hangi saldırı türleri var? ----------
# attack_cat saldırının türünü yazıyor (normal kayıtlarda "Normal" yazıyor).
# Bu kolon da cevabı söylediği için modele girdi olarak VERMEYECEĞİZ.
print("\n=== 5. SALDIRI TÜRLERİ ===")
print(train["attack_cat"].value_counts())


# ---------- 6. Yazı olan kolonlarda neler var? ----------
# for döngüsü aynı işi üç kolon için sırayla yapıyor.
#   .nunique()              = kaç FARKLI değer var
#   .value_counts().head(5) = en sık geçen 5 değer
print("\n=== 6. YAZI OLAN (KATEGORİK) KOLONLAR ===")
for column in ["proto", "service", "state"]:
    print("\nKolon:", column)
    print("Farklı değer sayısı:", train[column].nunique())
    print("En sık geçen 5 değer:")
    print(train[column].value_counts().head(5))
