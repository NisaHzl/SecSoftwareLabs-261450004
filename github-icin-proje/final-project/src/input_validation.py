"""
input_validation.py - API'ye gelen kaydı kontrol eden dosya

NE İŞE YARAR?
    API'ye dışarıdan gelen ağ trafiği kaydını modele vermeden önce kontrol eder:
      - gereken bütün alanlar var mı?
      - sayı olması gereken alan gerçekten sayı mı, mantıklı aralıkta mı?
      - state ve service değerleri modelin tanıdığı değerler mi?
    Sorun yoksa kaydı tek satırlık tabloya çevirir (model tablo bekliyor).
    Sorun varsa InputError fırlatır; API bunu 400 hatası olarak döndürür.

NEDEN VAR?
    Dışarıdan gelen veriye güvenilmez: alan eksik olabilir, sayı yerine yazı
    gelebilir. Kontrol etmezsek program ya çöker ya da saçma bir girdiye
    ciddi ciddi tahmin üretir. İkincisi daha kötü, çünkü kimse fark etmez.

HANGİ ALANLAR GEREKLİ?
    Modelin 9 feature'ı + spkts. spkts modelde yok ama R1 kuralı ona bakıyor.
    Fazladan gelen alanlar (örneğin label ya da attack_cat) dikkate alınmaz,
    modele de kurallara da gitmez.

NASIL KULLANILIR?
    Tek başına çalıştırılmaz, api.py kullanır:
        record = validate_features(features, categories)
"""

import pandas as pd

from features import CATEGORICAL_FEATURES, NUMERIC_FEATURES

# Modelin sayısal feature'ları + R1 kuralının baktığı spkts.
REQUIRED_NUMBERS = NUMERIC_FEATURES + ["spkts"]
REQUIRED_FIELDS = REQUIRED_NUMBERS + CATEGORICAL_FEATURES

# TTL, IP paketinde 8 bitlik bir alandır, yani en fazla 255 olabilir.
MAX_TTL = 255
# Diğer sayılar için üst sınır. Train verisindeki en büyük değer yaklaşık
# 15 milyon; bu sınır sadece anlamsız büyüklükteki sayıları eler.
MAX_NUMBER = 1_000_000_000_000


class InputError(Exception):
    """Gelen veri hatalı olduğunda kullandığımız hata türü.

    Ayrı bir tür açtık ki API "kullanıcı yanlış veri gönderdi" (400) ile
    "programda hata var" (500) durumlarını birbirinden ayırabilsin.
    """


def check_number(name, value):
    """Sayısal bir alanı kontrol eder, sorun varsa InputError fırlatır."""
    # Python'da True/False da int sayılır (True == 1), o yüzden ayrıca eliyoruz.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"'{name}' sayı olmalı.")

    upper_limit = MAX_TTL if name == "sttl" else MAX_NUMBER
    # Bu tek karşılaştırma eksi sayıları, sonsuzu (Infinity) ve NaN'ı da eler:
    # NaN ("sayı değil") ile yapılan her karşılaştırma False çıkar.
    if not (0 <= value <= upper_limit):
        raise InputError(f"'{name}' 0 ile {upper_limit} arasında olmalı.")

    # dur saniye cinsinden, ondalıklı olabilir. Diğerleri bayt, paket ya da
    # bağlantı sayısı; yarım paket olmaz.
    if name != "dur" and value != int(value):
        raise InputError(f"'{name}' tam sayı olmalı.")


def check_category(name, value, allowed_values):
    """Kategorik bir alanı kontrol eder, sorun varsa InputError fırlatır."""
    if not isinstance(value, str):
        raise InputError(f"'{name}' yazı (string) olmalı.")
    if value not in allowed_values:
        # Kullanıcının gönderdiği değeri mesajda tekrar etmiyoruz,
        # sadece hangi değerlerin geçerli olduğunu söylüyoruz.
        raise InputError(
            f"'{name}' desteklenmeyen bir değer. "
            f"Geçerli değerler: {', '.join(allowed_values)}"
        )


def get_known_categories(pipeline):
    """Modelin eğitimde öğrendiği state ve service değerlerini döndürür."""
    # Listeyi elle yazmıyoruz, encoder'ın train parçasından öğrendiğini okuyoruz.
    preprocessor = pipeline.named_steps["preprocessor"]
    encoder = preprocessor.named_transformers_["categorical"]
    # zip iki listeyi eşleştirir: ("state", [...]), ("service", [...])
    return {
        name: list(values)
        for name, values in zip(CATEGORICAL_FEATURES, encoder.categories_)
    }


def validate_features(features, categories):
    """Kaydı kontrol eder ve tek satırlık tablo (DataFrame) olarak döndürür.

    features  : API'ye gelen {"dur": 0.12, "state": "FIN", ...} sözlüğü
    categories: get_known_categories çıktısı
    """
    if not isinstance(features, dict):
        raise InputError("'features' bir nesne olmalı: {\"dur\": 0.12, ...}")

    # Eksik alanların hepsini tek seferde söylüyoruz ki tek tek denenmesin.
    missing = [name for name in REQUIRED_FIELDS if name not in features]
    if missing:
        raise InputError(f"Eksik alanlar: {', '.join(missing)}")

    for name in REQUIRED_NUMBERS:
        check_number(name, features[name])
    for name in CATEGORICAL_FEATURES:
        check_category(name, features[name], categories[name])

    # Sadece gereken alanları alıyoruz, fazladan gelenler burada düşüyor.
    return pd.DataFrame([{name: features[name] for name in REQUIRED_FIELDS}])
