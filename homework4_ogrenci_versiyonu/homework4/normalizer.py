"""URL'leri saldırı kontrolü için düzenler."""

from urllib.parse import unquote


def normalize(value):
    # Yanlış veri gelirse program hata vermesin.
    if not isinstance(value, str):
        return ""

    # %27 gibi URL kodlarını normal karakterlere çeviriyoruz.
    # İki kere yapılması, iki kez kodlanmış bazı örnekleri de çözmemizi sağlar.
    value = unquote(unquote(value))

    # URL'nin sorgu kısmındaki + işareti boşluk anlamına gelebilir.
    if "?" in value:
        path, query = value.split("?", 1)
        value = path + "?" + query.replace("+", " ")

    # Büyük harfleri küçült, birden fazla boşluğu tek boşluk yap.
    value = value.lower()
    value = " ".join(value.split())
    return value
