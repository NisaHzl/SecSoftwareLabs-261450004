"""
explore_features.py - Normal ile saldırı trafiğini karşılaştırma dosyası

NE İŞE YARAR?
    Eğitim (train) verisini okur ve şu soruya cevap arar:
    "Normal bağlantılar ile saldırı bağlantıları hangi kolonlarda farklı?"
      1. Sayısal kolonların normalde ve saldırıda tipik (ortanca) değeri
      2. Karşı taraftan hiç cevap gelmeyen bağlantıların oranı
      3. Kaynak TTL değerlerinin normalde ve saldırıda dağılımı
      4. Bağlantı durumuna (state) göre saldırı oranı

NEDEN VAR?
    Hangi kolonların işe yaradığını görmeden feature seçemeyiz, kural yazamayız.
    Bu dosyanın çıktısına bakarak:
      - kullanacağımız 5+ feature'ı seçiyoruz
      - kural tabanlı sistemin eşiklerini belirliyoruz
    Burada sadece TRAIN verisine bakıyoruz. Test verisine bakıp karar vermek
    yasak, çünkü test en sonda başarıyı ölçmek için saklanıyor.

NASIL ÇALIŞTIRILIR?
    python3 src/explore_features.py
"""

from pathlib import Path

import pandas as pd

# Sayıları 9e-06 gibi bilimsel gösterimle değil, 0.000009 gibi düz yazdır.
pd.set_option("display.float_format", "{:.6f}".format)

# Veri dosyalarının durduğu klasör (final-project/data).
DATA_DIR = Path(__file__).parent.parent / "data"

# Sadece train verisini okuyoruz, test'e bu dosyada hiç dokunmuyoruz.
train = pd.read_csv(DATA_DIR / "UNSW_NB15_training-set.csv")

# Tabloyu ikiye ayırıyoruz: normal satırlar ve saldırı satırları.
# train["label"] == 0 her satır için True/False verir,
# train[...] ise sadece True olan satırları seçer.
normal = train[train["label"] == 0]
attack = train[train["label"] == 1]

# Karşılaştıracağımız sayısal kolonlar ve anlamları.
# "Kaynak" bağlantıyı başlatan taraf, "hedef" bağlantının gittiği taraf.
NUMERIC_COLUMNS = [
    "dur",     # bağlantının süresi (saniye)
    "spkts",   # kaynaktan hedefe giden paket sayısı
    "dpkts",   # hedeften kaynağa dönen paket sayısı
    "sbytes",  # kaynaktan hedefe giden bayt miktarı
    "dbytes",  # hedeften kaynağa dönen bayt miktarı
    "rate",    # saniyede giden paket sayısı
    "sttl",    # kaynağın gönderdiği paketlerdeki TTL değeri
    "dttl",    # hedefin gönderdiği paketlerdeki TTL değeri
]


# ---------- 1. Sayısal kolonların tipik değerleri ----------
# Ortanca (median): değerleri küçükten büyüğe dizince tam ortada kalan değer.
# Ortalama yerine ortanca kullanıyoruz, çünkü birkaç dev bağlantı ortalamayı
# çok oynatır; ortanca ise "tipik" bir bağlantının nasıl olduğunu gösterir.
print("=== 1. ORTANCA DEĞERLER (tipik bir bağlantı) ===")
median_table = pd.DataFrame({
    "normal": normal[NUMERIC_COLUMNS].median(),
    "saldiri": attack[NUMERIC_COLUMNS].median(),
})
print(median_table)


# ---------- 2. Karşı taraftan hiç cevap gelmeyen bağlantılar ----------
# dbytes == 0 demek: hedef hiç veri göndermemiş, bağlantı tek taraflı kalmış.
# (normal["dbytes"] == 0) her satır için True/False verir.
# .mean() bu listede True'ların oranını hesaplar (True = 1, False = 0 sayılır).
print("\n=== 2. HEDEFTEN HİÇ CEVAP GELMEYENLER (dbytes == 0) ===")
print("Normal bağlantılarda oran  :", round((normal["dbytes"] == 0).mean(), 3))
print("Saldırı bağlantılarında oran:", round((attack["dbytes"] == 0).mean(), 3))


# ---------- 3. Kaynak TTL değerleri ----------
# TTL (Time To Live): paketin ağda en fazla kaç cihazdan geçebileceğini
# söyleyen sayı. Başlangıç değeri gönderen cihazın işletim sistemine göre
# değişir, yani TTL dolaylı olarak "bu paketi nasıl bir cihaz gönderdi" der.
# pd.crosstab iki kolonu çapraz sayar: satırlar sttl değeri, sütunlar label.
print("\n=== 3. KAYNAK TTL (sttl) DEĞERLERİ ===")
ttl_table = pd.crosstab(train["sttl"], train["label"])
ttl_table.columns = ["normal", "saldiri"]
# En sık görülen değerleri üste almak için toplam sayıya göre sıralıyoruz.
ttl_table["toplam"] = ttl_table["normal"] + ttl_table["saldiri"]
print(ttl_table.sort_values("toplam", ascending=False).head(5))


# ---------- 4. Bağlantı durumu (state) ----------
# state bağlantının hangi durumda kaldığını söyler. En sık görülenler:
#   INT = bağlantı başlatılmış ama karşılıklı konuşmaya dönüşmemiş
#   FIN = bağlantı kurulmuş ve düzgün şekilde kapatılmış
#   CON = bağlantı kurulmuş, veri akışı sürüyor
# Her durum için kaç normal, kaç saldırı olduğunu ve saldırı oranını yazıyoruz.
print("\n=== 4. BAĞLANTI DURUMUNA (state) GÖRE SALDIRI ORANI ===")
state_table = pd.crosstab(train["state"], train["label"])
state_table.columns = ["normal", "saldiri"]
state_table["toplam"] = state_table["normal"] + state_table["saldiri"]
state_table["saldiri_orani"] = state_table["saldiri"] / state_table["toplam"]
print(state_table.sort_values("toplam", ascending=False))
