"""
rules.py - Rule-based IDS (kural tabanlı saldırı tespiti)

NE İŞE YARAR?
    Bir bağlantıya bakıp elle yazdığımız iki kurala göre karar verir.
    Kurallardan biri tutarsa ATTACK (1), hiçbiri tutmazsa NORMAL (0) der.

      R1 - Cevapsız bağlantı
           Koşul : dbytes == 0 ve spkts >= 2
           Anlamı: kaynak en az 2 paket göndermiş ama hedeften hiç veri dönmemiş.
           Neden saldırı olabilir: tarama (scan) ve flood saldırılarında
           saldırgan paketleri gönderir, cevabı beklemez ya da cevap alamaz.

      R2 - Alışılmadık TTL ile tamamlanmış bağlantı
           Koşul : sttl >= 62 ve state == "FIN"
           Anlamı: bağlantı düzgün şekilde kapanmış, ama kaynağın TTL değeri
           bu ağdaki normal cihazlarda görülen 31 değil.
           Neden saldırı olabilir: paketler ağdaki sıradan cihazlardan farklı
           bir makineden geliyor. Sunucuyla tam bir konuşma yapması gereken
           saldırılar (exploit gibi) bu kurala takılıyor.

NEDEN VAR?
    Bu bizim baseline'ımız, yani kıyas noktamız. Makine öğrenmesi modellerini
    bununla karşılaştıracağız: model bu iki basit kuraldan ne kadar iyi?
    İleride hibrit sistemde modelin kararıyla da birleştireceğiz.

THRESHOLD'LAR (EŞİKLER) NEREDEN GELDİ?
    Hepsi sadece train verisinden çıktı (bkz. explore_features.py):
      - dbytes == 0 : saldırıların %65'inde hedeften hiç veri dönmüyor,
                      normallerde bu oran %12.
      - spkts >= 2  : tek paketlik cevapsız bağlantıların çoğu normal,
                      o yüzden onları saldırı saymıyoruz.
      - sttl >= 62  : sttl değeri 31 olan bağlantıların hepsi normal,
                      saldırıların %99,7'sinde ise sttl 62 ya da üstünde.
      - state FIN   : cevapsız bağlantılar zaten R1'e takılıyor; R2 düzgün
                      tamamlanmış bağlantılara bakıyor.
    Test verisine bakılarak hiçbir threshold seçilmedi.

NASIL ÇALIŞTIRILIR?
    python3 src/rules.py
"""

from data_loader import load_train

# ---------- Threshold'lar ----------
# Sayıları kodun içine gömmek yerine isim verip en üste yazıyoruz.
# Böylece hangi sayının ne anlama geldiği belli oluyor ve tek yerden değişiyor.
MIN_SOURCE_PACKETS = 2   # R1: kaynak en az bu kadar paket göndermiş olmalı
TTL_THRESHOLD = 62       # R2: kaynak TTL değeri bu sayı ya da üstü olmalı
FINISHED_STATE = "FIN"   # R2: bağlantı düzgün kapanmış olmalı

# Kuralların baktığı kolonlar. spkts modelin 9 feature'ı arasında YOK, yani
# kurallara verilen kayıtta (API'ye gelen kayıt dahil) bu kolon da bulunmalı.
RULE_FEATURES = ["dbytes", "spkts", "sttl", "state"]


def rule_r1_no_reply(data):
    """R1: Kaynak paket göndermiş ama hedeften hiç veri dönmemiş."""
    # Her koşul satır başına True/False üretir.
    # & işareti "ve" demek: iki koşul da True ise sonuç True olur.
    return (data["dbytes"] == 0) & (data["spkts"] >= MIN_SOURCE_PACKETS)


def rule_r2_unusual_ttl(data):
    """R2: Bağlantı düzgün kapanmış ama kaynak TTL değeri alışılmadık."""
    return (data["sttl"] >= TTL_THRESHOLD) & (data["state"] == FINISHED_STATE)


def predict_with_rules(data):
    """Her satır için kararı döndürür: 1 = ATTACK, 0 = NORMAL."""
    r1 = rule_r1_no_reply(data)
    r2 = rule_r2_unusual_ttl(data)
    # | işareti "veya" demek: kurallardan en az biri True ise sonuç True olur.
    # .astype(int) True/False değerlerini 1/0'a çevirir.
    return (r1 | r2).astype(int)


# Dosyayı doğrudan çalıştırınca kuralların TRAIN verisinde ne yaptığını gösterir.
# Test verisindeki asıl ölçümü ileride bütün yöntemleri birlikte
# değerlendirirken yapacağız.
if __name__ == "__main__":
    train = load_train()
    r1 = rule_r1_no_reply(train)
    r2 = rule_r2_unusual_ttl(train)
    prediction = predict_with_rules(train)

    # train[r1] sadece R1'in tuttuğu satırları seçer.
    # O satırlarda label ortalaması = saldırı oranı (label 0 ya da 1 olduğu için).
    print("=== KURALLAR TRAIN VERİSİNDE ===")
    print("R1 kaç satırda tuttu:", r1.sum())
    print("   bunların saldırı oranı:", round(train[r1]["label"].mean(), 3))
    print("R2 kaç satırda tuttu:", r2.sum())
    print("   bunların saldırı oranı:", round(train[r2]["label"].mean(), 3))
    print("İkisi birden tutan satır:", (r1 & r2).sum())

    # Tahmin ile gerçek etiketin aynı olduğu satırların oranı = accuracy.
    print("\nKuralların train'deki accuracy değeri:",
          round((prediction == train["label"]).mean(), 3))
    # Karşılaştırma için: her şeye ATTACK diyen biri ne kadar tuttururdu?
    print("Her şeye ATTACK deseydik accuracy    :",
          round(train["label"].mean(), 3))
