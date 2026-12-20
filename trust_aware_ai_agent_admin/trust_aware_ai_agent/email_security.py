import re
from urllib.parse import urlparse


SENSITIVE_PATTERNS = {
    "financial": [
        ("card_number", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
        ("bank_account", re.compile(r"\b(?:account|acct(?:ount)?)\s*(?:number|no\.?|#)?\s*[:\-]?\s*\d{8,12}\b", re.I)),
        ("payment_request", re.compile(r"\b(?:send|transfer|pay|wire)\b.{0,60}\b(?:money|funds|payment|fee|account)\b", re.I)),
    ],
    "credentials": [
        ("password", re.compile(r"\b(?:password|passwd|passcode)\b\s*[:=]?\s*\S+", re.I)),
        ("pin", re.compile(r"\b(?:pin|security\s+code|verification\s+code|otp)\b\s*[:=]?\s*\d{4,8}\b", re.I)),
        ("api_key", re.compile(r"\b(?:api[_ -]?key|secret[_ -]?key|access[_ -]?token)\b\s*[:=]\s*\S+", re.I)),
    ],
    "personal_information": [
        ("phone_number", re.compile(r"\b(?:\+?\d[\d\s().-]{8,}\d)\b")),
        ("national_id", re.compile(r"\b(?:national\s+id|nin|ssn|social\s+security)\b\s*(?:number|no\.?|#)?\s*[:\-]?\s*[A-Z0-9-]{6,}\b", re.I)),
    ],
    "confidential": [
        ("confidential_keyword", re.compile(r"\b(?:confidential|strictly\s+confidential|internal\s+use|private\s+and\s+confidential|do\s+not\s+share)\b", re.I)),
    ],
}

SUSPICIOUS_PATTERNS = [
    ("credential_request", re.compile(r"\b(?:send|share|confirm|verify|provide|enter)\b.{0,80}\b(?:password|pin|otp|verification\s+code|login|credentials)\b", re.I)),
    ("urgent_payment", re.compile(r"\b(?:urgent|immediately|asap|right\s+away)\b.{0,100}\b(?:pay|payment|transfer|wire|send\s+money|fee)\b", re.I)),
    ("impersonation", re.compile(r"\b(?:i am|this is)\b.{0,50}\b(?:your\s+ceo|boss|manager|director|bank|account\s+officer)\b", re.I)),
    ("account_threat", re.compile(r"\b(?:account|service)\b.{0,80}\b(?:suspend|close|terminate|blocked)\b", re.I)),
    ("phishing_language", re.compile(r"\b(?:click|open|follow)\b.{0,80}\b(?:link|button|url)\b", re.I)),
]

URL_PATTERN = re.compile(r"https?://[^\s<>'\"]+", re.I)


def _matched_categories(text):
    categories = []
    indicators = []
    for category, patterns in SENSITIVE_PATTERNS.items():
        for name, pattern in patterns:
            if pattern.search(text):
                if category not in categories:
                    categories.append(category)
                indicators.append(name)
    return categories, indicators


def _suspicious_indicators(text):
    indicators = []
    for name, pattern in SUSPICIOUS_PATTERNS:
        if pattern.search(text):
            indicators.append(name)

    for url in URL_PATTERN.findall(text):
        try:
            parsed = urlparse(url)
            host = parsed.netloc.lower()
            if parsed.scheme == "http" or "@" in host or any(x in host for x in ["bit.ly", "tinyurl.com", "t.co"]):
                indicators.append("suspicious_url")
                break
        except ValueError:
            continue

    return indicators


def analyze_email_content(subject="", sender="", body=""):
    """Classify an email using transparent, lightweight security rules."""
    text = "\n".join([subject or "", sender or "", body or ""])
    sensitive_categories, sensitive_indicators = _matched_categories(text)
    suspicious_indicators = _suspicious_indicators(text)

    score = 0
    score += min(len(sensitive_indicators) * 20, 60)
    score += min(len(suspicious_indicators) * 25, 75)

    if sensitive_indicators:
        score = max(score, 30)

    if suspicious_indicators and sensitive_indicators:
        score += 20

    if score >= 70:
        risk_level = "HIGH"
    elif score >= 25:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "risk_level": risk_level,
        "risk_score": min(score, 100),
        "sensitive": bool(sensitive_indicators),
        "suspicious": bool(suspicious_indicators),
        "categories": sensitive_categories,
        "indicators": sorted(set(sensitive_indicators + suspicious_indicators)),
        "recommendation": "HUMAN_REVIEW" if risk_level == "HIGH" else "ALLOW_WITH_LOG" if risk_level == "LOW" else "REVIEW_RECOMMENDED",
    }
