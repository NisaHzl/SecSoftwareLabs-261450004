"""
test_arayuz.py - Arayüzün testleri

NE KONTROL EDİYOR?
    1. Ekrandaki sayılar projenin kendi fonksiyonlarının verdiği sayılarla aynı mı?
    2. Eğitim, final-project klasöründe bir şey değiştiriyor mu?
    3. Gösterdiğimiz dosyalar, kod parçaları ve veri satırları gerçekten var mı?
       Dosya ağacı klasörün aynısı mı?
    4. "Dene" ekranı projedeki kurallarla aynı kararı veriyor mu?
    5. Yanlış adres, eksik model, eksik veri ve atlanan adım düzgün karşılanıyor mu?

NASIL ÇALIŞTIRILIR?
    final-arayuz-2 klasöründe: .venv\\Scripts\\python -m pytest testler
    Üç modeli gerçekten eğittiği için yarım dakika kadar sürer.
"""

import re
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))

import adimlar
import sunucu
from metinler import PAGES

import data_loader
import evaluate
import features
import hybrid
import metrics
import preprocessing
import rules
import train_models

PROJECT_DIR = adimlar.SRC_DIR.parent


def snapshot():
    """final-project içindeki her dosyanın adı, boyu ve son değişme zamanı."""
    return {path: (path.stat().st_size, path.stat().st_mtime_ns) for path in PROJECT_DIR.rglob("*")}


@pytest.fixture(scope="module", autouse=True)
def store(tmp_path_factory):
    """Testler geçici klasöre yazsın, kayit klasöründeki modeller bozulmasın."""
    folder = tmp_path_factory.mktemp("kayit")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(train_models, "OUTPUT_DIR", folder)
        patch.setattr(adimlar, "SUMMARY_FILE", folder / "ozet.json")
        yield folder


@pytest.fixture(scope="module")
def client(store):
    return sunucu.create_app().test_client()


@pytest.fixture(scope="module")
def trained(client):
    """Bütün adımları sayfadaki sırayla bir kere çalıştırır."""
    before = snapshot()
    results = {name: client.post(f"/api/adim/{name}").get_json() for name in adimlar.STEPS}
    return {"results": results, "before": before, "after": snapshot()}


@pytest.fixture(scope="module")
def data():
    """Aynı veriyi projenin kendi fonksiyonlarıyla okur ve böler."""
    train = data_loader.load_train()
    X, y = data_loader.split_features_and_label(train)
    return {"train": train, "X": X, "y": y, "parts": preprocessing.split_train_validation(X, y)}


# ---------- 1. Sayılar projeyle aynı mı? ----------
def test_first_steps_match_project(trained, data):
    results, (X_train, X_val, _, _) = trained["results"], data["parts"]
    assert results["oku"]["rows"] == len(data["train"])
    assert results["kural"]["correct"] == pytest.approx(
        metrics.calculate_metrics(data["y"], rules.predict_with_rules(data["X"]))["accuracy"], abs=1e-4)
    assert (results["hazirla"]["train"], results["hazirla"]["validation"]) == (len(X_train), len(X_val))


def test_marked_cells_match_rules(trained):
    """Tabloda işaretlenen hücreler, kuralların gerçekten tuttuğu satırlarda mı?"""
    rows, answer = trained["results"]["oku"]["examples"], trained["results"]["kural"]
    assert answer["no_reply"] == [row["dbytes"] == 0 and row["spkts"] >= rules.MIN_SOURCE_PACKETS for row in rows]
    assert answer["high_ttl"] == [row["sttl"] >= rules.TTL_THRESHOLD and row["state"] == rules.FINISHED_STATE for row in rows]
    assert answer["examples"] == [int(a or b) for a, b in zip(answer["no_reply"], answer["high_ttl"])]


def test_models_match_project(trained, data, monkeypatch):
    X_train, X_val, y_train, y_val = data["parts"]
    # Random Forest burada yok: iki kere eğitmek uzun sürüyor, kodu diğer ikisiyle aynı.
    quick = {name: model for name, model in train_models.build_models().items() if name != "random_forest"}
    monkeypatch.setattr(train_models, "build_models", lambda: quick)
    for name, pipeline in train_models.train_all_models(X_train, y_train).items():
        expected = metrics.calculate_metrics(y_val, pipeline.predict(X_val))
        assert trained["results"][name]["f1"] == expected["f1"]


def test_hybrid_and_exam_match_project(trained, data):
    _, X_val, _, y_val = data["parts"]
    decisions = hybrid.predict_hybrid(X_val, train_models.load_model("random_forest"))
    expected = metrics.calculate_metrics(y_val, decisions)
    assert trained["results"]["birlestir"]["together"] == {"missed": expected["fn"], "false_alarm": expected["fp"]}
    X_test, y_test = data_loader.split_features_and_label(data_loader.load_test())
    expected, exam = evaluate.evaluate_all(X_test, y_test, "random_forest")["hybrid"], trained["results"]["sina"]
    assert (exam["rows"], exam["caught"], exam["false_alarm"]) == (len(X_test), expected["recall"], expected["fpr"])


def test_every_step_is_timed(trained):
    assert all(result["seconds"] >= 0 for result in trained["results"].values())


# ---------- 2. final-project değişiyor mu? ----------
def test_project_is_untouched(trained):
    assert trained["before"] == trained["after"]


