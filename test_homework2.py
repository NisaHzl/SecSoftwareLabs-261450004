"""Homework 2 icin basit otomatik kontroller.
Calistirma: python -m unittest discover -s homework2/tests -v
"""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Klasoru bulup programi ice aktariyoruz.
HOMEWORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOMEWORK))
import week03_regex_json as app


class IPTests(unittest.TestCase):
    def test_valid_ip(self):
        self.assertTrue(app.valid_ip("192.168.1.1"))

    def test_zero_address(self):
        self.assertTrue(app.valid_ip("0.0.0.0"))

    def test_max_octets(self):
        self.assertTrue(app.valid_ip("255.255.255.255"))

    def test_letters_rejected(self):
        self.assertFalse(app.valid_ip("MERHABA"))

    def test_256_rejected(self):
        self.assertFalse(app.valid_ip("256.1.2.3"))

    def test_short_ip_rejected(self):
        self.assertFalse(app.valid_ip("10.0.0"))

    def test_extra_part_rejected(self):
        self.assertFalse(app.valid_ip("10.0.0.1.1"))

    def test_negative_number_rejected(self):
        self.assertFalse(app.valid_ip("-1.2.3.4"))

    def test_spaces_rejected(self):
        self.assertFalse(app.valid_ip(" 10.0.0.1 "))

    def test_leading_zero_rejected(self):
        self.assertFalse(app.valid_ip("192.168.001.1"))

    def test_none_rejected(self):
        self.assertFalse(app.valid_ip(None))

    def test_number_rejected(self):
        self.assertFalse(app.valid_ip(12345))


class EventTests(unittest.TestCase):
    def run_case(self, lines):
        with tempfile.TemporaryDirectory() as folder:
            input_path = Path(folder) / "events.jsonl"
            output_path = Path(folder) / "failed_events.csv"
            input_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            stats = app.process_events(input_path, output_path)
            with output_path.open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            return stats, rows, output_path.exists()

    def test_normal_success_ignored(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "1.2.3.4", "status": "SUCCESS"})
        ])
        self.assertEqual(stats["total"], 1)
        self.assertEqual(stats["failed"], 0)
        self.assertEqual(rows, [])

    def test_failed_saved_with_columns(self):
        row = {"timestamp": "2026-01-01", "event_id": 5,
               "src_ip": "1.2.3.4", "user": "admin", "status": "FAILED"}
        stats, rows, exists = self.run_case([json.dumps(row)])
        self.assertTrue(exists)
        self.assertEqual(stats["valid_failed"], 1)
        self.assertEqual(rows[0]["status"], "FAILED")
        self.assertEqual(rows[0]["src_ip"], "1.2.3.4")
        self.assertEqual(list(rows[0]), ["timestamp", "event_id", "src_ip", "user", "status"])

    def test_invalid_json_skipped_and_next_record_processed(self):
        stats, rows, _ = self.run_case([
            "THIS IS NOT JSON",
            json.dumps({"src_ip": "1.2.3.4", "status": "FAILED"})
        ])
        self.assertEqual(stats["invalid_json"], 1)
        self.assertEqual(stats["total"], 1)
        self.assertEqual(len(rows), 1)

    def test_invalid_ip_not_exported(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "MERHABA", "status": "FAILED"})
        ])
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(stats["valid_failed"], 0)
        self.assertEqual(rows, [])

    def test_ip_out_of_range_not_exported(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "999.8.8.8", "status": "FAILED"})
        ])
        self.assertEqual(stats["valid_failed"], 0)
        self.assertEqual(rows, [])

    def test_missing_ip_not_crash(self):
        stats, rows, _ = self.run_case([
            json.dumps({"status": "FAILED"})
        ])
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(rows, [])

    def test_list_record_not_crash(self):
        stats, rows, _ = self.run_case(["[1,2,3]"])
        self.assertEqual(stats["total"], 0)
        self.assertEqual(rows, [])

    def test_json_null_not_crash(self):
        stats, rows, _ = self.run_case(["null"])
        self.assertEqual(stats["total"], 0)
        self.assertEqual(rows, [])

    def test_empty_line_not_counted(self):
        stats, rows, _ = self.run_case([
            "",
            json.dumps({"src_ip": "1.2.3.4", "status": "FAILED"})
        ])
        self.assertEqual(stats["total"], 1)
        self.assertEqual(len(rows), 1)

    def test_non_failed_not_exported(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "1.2.3.4", "status": "failed"})
        ])
        self.assertEqual(stats["failed"], 0)
        self.assertEqual(rows, [])

    def test_missing_optional_fields_not_crash(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "1.2.3.4", "status": "FAILED"})
        ])
        self.assertEqual(stats["valid_failed"], 1)
        self.assertEqual(rows[0]["user"], "")
        self.assertEqual(rows[0]["timestamp"], "")

    def test_multi_records_counts_and_filtering(self):
        stats, rows, _ = self.run_case([
            json.dumps({"src_ip": "1.2.3.4", "status": "FAILED"}),
            json.dumps({"src_ip": "MERHABA", "status": "FAILED"}),
            json.dumps({"src_ip": "2.3.4.5", "status": "SUCCESS"}),
            "INVALID JSON"
        ])
        self.assertEqual(stats, {"total": 3, "failed": 2, "valid_failed": 1, "invalid_json": 1})
        self.assertEqual(len(rows), 1)

    def test_missing_data_file_raises_file_not_found(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(FileNotFoundError):
                app.process_events(path / "absent.jsonl", path / "output.csv")
            self.assertFalse((path / "output.csv").exists())

    def test_main_without_dataset_reports_error(self):
        with tempfile.TemporaryDirectory() as folder:
            fake_path = Path(folder) / "not_there.jsonl"
            original = app.DATA
            try:
                app.DATA = fake_path
                from contextlib import redirect_stdout
                from io import StringIO
                output = StringIO()
                with redirect_stdout(output):
                    app.main()
                self.assertIn("bulunamadi", output.getvalue())
            finally:
                app.DATA = original


if __name__ == "__main__":
    unittest.main()
