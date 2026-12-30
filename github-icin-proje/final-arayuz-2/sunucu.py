"""
sunucu.py - Arayüzü açan dosya

NE İŞE YARAR?
    Tarayıcıda açılan sayfayı sunar ve sayfanın üç isteğini karşılar:
      GET  /api/yazilar      ekrandaki yazıları verir (metinler.py)
      POST /api/adim/<ad>    eğitimin bir adımını çalıştırır (adimlar.py)
      GET  /api/dene/<tur>   test verisinden bir bağlantı seçip karar verdirir

NASIL ÇALIŞTIRILIR?
    Windows'ta baslat.bat dosyasına çift tıklayın.
    Terminalden: python sunucu.py
    Sayfa http://127.0.0.1:5004 adresinde kendiliğinden açılır. Kapatmak için
    terminal penceresini kapatın.
"""

import logging
import mimetypes
import socket
import sys
import threading
import time
import webbrowser

import flask.cli
from flask import Flask, abort, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException

from adimlar import APP_DIR, SAMPLE_TYPES, SRC_DIR, STEPS, Detector, Training, model_ready
from metinler import HOME, PAGES, TREE

# 127.0.0.1: sayfaya sadece bu bilgisayardan ulaşılır.
# 5001 api.py'ın, ikisi aynı anda açık kalabilsin diye burada farklı bir port var.
HOST, PORT = "127.0.0.1", 5004

# Windows bazen .js dosyalarını düz metin sanıyor, tarayıcı da çalıştırmıyor.
mimetypes.add_type("text/javascript", ".js")


def find_line(file_name, code):
    """Bir kod parçasının dosyada kaçıncı satırda olduğunu bulur."""
    start = code.split("...")[0]        # "..." kısalttığımız yer, oraya kadar olan kısmı arıyoruz
    lines = (SRC_DIR / file_name).read_text(encoding="utf-8").splitlines()
    return next((number for number, line in enumerate(lines, start=1) if start in line), None)


def create_app():
    app = Flask(__name__, static_folder=None)
    app.json.ensure_ascii = False       # Türkçe harfler olduğu gibi gitsin
    app.json.sort_keys = False
    app.training, app.done, app.detector = Training(), [], None
    working = threading.Lock()          # aynı anda tek adım çalışsın

    @app.get("/")
    def page():
        return send_from_directory(APP_DIR / "sayfa", "index.html", max_age=0)

    @app.get("/sayfa/<path:name>")
    def page_file(name):
        return send_from_directory(APP_DIR / "sayfa", name, max_age=0)

    @app.get("/api/yazilar")
    def texts():
        return jsonify({
            "model_ready": model_ready(),
            "home": HOME,
            "tree": TREE,
            "pages": [{**item, "code": [{"line": find_line(item["file"], code), "code": code, "meaning": meaning}
                                        for code, meaning in item["code"]]}
                      for item in PAGES],
        })

    @app.post("/api/adim/<name>")
    def run_step(name):
        if name not in STEPS:
            abort(404)
        order = list(STEPS)
        with working:
            if name == order[0]:
                app.training = Training()                   # baştan başlıyoruz
            app.done = app.done[:order.index(name)]         # sonraki adımlar artık eskidi
            for step in order[len(app.done):order.index(name) + 1]:
                started = time.perf_counter()
                result = STEPS[step](app.training)          # atlanan adım varsa önce o çalışır
                seconds = time.perf_counter() - started     # alttaki "Kayıt" bölümünde yazıyor
                app.done.append(step)
            if name == order[-1]:
                app.detector = None                         # "Dene" ekranı yeni modeli yüklesin
        return jsonify({**result, "seconds": round(seconds, 3)})

    @app.get("/api/dene/<kind>")
    def try_connection(kind):
        if kind not in SAMPLE_TYPES:
            abort(404)
        with working:
            if app.detector is None:
                app.detector = Detector()
            return jsonify(app.detector.try_one(kind))

    # ---------- Hatalar ----------
    @app.errorhandler(FileNotFoundError)
    def handle_missing_file(error):
        # Projenin kendi mesajı: "Veri dosyası bulunamadı: ... Dosyayı final-project/data klasörüne koyun."
        message = str(error) if not error.filename else "Önce modeli eğitin."
        return jsonify({"error": message}), 409

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": "Böyle bir adres yok."}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Ayrıntı sadece terminale yazılır, sayfaya gitmez.
        app.logger.exception("Beklenmeyen hata")
        return jsonify({"error": "Beklenmeyen bir hata oldu. Ayrıntısı terminalde yazıyor."}), 500

    return app


def already_open():
    with socket.socket() as probe:
        return probe.connect_ex((HOST, PORT)) == 0


if __name__ == "__main__":
    address = f"http://{HOST}:{PORT}"
    open_browser = "--tarayicisiz" not in sys.argv
    if already_open():
        print(f"Arayüz zaten açık: {address}")
        if open_browser:
            webbrowser.open(address)
        raise SystemExit

    # Terminale her isteği dökmesin, sadece hatalar görünsün.
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    flask.cli.show_server_banner = lambda *details: None
    print(f"\n  Arayüz hazır: {address}\n  Bu pencere açık kaldıkça çalışır. Bitince pencereyi kapatın.\n")
    if open_browser:
        # Sunucu ayağa kalksın diye tarayıcıyı bir saniye sonra açıyoruz.
        threading.Timer(1, webbrowser.open, [address]).start()
    create_app().run(host=HOST, port=PORT, debug=False, threaded=True)
