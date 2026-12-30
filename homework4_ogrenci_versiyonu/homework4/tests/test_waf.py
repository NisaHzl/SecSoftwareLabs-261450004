"""Mini WAF için temel testler. Çalıştırma: python -m unittest discover -s tests -v"""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from normalizer import normalize
from detector import detect_attack
from main import analyze_request, main, KLASOR


class WafTests(unittest.TestCase):
    def test_normalize_bosluklar(self):
        self.assertEqual(normalize(" OR     1=1 "), "or 1=1")

    def test_url_decode(self):
        self.assertEqual(normalize("%27%20OR%201%3D1"), "' or 1=1")

    def test_iki_defa_encoded(self):
        self.assertEqual(normalize("%2527%2520OR%25201%253D1"), "' or 1=1")

    def test_normal_istek(self):
        self.assertEqual(analyze_request({
            "src_ip": "10.0.0.1", "method": "GET", "url": "/home"
        })["action"], "ALLOW")

    def test_sql_injection(self):
        self.assertEqual(detect_attack("/products?id=1' OR 1=1--"), "SQL_INJECTION")

    def test_encoded_sqli(self):
        normal = "/products?id=1' OR 1=1--"
        encoded = "/products?id=1%27%20OR%201%3D1--"
        self.assertEqual(detect_attack(normal), detect_attack(encoded))

    def test_yeni_sqli_kurali(self):
        self.assertEqual(detect_attack("/admin?q=DROP TABLE users"), "SQL_INJECTION")

    def test_xss(self):
        self.assertEqual(detect_attack("/search?q=%3Cscript%3Ealert(1)"), "XSS")

    def test_yeni_xss_kurali(self):
        self.assertEqual(detect_attack("/q?x=<img onerror=alert(1)>"), "XSS")

    def test_traversal(self):
        self.assertEqual(detect_attack("/files?name=../../etc/passwd"), "PATH_TRAVERSAL")

    def test_yeni_traversal_kurali(self):
        self.assertEqual(detect_attack("/files/.."), "PATH_TRAVERSAL")

    def test_false_positive(self):
        self.assertEqual(detect_attack("/search?q=SQL UNION SELECT tutorial"), "SQL_INJECTION")

    def test_severity(self):
        result = analyze_request({
            "src_ip": "10.0.0.1", "method": "GET", "url": "/files?name=../x"
        })
        self.assertEqual((result["severity"], result["action"]), ("MEDIUM", "BLOCK"))

    def test_eksik_alan(self):
        self.assertEqual(analyze_request({"src_ip": "10.0.0.1"})["action"], "INVALID")
        self.assertEqual(analyze_request({"method": "GET", "url": "/home"})["action"], "INVALID")

    def test_bos_url_ve_yanlis_tip(self):
        self.assertEqual(analyze_request({
            "src_ip": "10.0.0.1", "method": "GET", "url": ""
        })["action"], "INVALID")
        self.assertEqual(analyze_request({
            "src_ip": "10.0.0.1", "method": "GET", "url": 123
        })["action"], "INVALID")
        self.assertEqual(analyze_request(None)["action"], "INVALID")

    def test_csv_sadece_saldirilar(self):
        # Gerçek test dosyasını geçici bir CSV'ye yazdırıp kontrol ediyoruz.
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "alerts.csv"
            self.assertEqual(main(KLASOR / "test_requests.json", output), 0)
            with open(output, newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 9)
            self.assertTrue(all(row["action"] == "BLOCK" for row in rows))

    def test_json_sayilari(self):
        with open(KLASOR / "test_requests.json", encoding="utf-8") as file:
            requests = json.load(file)
        self.assertEqual(len(requests), 12)
        results = [analyze_request(request) for request in requests]
        self.assertEqual(sum(r["action"] == "ALLOW" for r in results), 3)
        self.assertEqual(sum(r["action"] == "BLOCK" for r in results), 9)

    def test_gecersiz_json(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "hatali.json"
            filename.write_text("{yanlis json", encoding="utf-8")
            self.assertEqual(main(filename, Path(folder) / "a.csv"), 1)

    def test_json_liste_olmali(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "hatali.json"
            filename.write_text('{"url": "/home"}', encoding="utf-8")
            self.assertEqual(main(filename, Path(folder) / "a.csv"), 1)

    def test_hatalı_kayit_programi_durdurmaz(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            file = folder / "data.json"
            file.write_text(json.dumps([
                {"src_ip": "a", "method": "GET", "url": "/home"},
                {"src_ip": "b", "method": "GET"},
                {"src_ip": "c", "method": "GET", "url": "/?file=../secret"},
                None
            ]), encoding="utf-8")
            self.assertEqual(main(file, folder / "alerts.csv"), 0)
            with open(folder / "alerts.csv", newline="", encoding="utf-8") as csv_file:
                rows = list(csv.DictReader(csv_file))
            self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
