"""
adimlar.py - "Modeli eğit" düğmesinin çalıştırdığı adımlar

NE İŞE YARAR?
    Ekrandaki her adım burada bir fonksiyon. Fonksiyonlar işi kendileri yapmaz:
    final-project/src içindeki gerçek fonksiyonları çağırır, ekranda görünecek
    sayıları döndürür. Bu klasör silinse proje aynen çalışır.

SONUÇLAR NEREYE YAZILIYOR?
    Eğitilen modeller final-arayuz-2/kayit klasörüne. final-project/output'a dokunulmaz.
"""

import json
import sys
from pathlib import Path

import pandas as pd

APP_DIR = Path(__file__).resolve().parent
SRC_DIR = APP_DIR.parent / "final-project" / "src"
STORE_DIR = APP_DIR / "kayit"
SUMMARY_FILE = STORE_DIR / "ozet.json"

sys.dont_write_bytecode = True          # final-project içinde __pycache__ klasörü oluşmasın
sys.path.insert(0, str(SRC_DIR))        # projenin dosyalarını import edebilmek için

import api
import data_loader
import evaluate
import hybrid
import input_validation
import metrics
import preprocessing
import rules
import train_models

# save_model ve load_model bu klasörü kullanıyor. Kendi klasörümüzü gösteriyoruz.
train_models.OUTPUT_DIR = STORE_DIR

# Tabloda gösterdiğimiz kolonlar. Kuralların baktığı kolonların aynısı.
SHOWN_COLUMNS = ["spkts", "dbytes", "sttl", "state"]

# Ekrandaki düğme -> test verisindeki attack_cat değeri
SAMPLE_TYPES = {"normal": "Normal", "dos": "DoS", "tarama": "Reconnaissance", "exploit": "Exploits"}


class Training:
    """Eğitim. Bir adımın bulduğu şey burada durur, sonraki adım buradan alır."""

    def __init__(self):
        self.models = {}        # model adı -> eğitilmiş model
        self.results = {}       # model adı -> doğrulama sonucu

    def read_data(self):
        """data_loader.py: veriyi okur, cevapları ayırır."""
        self.train = data_loader.load_train()
        self.X, self.y = data_loader.split_features_and_label(self.train)
        # Ekranda örnek diye gösterilen 5 satır. Sayı sabit olduğu için hep aynı satırlar gelir.
        self.examples = self.train.sample(5, random_state=19)
        return {"rows": len(self.train),
                "examples": self.examples[SHOWN_COLUMNS + ["label"]].to_dict(orient="records")}

    def apply_rules(self):
        """rules.py: iki kuralı bütün satırlara uygular."""
        decisions = rules.predict_with_rules(self.train)
        return {"correct": float((decisions == self.y).mean()),
                "examples": rules.predict_with_rules(self.examples).tolist(),
                # Örnek satırların hangisinde hangi kural sağlandı? Tablodaki o hücreler yanıyor.
                "no_reply": rules.rule_r1_no_reply(self.examples).tolist(),
                "high_ttl": rules.rule_r2_unusual_ttl(self.examples).tolist()}

    def prepare_data(self):
        """preprocessing.py: veriyi ikiye böler, sayıya çevirir."""
        preprocessing.check_data(self.X)
        self.X_train, self.X_val, self.y_train, self.y_val = (
            preprocessing.split_train_validation(self.X, self.y))
        # Örnek satırların sayıya dönmüş hali. Modeller bu işi eğitilirken kendileri yapıyor.
        preprocessor = preprocessing.build_preprocessor().fit(self.X_train)
        columns = preprocessor.get_feature_names_out()
        numbers = pd.DataFrame(preprocessor.transform(self.examples), columns=columns)
        shown = ["dbytes", "sttl", "state_FIN", "state_INT", "state_CON"]
        return {"train": len(self.X_train), "validation": len(self.X_val),
                "examples": numbers[shown].round(2).to_dict(orient="records")}

    def train_model(self, name):
        """train_models.py: bir modeli eğitir, doğrulama verisiyle ölçer, kaydeder."""
        pipeline = train_models.build_pipeline(train_models.build_models()[name])
        pipeline.fit(self.X_train, self.y_train)
        train_models.save_model(name, pipeline)
        self.models[name] = pipeline
        self.results[name] = metrics.calculate_metrics(self.y_val, pipeline.predict(self.X_val))
        return {"f1": self.results[name]["f1"]}

    def combine(self):
        """hybrid.py: en iyi modeli kurallarla birleştirir."""
        self.best_name = train_models.select_best_model(self.results)
        decisions = hybrid.predict_hybrid(self.X_val, self.models[self.best_name])
        together = metrics.calculate_metrics(self.y_val, decisions)
        alone = self.results[self.best_name]
        return {"alone": {"missed": alone["fn"], "false_alarm": alone["fp"]},
                "together": {"missed": together["fn"], "false_alarm": together["fp"]}}

    def final_exam(self):
        """evaluate.py: sistemi, eğitimde hiç kullanılmamış test verisiyle sınar."""
        X_test, y_test = data_loader.split_features_and_label(data_loader.load_test())
        preprocessing.check_data(X_test)
        results = evaluate.evaluate_all(X_test, y_test, self.best_name)
        SUMMARY_FILE.write_text(json.dumps(
            {"best_model": self.best_name, "test_results": results}, indent=2), encoding="utf-8")
        return {"rows": len(X_test), "caught": results["hybrid"]["recall"],
                "false_alarm": results["hybrid"]["fpr"]}


