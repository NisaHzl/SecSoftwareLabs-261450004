# Yazilim Laboratuvari I - Homework 2
# JSONL dosyasindan FAILED olaylarini okuyup IP kontrolu yapan program.

import csv
import json
import re
from pathlib import Path

# Dersin baslangic kodundaki veri yolu korundu.
# events.jsonl, homework2 ile ayni seviyedeki datasets klasorunde olmali.
DATA = Path(__file__).parents[1] / "datasets" / "events.jsonl"
CSV_FILE = Path(__file__).parent / "failed_events.csv"

# Dort adet, noktayla ayrilmis 1-3 basamakli sayi kontrolu (IPv4).
IP_RE = re.compile(r"^[0-9]{1,3}(\.[0-9]{1,3}){3}$")


def valid_ip(ip):
    """IP adresinin IPv4 biciminde olup olmadigini kontrol eder."""
    if not isinstance(ip, str):
        return False

    if not IP_RE.fullmatch(ip):
        return False

    # Regex sadece bicimi kontrol eder. Her sayi ayrica 0-255 olmali.
    for parca in ip.split("."):
        if int(parca) > 255:
            return False
        # 01 veya 001 gibi yazimlari kabul etmiyoruz.
        if len(parca) > 1 and parca.startswith("0"):
            return False

    return True


def process_events(data_file, csv_file):
    """JSONL dosyasini okur, filtreler ve CSV olusturur."""
    total = 0
    failed = 0
    valid_failed = 0
    invalid_json = 0
    csv_rows = []

    # JSONL formatinda her satir ayri bir JSON kaydidir.
    with open(data_file, "r", encoding="utf-8") as file:
        for line_no, line in enumerate(file, start=1):
            if not line.strip():
                continue  # Bos satiri gec.

            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                invalid_json += 1
                print(f"Gecersiz JSON satiri atlandi (satir {line_no}).")
                continue

            if not isinstance(event, dict):
                print(f"JSON kaydi nesne degil, atlandi (satir {line_no}).")
                continue

            total += 1

            if event.get("status") != "FAILED":
                continue

            failed += 1

            if not valid_ip(event.get("src_ip")):
                print(f"Gecersiz IP atlandi (satir {line_no}).")
                continue

            valid_failed += 1
            csv_rows.append({
                "timestamp": event.get("timestamp", ""),
                "event_id": event.get("event_id", ""),
                "src_ip": event.get("src_ip", ""),
                "user": event.get("user", ""),
                "status": event.get("status", "")
            })

    # newline="" CSV dosyasinda fazladan bos satirlari onler.
    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        columns = ["timestamp", "event_id", "src_ip", "user", "status"]
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"Total events: {total}")
    print(f"Failed events: {failed}")
    print(f"Valid IP FAILED events: {valid_failed}")
    print(f"Invalid JSON lines: {invalid_json}")
    print(f"CSV olusturuldu: {Path(csv_file).name}")

    return {
        "total": total,
        "failed": failed,
        "valid_failed": valid_failed,
        "invalid_json": invalid_json
    }


def main():
    try:
        process_events(DATA, CSV_FILE)
    except FileNotFoundError:
        print("Veri dosyasi bulunamadi:", DATA)
        print("Dersin events.jsonl dosyasini datasets klasorune koyun.")
    except (OSError, UnicodeError) as error:
        print("Dosya okuma/yazma hatasi:", error)


if __name__ == "__main__":
    main()
