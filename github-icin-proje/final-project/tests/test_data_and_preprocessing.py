"""
test_data_and_preprocessing.py - Veri okuma ve preprocessing testleri

Senaryo 1: normal ve saldırı kayıtları doğru okunuyor, etiketler ayrılıyor mu?
Senaryo 2: seçilen feature'lar preprocessing'den sonra modele uygun hale geliyor mu?
Senaryo 3: label, attack_cat ve id modele girdi olarak giriyor mu? (girmemeli)
"""

import numpy as np
import pytest

from data_loader import load_csv, split_features_and_label
from features import SELECTED_FEATURES
from preprocessing import check_data
from train_models import build_models, load_model

FORBIDDEN = {"id", "attack_cat", "label"}


def test_row_counts(train_data, test_data, check):
    # Beklenen sayılar proje dokümanında yazıyor.
    check(1, "Train kayıt sayısı", 175341, len(train_data))
    check(1, "Test kayıt sayısı", 82332, len(test_data))


def test_labels_are_separated(train_data, check):
    X, y = split_features_and_label(train_data)
    check(1, "Etiket değerleri", [0, 1], sorted(y.unique().tolist()))
    # attack_cat ile label birbirini tutmalı: label 0 olanların hepsi "Normal".
    normal_types = train_data[train_data["label"] == 0]["attack_cat"].unique().tolist()
    check(1, "label = 0 olan kayıtların türü", ["Normal"], normal_types)
    check(1, "X ve y aynı sayıda satır", len(X), len(y))


def test_missing_file_gives_clear_error(tmp_path):
    # tmp_path: pytest'in verdiği boş geçici klasör. İçinde CSV yok.
    with pytest.raises(FileNotFoundError, match="Veri dosyası bulunamadı"):
        load_csv(tmp_path / "olmayan.csv")


def test_preprocessing_output(X_test, random_forest, check):
    ready = random_forest.named_steps["preprocessor"].transform(X_test)
    # 7 sayısal + 7 state kategorisi + 13 service kategorisi = 27 kolon.
    check(2, "Preprocessing sonrası kolon sayısı", 27, ready.shape[1])
    check(2, "Preprocessing sonrası boş ya da sonsuz değer", 0, int((~np.isfinite(ready)).sum()))


def test_broken_data_is_rejected(X_test, check):
    broken = X_test.head(5).copy()
    broken["sbytes"] = -1
    try:
        check_data(broken)
        actual = "hata yok"
    except ValueError as error:
        actual = str(error)
    check(2, "Bozuk veri (5 satırda negatif bayt)",
          "Sayısal feature'larda 5 negatif değer var.", actual)


def test_forbidden_columns_not_in_models(X_test, check):
    check(3, "X içindeki yasak kolonlar", [], sorted(FORBIDDEN & set(X_test.columns)))
    for name in build_models():
        preprocessor = load_model(name).named_steps["preprocessor"]
        # transformers_: (isim, işlem, kolon listesi). "drop" edilenler modele gitmez.
        used = [column for step, transformer, columns in preprocessor.transformers_
                if step != "remainder" for column in columns]
        check(3, f"{name} modeline giren kolonlar", ", ".join(SELECTED_FEATURES), ", ".join(used))