# ---------- 3. Gösterdiklerimiz gerçekten var mı? ----------
@pytest.mark.parametrize("page", PAGES, ids=lambda page: page["id"])
def test_code_pieces_exist(page):
    source = (adimlar.SRC_DIR / page["file"]).read_text(encoding="utf-8").splitlines()
    for code, _ in page["code"]:
        lines = [number for number, line in enumerate(source, start=1) if code.split("...")[0] in line]
        assert lines == [sunucu.find_line(page["file"], code)], f"{page['file']}: {code}"


def test_every_project_file_is_explained():
    shown = {page["file"] for page in PAGES} | set(re.findall(r"\w+\.py", " ".join(page["helpers"] for page in PAGES)))
    assert shown == {path.name for path in adimlar.SRC_DIR.glob("*.py")}


def test_every_screen_has_notes_and_terms(client):
    texts = client.get("/api/yazilar").get_json()
    assert len(texts["pages"]) == len(PAGES)
    for screen in [texts["home"], texts["tree"], *texts["pages"]]:
        assert len(screen["notes"]) == 2 and all(topic and text for topic, text in screen["notes"])
        assert len(screen["terms"]) >= 3 and all(term and meaning for term, meaning in screen["terms"])


def files_in(items, folder=PROJECT_DIR):
    """Ağaçtaki dosyalar: yolu -> açıklaması. Klasörlerin içine de girer."""
    files = {}
    for name, text, *inside in items:
        files.update(files_in(inside[0], folder / name) if inside else {folder / name: text})
    return files


def test_tree_is_the_real_folder(client):
    shown = files_in(client.get("/api/yazilar").get_json()["tree"]["inside"])
    # Noktayla başlayanlar (.gitkeep gibi) ve programın ürettikleri ağaçta yok.
    real = {path for path in PROJECT_DIR.rglob("*") if path.is_file() and path.suffix not in (".joblib", ".pyc")
            and not any(part.startswith(".") for part in path.relative_to(PROJECT_DIR).parts)}
    assert set(shown) == real
    assert all(shown.values())


def test_raw_lines_are_from_the_data_files(trained, data):
    for page, file in ((PAGES[0], data_loader.TRAIN_FILE), (PAGES[5], data_loader.TEST_FILE)):
        real = file.read_text(encoding="utf-8-sig").splitlines()
        assert all(any(line.startswith(raw) for line in real) for raw in page["raw"])
    # "Oku" ekranında soldaki satırlar ile sağdaki tablo aynı 5 bağlantı olmalı.
    ids = [int(raw.split(",")[0]) for raw in PAGES[0]["raw"][1:]]
    rows = data["train"].set_index("id").loc[ids, adimlar.SHOWN_COLUMNS + ["label"]]
    assert rows.to_dict(orient="records") == trained["results"]["oku"]["examples"]


def test_numbers_in_sentences_match_project(data):
    """Projede bu sayılardan biri değişirse metinler.py'daki cümle de değişmeli."""
    assert (preprocessing.VALIDATION_SIZE, rules.TTL_THRESHOLD, rules.MIN_SOURCE_PACKETS) == (0.2, 62, 2)
    assert (hybrid.ML_THRESHOLD, hybrid.UNSURE_THRESHOLD) == (0.5, 0.3)
    assert (data["X"].shape[1], len(features.SELECTED_FEATURES)) == (42, 9)
    assert train_models.build_models()["random_forest"].n_estimators == 100


# ---------- 4. "Dene" ----------
@pytest.mark.parametrize("kind", adimlar.SAMPLE_TYPES)
def test_decision_matches_hybrid_rule(trained, client, kind):
    for _ in range(5):
        answer = client.get(f"/api/dene/{kind}").get_json()
        expected, _ = hybrid.hybrid_decision(answer["no_reply"], answer["high_ttl"], answer["probability"])
        assert answer["decision"] == data_loader.LABEL_NAMES[expected]
        assert answer["actual"] == ("NORMAL" if kind == "normal" else "ATTACK")


# ---------- 5. Ters giden şeyler ----------
def test_wrong_addresses(client):
    assert client.post("/api/adim/olmayan").status_code == 404
    assert client.get("/api/dene/olmayan").status_code == 404
    assert client.get("/sayfa/..%2fadimlar.py").status_code == 404


def test_trying_before_training(tmp_path, monkeypatch):
    monkeypatch.setattr(adimlar, "SUMMARY_FILE", tmp_path / "ozet.json")
    client = sunucu.create_app().test_client()
    assert client.get("/api/yazilar").get_json()["model_ready"] is False
    answer = client.get("/api/dene/dos")
    assert (answer.status_code, answer.get_json()["error"]) == (409, "Önce modeli eğitin.")


def test_missing_data_file(tmp_path, monkeypatch):
    monkeypatch.setattr(data_loader, "TRAIN_FILE", tmp_path / "yok.csv")
    answer = sunucu.create_app().test_client().post("/api/adim/oku")
    assert answer.status_code == 409 and "final-project/data" in answer.get_json()["error"]


def test_skipped_steps_run_first(monkeypatch):
    ran = []
    for name in adimlar.STEPS:
        monkeypatch.setitem(sunucu.STEPS, name, lambda training, name=name: ran.append(name) or {})
    client, order = sunucu.create_app().test_client(), list(adimlar.STEPS)
    client.post("/api/adim/birlestir")
    assert ran == order[:7]                                 # önceki altısı kendiliğinden çalıştı
    client.post("/api/adim/sina")
    assert ran == order                                     # tekrar baştan başlamadı
    client.post("/api/adim/oku")
    client.post("/api/adim/kural")
    assert ran[8:] == ["oku", "kural"]                      # "oku" yeni bir eğitim başlattı
