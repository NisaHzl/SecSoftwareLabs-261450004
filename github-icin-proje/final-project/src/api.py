"""
api.py - Sistemi dışarıya açan REST API

NE İŞE YARAR?
    Başka programların bizim IDS'i kullanabilmesi için iki adres (endpoint) açar:
      POST /api/predict      Bir ağ trafiği kaydı alır; kuralların, modelin ve
                             hybrid sistemin kararını sebebiyle birlikte döndürür.
      GET  /api/model-stats  Kullanılan modelleri, seçilen modeli, feature'ları
                             ve bütün yaklaşımların test sonuçlarını döndürür.

NEDEN VAR?
    Buraya kadar her şey terminalde çalışan script'lerdi. Gerçekte bir firewall
    ya da izleme aracı "şu bağlantı saldırı mı?" diye sormak ister. API bu
    soruyu HTTP üzerinden sormayı sağlar.

NASIL ÇALIŞIR?
    Model API açılırken BİR KERE dosyadan yüklenir, her istekte yeniden
    eğitilmez. Gelen kayıt önce input_validation.py'da kontrol edilir, sonra
    kurallara ve modele verilir, en son hybrid.py'daki karar fonksiyonu çalışır.
    Yani API'de ayrı bir karar mantığı yok, aynı fonksiyonları kullanıyor.

HATA DURUMLARI
    400: gelen veri hatalı (eksik alan, yanlış tip, tanınmayan kategori)
    404 / 405: yanlış adres ya da yanlış metot
    413: istek çok büyük
    500: programda beklenmeyen hata. Ayrıntı dışarıya verilmez (dosya yolu,
         kod satırı gibi bilgiler saldırgana ipucu olur), sadece terminale yazılır.

NASIL ÇALIŞTIRILIR?
    Önce modeller eğitilmiş olmalı: python3 src/train_models.py
    Sonra:                          python3 src/api.py
    API http://127.0.0.1:5001 adresinde açılır. Kapatmak için Ctrl+C.
    Örnek istekler README'de ve docs/ornek_istekler klasöründe.
"""

import json

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from data_loader import LABEL_NAMES
from evaluate import TEST_RESULTS_FILE
from hybrid import ML_THRESHOLD, hybrid_decision
from input_validation import InputError, get_known_categories, validate_features
from rules import rule_r1_no_reply, rule_r2_unusual_ttl
from train_models import SELECTION_METRIC, load_best_model_name, load_model

# 127.0.0.1: API'ye sadece bu bilgisayardan erişilebilir, ağa açılmaz.
HOST = "127.0.0.1"
# Flask'ın alışılmış portu 5000, ama Mac'te onu AirPlay kullanıyor.
PORT = 5001
# Bir kayıt birkaç yüz bayt. 16 KB'tan büyük istekleri hiç okumuyoruz.
MAX_REQUEST_BYTES = 16 * 1024


def analyze_record(record, pipeline):
    """Tek satırlık tabloyu kurallara, modele ve hybrid karara sokar."""
    # Kurallar tablo için True/False kolonu döndürüyor; tek satır olduğu için
    # .iloc[0] ile o tek değeri alıyoruz.
    r1_fired = bool(rule_r1_no_reply(record).iloc[0])
    r2_fired = bool(rule_r2_unusual_ttl(record).iloc[0])
    rule_label = 1 if (r1_fired or r2_fired) else 0

    # predict_proba: [NORMAL olasılığı, ATTACK olasılığı]. İkincisini alıyoruz.
    # hybrid.py da olasılığı 4 basamağa yuvarlıyor, aynı sayıyı kullanalım.
    probability = round(float(pipeline.predict_proba(record)[0][1]), 4)
    ml_label = 1 if probability > ML_THRESHOLD else 0

    hybrid_label, reason = hybrid_decision(r1_fired, r2_fired, probability)

    return {
        "rule_prediction": LABEL_NAMES[rule_label],
        "ml_prediction": LABEL_NAMES[ml_label],
        "ml_probability": probability,
        "hybrid_decision": LABEL_NAMES[hybrid_label],
        "reason": reason,
    }


def load_test_results():
    """evaluate.py'ın yazdığı test sonuçlarını okur."""
    if not TEST_RESULTS_FILE.exists():
        raise FileNotFoundError(
            f"Sonuç dosyası bulunamadı: {TEST_RESULTS_FILE.name}. "
            "Önce testi çalıştırın: python3 src/evaluate.py"
        )
    with open(TEST_RESULTS_FILE, encoding="utf-8") as file:
        return json.load(file)


def build_model_stats(saved):
    """Kayıtlı test sonuçlarını /api/model-stats cevabına dönüştürür."""
    results = saved["test_results"]
    return {
        "algorithms": saved["algorithms"],
        "best_model": saved["best_model"],
        "selection_metric": f"validation {SELECTION_METRIC}",
        "features": saved["features"],
        "rule_features": saved["rule_features"],
        "comparison_metrics": list(results["rule_based"]),
        "test_rows": saved["test_rows"],
        "rule_based_results": results["rule_based"],
        "ml_model_results": {name: results[name] for name in saved["algorithms"]},
        "hybrid_results": results["hybrid"],
    }


def create_app():
    """Modeli yükler, Flask uygulamasını kurar ve endpoint'leri tanımlar."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.json.ensure_ascii = False   # Türkçe harfler \u015f gibi görünmesin
    app.json.sort_keys = False      # alanlar yazdığımız sırada kalsın

    # Bunlar uygulama açılırken bir kere yapılıyor, her istekte değil.
    pipeline = load_model(load_best_model_name())
    categories = get_known_categories(pipeline)
    model_stats = build_model_stats(load_test_results())

    @app.post("/api/predict")
    def predict():
        # Gövde geçerli JSON değilse get_json kendisi 400 hatası fırlatır,
        # onu da aşağıdaki handle_http_error yakalar.
        body = request.get_json()
        if not isinstance(body, dict) or "features" not in body:
            raise InputError("İstek şu biçimde olmalı: {\"features\": {...}}")
        record = validate_features(body["features"], categories)
        return jsonify(analyze_record(record, pipeline))

    @app.get("/api/model-stats")
    def stats():
        return jsonify(model_stats)

    # ---------- Hata yakalayıcılar: her hata JSON olarak döner ----------
    @app.errorhandler(InputError)
    def handle_input_error(error):
        return jsonify({"error": str(error)}), 400

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            400: "İstek geçerli bir JSON değil.",
            404: "Böyle bir adres yok.",
            405: "Bu adres bu metodu desteklemiyor.",
            413: "İstek çok büyük.",
            415: "Content-Type application/json olmalı.",
        }
        return jsonify({"error": messages.get(error.code, "İstek işlenemedi.")}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Ayrıntı sadece bizim terminalimize yazılıyor, cevaba konmuyor.
        app.logger.exception("Beklenmeyen hata")
        return jsonify({"error": "Sunucuda beklenmeyen bir hata oluştu."}), 500

    return app


if __name__ == "__main__":
    try:
        application = create_app()
    except FileNotFoundError as error:
        # Model ya da sonuç dosyası yoksa ne yapılacağını söyleyip çıkıyoruz.
        raise SystemExit(f"API açılamadı. {error}")
    # debug=False: debug modu hata ayrıntılarını tarayıcıda gösterir, kapalı kalmalı.
    application.run(host=HOST, port=PORT, debug=False)
