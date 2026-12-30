"""Mini WAF: JSON'daki istekleri kontrol eder ve saldırıları CSV'ye yazar."""

import csv
import json
from pathlib import Path

from detector import detect_attack
from signatures import SEVERITY

# Dosyaları main.py'nin bulunduğu klasörde arıyoruz.
KLASOR = Path(__file__).resolve().parent
ALANLAR = ["src_ip", "method", "url", "attack", "severity", "action"]


def analyze_request(request):
    """Bir isteğin saldırı türünü ve ALLOW/BLOCK kararını bulur."""
    result = {
        "src_ip": "", "method": "", "url": "",
        "attack": "NONE", "severity": "NONE", "action": "INVALID",
    }

    if not isinstance(request, dict):
        return result

    # Eksik veya yanlış tipte bilgi varsa o kayıt geçersiz sayılır.
    for field in ("src_ip", "method", "url"):
        value = request.get(field)
        if not isinstance(value, str) or not value.strip():
            return result
        result[field] = value

    attack = detect_attack(request)
    if attack is None:
        result["action"] = "ALLOW"
    else:
        result["attack"] = attack
        result["severity"] = SEVERITY[attack]
        result["action"] = "BLOCK"

    return result


def main(input_path=None, output_path=None):
    if input_path is None:
        input_path = KLASOR / "test_requests.json"
    if output_path is None:
        output_path = KLASOR / "alerts.csv"

    # JSON dosyasını güvenli şekilde okumaya çalışıyoruz.
    try:
        with open(input_path, "r", encoding="utf-8") as file:
            requests = json.load(file)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print("JSON dosyası okunamadı:", error)
        return 1

    if not isinstance(requests, list):
        print("Hata: JSON dosyasının içinde istek listesi olmalı.")
        return 1

    allowed = 0
    blocked = 0
    invalid = 0
    sqli = 0
    xss = 0
    traversal = 0

    try:
        with open(output_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(ALANLAR)

            for number, request in enumerate(requests, start=1):
                result = analyze_request(request)

                print("\n--- Request", number, "---")
                print("IP       :", result["src_ip"] or "(eksik)")
                print("URL      :", result["url"] or "(eksik)")
                print("Attack   :", result["attack"])
                print("Severity :", result["severity"])
                print("Action   :", result["action"])

                if result["action"] == "ALLOW":
                    allowed += 1
                elif result["action"] == "BLOCK":
                    blocked += 1
                    writer.writerow([result[field] for field in ALANLAR])

                    if result["attack"] == "SQL_INJECTION":
                        sqli += 1
                    elif result["attack"] == "XSS":
                        xss += 1
                    elif result["attack"] == "PATH_TRAVERSAL":
                        traversal += 1
                else:
                    invalid += 1
                    print("Uyarı: Eksik veya hatalı istek, işlenmedi.")
    except (OSError, UnicodeError, csv.Error) as error:
        print("CSV dosyası yazılamadı:", error)
        return 1

    print("\n======= ISTATISTIK =======")
    print("Toplam Request :", len(requests))
    print("Allowed        :", allowed)
    print("Blocked        :", blocked)
    print("Invalid        :", invalid)
    print("SQL Injection  :", sqli)
    print("XSS            :", xss)
    print("Path Traversal :", traversal)
    print("CSV kaydı      :", blocked, "saldırı")
    return 0


if __name__ == "__main__":
    main()
