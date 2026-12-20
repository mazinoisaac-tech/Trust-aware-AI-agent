"""Hybrid trust assessment utilities for the Trust-Aware AI Agent."""
from collections import Counter
from database import get_recent_decision_stats, get_policies


def compute_trust_score(confidence, verification_status, risk_level, anomaly_score=0):
    """Return a transparent 0-100 trust score from independent safety signals."""
    verification = 100 if verification_status == "PASS" else 0
    risk_component = {"LOW": 100, "MEDIUM": 65, "HIGH": 20}.get(risk_level, 40)
    anomaly_component = max(0, 100 - anomaly_score)
    score = (
        confidence * 35
        + verification * 30 / 100
        + risk_component * 25 / 100
        + anomaly_component * 10 / 100
    )
    return round(max(0, min(100, score)))


def explain_decision(verification_status, confidence, risk_level, anomaly_score=0, anomaly_reason=None, policies=None):
    reasons = []
    if verification_status != "PASS":
        reasons.append("Required information could not be fully verified")
    else:
        reasons.append("Required information passed verification")
    policies = policies or get_policies()
    if confidence < policies["low_confidence"]:
        reasons.append("Low interpretation confidence")
    elif confidence < policies["medium_confidence"]:
        reasons.append("Moderate interpretation confidence")
    else:
        reasons.append("High interpretation confidence")
    if risk_level == "HIGH":
        reasons.append("High-impact or security-sensitive action detected")
    elif risk_level == "MEDIUM":
        reasons.append("Moderate operational risk detected")
    else:
        reasons.append("Low operational risk detected")
    if anomaly_score >= 50:
        reasons.append(anomaly_reason or "Unusual activity pattern detected")
    return reasons


def assess_behavioral_anomaly(request_text, risk_level, history=None):
    """Lightweight baseline anomaly signal using the user's recent decision history."""
    history = history or []
    if len(history) < 3:
        return 0, None

    recent_risks = [row["risk_level"] for row in history]
    risk_counts = Counter(recent_risks)
    current = risk_counts.get(risk_level, 0)
    total = len(recent_risks)

    if risk_level == "HIGH" and current / total < 0.20:
        return 60, "High-risk request is unusual compared with recent activity"

    text_words = set(request_text.lower().split())
    if any(word in text_words for word in {"urgent", "immediately", "asap"}) and total >= 3:
        return 40, "Urgent language detected in the current request"

    return 0, None