# Çalışma sırası. "Eğit" adımı üç parça, çünkü üç model var.
STEPS = {
    "oku": Training.read_data,
    "kural": Training.apply_rules,
    "hazirla": Training.prepare_data,
    "logistic_regression": lambda training: training.train_model("logistic_regression"),
    "decision_tree": lambda training: training.train_model("decision_tree"),
    "random_forest": lambda training: training.train_model("random_forest"),
    "birlestir": Training.combine,
    "sina": Training.final_exam,
}


class Detector:
    """Son eğitimde kaydedilen modelle tek bir bağlantıya karar verir ("Dene" ekranı)."""

    def __init__(self):
        summary = json.loads(SUMMARY_FILE.read_text(encoding="utf-8"))
        self.exam = summary["test_results"]["hybrid"]
        self.model = train_models.load_model(summary["best_model"])
        self.categories = input_validation.get_known_categories(self.model)
        test = data_loader.load_test()
        # 5 kayıtta modelin eğitimde hiç görmediği bir state var, API onları reddediyor.
        self.test = test[test["state"].isin(self.categories["state"])]

    def try_one(self, kind):
        """Test verisinden rastgele bir bağlantı seçer, api.py'daki fonksiyona sorar."""
        row = self.test[self.test["attack_cat"] == SAMPLE_TYPES[kind]].sample(1)
        connection = row.to_dict(orient="records")[0]
        record = input_validation.validate_features(
            {name: connection[name] for name in input_validation.REQUIRED_FIELDS}, self.categories)
        answer = api.analyze_record(record, self.model)
        return {
            "connection": {name: connection[name] for name in ["service"] + SHOWN_COLUMNS},
            "no_reply": bool(rules.rule_r1_no_reply(record).iloc[0]),
            "high_ttl": bool(rules.rule_r2_unusual_ttl(record).iloc[0]),
            "probability": answer["ml_probability"],
            "decision": answer["hybrid_decision"],
            "actual": data_loader.LABEL_NAMES[connection["label"]],
            "exam": {"caught": self.exam["recall"], "false_alarm": self.exam["fpr"]},
        }


def model_ready():
    """Daha önce bir kere bile eğitim yapıldı mı?"""
    return SUMMARY_FILE.exists() and all(
        train_models.model_file(name).exists() for name in train_models.build_models())
