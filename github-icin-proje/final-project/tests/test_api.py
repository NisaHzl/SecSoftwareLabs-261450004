"""
test_api.py - REST API testleri

Senaryo 9 : eksik ya da hatalı veri gelince API kontrollü hata veriyor mu?
Senaryo 10: geçerli bir kayıtta kural, model ve hybrid sonucu birlikte dönüyor mu?
"""

import json
from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).parent.parent / "docs" / "ornek_istekler"


def load_example(name):
    """docs/ornek_istekler klasöründeki örnek isteği okur."""
    with open(EXAMPLES_DIR / name, encoding="utf-8") as file:
        return json.load(file)


# ---------- Senaryo 9: hatalı girdiler ----------
# (açıklama, değiştirilecek alan, yeni değer, hata mesajında geçmesi gereken yazı)
@pytest.mark.parametrize("description, field, value, message", [
    ("Sayı yerine yazı", "dur", "yarım saniye", "'dur' sayı olmalı"),
    ("Boş değer (null)", "sbytes", None, "'sbytes' sayı olmalı"),
    ("Sayı yerine true", "spkts", True, "'spkts' sayı olmalı"),
    ("Negatif sayı", "dbytes", -5, "'dbytes' 0 ile"),
    ("NaN", "dur", float("nan"), "'dur' 0 ile"),
    ("TTL 255'ten büyük", "sttl", 300, "'sttl' 0 ile 255"),
    ("Yarım paket", "spkts", 1.5, "'spkts' tam sayı olmalı"),
    ("Tanınmayan kategori", "state", "XYZ", "'state' desteklenmeyen"),
])
def test_invalid_values(client, description, field, value, message, check):
    body = load_example("attack.json")
    body["features"][field] = value
    response = client.post("/api/predict", json=body)
    check(9, f"{description} ({field})", 400, response.status_code)
    assert message in response.get_json()["error"]


def test_missing_fields(client, check):
    response = client.post("/api/predict", json=load_example("eksik_alan.json"))
    check(9, "Eksik alan: HTTP kodu", 400, response.status_code)
    check(9, "Eksik alan: mesaj", "Eksik alanlar: sttl, spkts", response.get_json()["error"])


def test_broken_json(client, check):
    response = client.post("/api/predict", data="{bozuk", content_type="application/json")
    check(9, "Bozuk JSON", 400, response.status_code)


def test_unexpected_error_hides_details(client, monkeypatch, check):
    # Programın içinde beklenmeyen bir hata varmış gibi yapıyoruz. Cevapta
    # hatanın ayrıntısı (burada sahte bir dosya yolu) görünmemeli.
    def broken(*args):
        raise RuntimeError("/gizli/dosya/yolu")

    monkeypatch.setattr("api.analyze_record", broken)
    response = client.post("/api/predict", json=load_example("attack.json"))
    check(9, "Beklenmeyen hata: HTTP kodu", 500, response.status_code)
    check(9, "Beklenmeyen hata: ayrıntı sızıyor mu", False, "gizli" in response.get_data(as_text=True))


# ---------- Senaryo 10: geçerli istekler ----------
# Dört kayıt da test verisinden alındı; her biri hybrid kararın bir dalına denk geliyor.
@pytest.mark.parametrize("file_name, rule, ml, hybrid", [
    ("normal.json", "NORMAL", "NORMAL", "NORMAL"),
    ("attack.json", "ATTACK", "ATTACK", "ATTACK"),
    ("kararsiz_attack.json", "ATTACK", "NORMAL", "ATTACK"),
    ("kural_var_normal.json", "ATTACK", "NORMAL", "NORMAL"),
])
def test_valid_records(client, file_name, rule, ml, hybrid, check):
    response = client.post("/api/predict", json=load_example(file_name))
    result = response.get_json()
    assert response.status_code == 200
    assert set(result) == {"rule_prediction", "ml_prediction", "ml_probability",
                           "hybrid_decision", "reason"}
    assert 0 <= result["ml_probability"] <= 1
    actual = f"{result['rule_prediction']} / {result['ml_prediction']} / {result['hybrid_decision']}"
    check(10, f"{file_name} (kural / model / hybrid)", f"{rule} / {ml} / {hybrid}", actual)


def test_extra_fields_do_not_change_result(client, check):
    # label ve attack_cat gönderilse bile karara etki etmemeli (data leakage).
    body = load_example("attack.json")
    normal_answer = client.post("/api/predict", json=body).get_json()
    body["features"].update({"label": 0, "attack_cat": "Normal", "id": 1})
    check(10, "label / attack_cat gönderilince sonuç aynı kalıyor", True,
          client.post("/api/predict", json=body).get_json() == normal_answer)


def test_model_stats(client, check):
    stats = client.get("/api/model-stats").get_json()
    check(10, "model-stats: seçilen model", "random_forest", stats["best_model"])
    check(10, "model-stats: ML modeli sayısı", 3, len(stats["ml_model_results"]))
    for part in ("rule_based_results", "hybrid_results"):
        assert {"accuracy", "precision", "recall", "f1", "fpr"} <= set(stats[part])
