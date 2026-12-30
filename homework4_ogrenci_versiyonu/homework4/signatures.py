"""Saldırıları bulmak için kullanılan basit imzalar."""

# \s+ : bir veya daha fazla boşluk
# \s* : sıfır veya daha fazla boşluk
# \b  : kelime sınırı

SQLI_PATTERNS = [
    r"\bor\s+1\s*=\s*1\b",
    r"\bunion\s+select\b",
    r"\bdrop\s+table\b",    # Benim eklediğim SQLi kuralı
]

XSS_PATTERNS = [
    r"<\s*script\b",
    r"javascript\s*:",
    r"\bonerror\s*=",        # Benim eklediğim XSS kuralı
]

TRAVERSAL_PATTERNS = [
    r"\.\./",
    r"\.\.\\",
    r"/\.\.$",              # Benim eklediğim: /files/.. gibi URL
]

SEVERITY = {
    "SQL_INJECTION": "HIGH",
    "XSS": "HIGH",
    "PATH_TRAVERSAL": "MEDIUM",
}
