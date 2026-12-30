"""URL içinde SQLi, XSS ve Path Traversal kontrolü yapar."""

import re

from normalizer import normalize
from signatures import SQLI_PATTERNS, XSS_PATTERNS, TRAVERSAL_PATTERNS


def detect_sqli(text):
    for pattern in SQLI_PATTERNS:
        if re.search(pattern, text):
            return True
    return False


def detect_xss(text):
    for pattern in XSS_PATTERNS:
        if re.search(pattern, text):
            return True
    return False


def detect_traversal(text):
    for pattern in TRAVERSAL_PATTERNS:
        if re.search(pattern, text):
            return True
    return False


def detect_attack(request):
    # İstek sözlük şeklinde veya doğrudan URL olarak gelebilir.
    if isinstance(request, dict):
        url = request.get("url", "")
    else:
        url = request

    if not isinstance(url, str) or not url.strip():
        return None

    url = normalize(url)

    if detect_sqli(url):
        return "SQL_INJECTION"
    if detect_xss(url):
        return "XSS"
    if detect_traversal(url):
        return "PATH_TRAVERSAL"

    return None
