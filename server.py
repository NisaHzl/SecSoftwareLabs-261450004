# Yazilim Laboratuvari I - Homework 3
# Guvenlik olaylarini HTTP uzerinden paylasan basit API sunucusu.

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


# Olaylar server tarafinda tutuluyor.
EVENTS = [
    {"id": 1, "severity": "low", "type": "port-scan"},
    {"id": 2, "severity": "high", "type": "bruteforce"},
    {"id": 3, "severity": "medium", "type": "failed-login"},
    {"id": 4, "severity": "low", "type": "unknown-device"},
    {"id": 5, "severity": "high", "type": "malware"},
    {"id": 6, "severity": "medium", "type": "suspicious-traffic"},
    {"id": 7, "severity": "low", "type": "unusual-request"},
    {"id": 8, "severity": "high", "type": "suspicious-login"},
]


class SecurityEventHandler(BaseHTTPRequestHandler):
    # Python listesini veya sozlugunu JSON olarak cevaplar.
    def send_json(self, data, status_code=200):
        json_data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(json_data)))
        self.end_headers()
        self.wfile.write(json_data)

    # Gelen GET isteginin adresine gore cevap verilir.
    def do_GET(self):
        if self.path == "/api/events":
            self.send_json(EVENTS)

        elif self.path == "/api/events/high":
            high_events = []
            for event in EVENTS:
                if event["severity"] == "high":
                    high_events.append(event)
            self.send_json(high_events)

        elif self.path == "/api/summary":
            summary = {"total": len(EVENTS), "low": 0, "medium": 0, "high": 0}
            for event in EVENTS:
                summary[event["severity"]] += 1
            self.send_json(summary)

        else:
            self.send_json({"error": "Endpoint not found"}, 404)


def main():
    server = HTTPServer(("127.0.0.1", 8000), SecurityEventHandler)
    print("API sunucusu baslatildi: http://127.0.0.1:8000", flush=True)
    print("Sunucuyu kapatmak icin Ctrl+C tuslayin.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Sunucu kapatildi.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
