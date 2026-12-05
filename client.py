# Yazilim Laboratuvari I - Homework 3
# Server'dan olaylari alir, ozetler ve yuksek onemli olaylari CSV'ye yazar.

import csv
import json
import os
from urllib import error, request


API_URL = "http://127.0.0.1:8000/api/events"
CSV_FILE = os.path.join(os.path.dirname(__file__), "high_events.csv")


def get_events(url=API_URL, timeout=5):
    try:
        # Sunucudan gelen JSON'u Python listesine ceviriyoruz.
        with request.urlopen(url, timeout=timeout) as response:
            events = json.loads(response.read().decode("utf-8"))

        # Beklenmeyen veri geldiyse programin hata vermesini engelliyoruz.
        if not isinstance(events, list):
            print("API'den beklenen formatta veri gelmedi.")
            return None
        for event in events:
            if not isinstance(event, dict) or not all(
                field in event for field in ("id", "severity", "type")
            ) or event["severity"] not in ("low", "medium", "high"):
                print("API'den beklenen formatta veri gelmedi.")
                return None

        print("API baglantisi basarili.")
        return events

    except error.HTTPError as exc:
        print("HTTP hatasi:", exc.code)
    except error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            print("API istegi zaman asimina ugradi.")
        else:
            print("API sunucusuna baglanilamadi.")
    except TimeoutError:
        print("API istegi zaman asimina ugradi.")
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Sunucudan gelen JSON verisi okunamadi.")

    return None


def save_high_events(high_events):
    # newline parametresi Windows'ta bos satir olusmasini onler.
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "severity", "type"])
        for event in high_events:
            writer.writerow([event["id"], event["severity"], event["type"]])


def main():
    events = get_events(API_URL, timeout=5)
    if events is None:
        return

    # Olay sayilarini hesapliyoruz.
    low = 0
    medium = 0
    high = 0
    high_events = []

    for event in events:
        if event["severity"] == "low":
            low += 1
        elif event["severity"] == "medium":
            medium += 1
        elif event["severity"] == "high":
            high += 1
            high_events.append(event)

    print("\nToplam olay:", len(events))
    print("\nSeverity dagilimi:")
    print("LOW   :", low)
    print("MEDIUM:", medium)
    print("HIGH  :", high)
    print("\nHIGH SEVERITY EVENTS")

    for event in high_events:
        print("ID:", event["id"])
        print("Type:", event["type"])
        print()

    try:
        save_high_events(high_events)
        print("High severity olaylari high_events.csv dosyasina kaydedildi.")
    except OSError as exc:
        print("CSV dosyasi kaydedilemedi:", exc)


if __name__ == "__main__":
    main()
