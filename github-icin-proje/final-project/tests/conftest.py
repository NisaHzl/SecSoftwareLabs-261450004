"""
conftest.py - Testlerin ortak hazırlık dosyası

NE İŞE YARAR?
    pytest testlerden önce bu dosyayı kendiliğinden okur. Burada:
      1. src klasörünü Python'a tanıtıyoruz (testler oradaki dosyaları kullanıyor).
      2. Veriyi ve modeli bir kere yükleyip bütün testlere dağıtıyoruz.
      3. "check" adında bir yardımcı veriyoruz: beklenen ve gerçekleşen değeri
         karşılaştırır, ikisini de rapora yazar.

FIXTURE NE?
    Testlerin ihtiyaç duyduğu hazır malzeme. Bir test fonksiyonu parametre
    olarak "test_data" yazarsa pytest aşağıdaki test_data fonksiyonunu
    çalıştırıp sonucunu o teste verir. scope="session": bir kere hazırla,
    bütün testlerde aynısını kullan.

RAPOR
    Bütün testler çalışınca output/test_report.md dosyası yazılır. Rapordaki
    "gerçekleşen" sütunu elle yazılmadı, testin o anda ölçtüğü değerdir.

NASIL ÇALIŞTIRILIR?
    Önce: python3 src/train_models.py ve python3 src/evaluate.py
    Sonra (final-project klasöründe): python3 -m pytest tests -v
"""

import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

from api import create_app
from data_loader import load_test, load_train, split_features_and_label
from train_models import load_model

REPORT_FILE = PROJECT_DIR / "output" / "test_report.md"
# Proje dokümanındaki "Minimum Teknik Test Senaryoları" listesinin sayısı.
SCENARIO_COUNT = 10

# Her kontrolün sonucu buraya ekleniyor, en sonda rapora yazılıyor.
report_rows = []


@pytest.fixture
def check():
    """Beklenen ile gerçekleşeni karşılaştırır ve rapora ekler."""
    def compare(scenario, description, expected, actual):
        passed = expected == actual
        report_rows.append((scenario, description, expected, actual, passed))
        assert passed, f"{description}: beklenen {expected}, gerçekleşen {actual}"
    return compare


@pytest.fixture(scope="session")
def train_data():
    return load_train()


@pytest.fixture(scope="session")
def test_data():
    return load_test()


@pytest.fixture(scope="session")
def X_test(test_data):
    return split_features_and_label(test_data)[0]


@pytest.fixture(scope="session")
def y_test(test_data):
    return split_features_and_label(test_data)[1]


@pytest.fixture(scope="session")
def random_forest():
    return load_model("random_forest")


@pytest.fixture(scope="session")
def client():
    """API'ye gerçek sunucu açmadan istek atmayı sağlayan sahte istemci."""
    return create_app().test_client()


def pytest_sessionfinish():
    """Bütün testler bitince pytest bu fonksiyonu çağırır: raporu yazıyoruz."""
    # Sadece tek bir test dosyası çalıştırıldıysa rapor eksik kalır,
    # o durumda eski raporun üstüne yazmıyoruz.
    if len({row[0] for row in report_rows}) < SCENARIO_COUNT:
        return

    passed_count = sum(1 for row in report_rows if row[4])
    lines = [
        "# Test Raporu",
        "",
        "Bu dosyayı `python3 -m pytest tests` komutu otomatik üretir.",
        "Senaryo numaraları proje dokümanındaki \"Minimum Teknik Test Senaryoları\" sırasındadır.",
        "",
        f"Toplam {len(report_rows)} kontrol, {passed_count} başarılı, "
        f"{len(report_rows) - passed_count} başarısız.",
        "",
        "| Senaryo | Kontrol | Beklenen | Gerçekleşen | Sonuç |",
        "|---|---|---|---|---|",
    ]
    # Senaryo numarasına göre sırala (testler başka sırada çalışmış olabilir).
    for scenario, description, expected, actual, passed in sorted(report_rows, key=lambda row: row[0]):
        result = "Geçti" if passed else "KALDI"
        lines.append(f"| {scenario} | {description} | {expected} | {actual} | {result} |")
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
