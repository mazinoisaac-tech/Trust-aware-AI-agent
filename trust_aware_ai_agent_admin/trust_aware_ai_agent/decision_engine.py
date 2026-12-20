from ast import literal_eval
from llm_parser import parse_with_llm
from parser import parse_request, is_valid_email
from email_security import analyze_email_content
from database import get_recent_decision_stats, get_policies
from trust_engine import compute_trust_score, explain_decision, assess_behavioral_anomaly


def get_parsed_request(request_text):
    try:
        print("Using LLM parser...")
        return parse_with_llm(request_text), "LLM Parser"
    except Exception as e:
        print("LLM failed:", e)
        print("Using rule-based parser...")
        return parse_request(request_text), "Rule-Based Fallback Parser"


def generate_proposed_action(parsed, request_text, task_type):
    intent = parsed["intent"]
    fields = parsed["fields"]
    if intent == "send_email":
        recipient = fields.get("recipient") or fields.get("email_address")
        subject = fields.get("subject") or "Automated Message from Trust-Aware AI Agent"
        return f"Send email to {recipient} with subject '{subject}'"
    if intent == "transfer_money":
        return f"Transfer ₦{fields.get('amount')} to {fields.get('beneficiary')}"
    if intent == "approve_loan":
        return f"Approve loan of ₦{fields.get('amount')}"
    if intent == "customer_support":
        return f"Respond to customer issue: {fields.get('issue')}"
    return f"Process request: {request_text}"


def verify_action(parsed):
    intent = parsed["intent"]
    fields = parsed["fields"]
    missing = []
    if intent == "unknown":
        missing.append("recognizable intent")
    elif intent == "transfer_money":
        if fields.get("amount") is None: missing.append("amount")
        if fields.get("beneficiary") is None: missing.append("beneficiary")
    elif intent == "send_email":
        recipient = fields.get("recipient") or fields.get("email_address")
        content = fields.get("content") or fields.get("message_body")
        if not recipient:
            missing.append("recipient")
        elif not is_valid_email(recipient):
            missing.append("valid recipient email address")
        if not content:
            missing.append("email content")
    elif intent == "approve_loan":
        if fields.get("amount") is None: missing.append("loan amount")
    return ("FAIL" if missing else "PASS"), missing


def compute_confidence(request_text, verification_status):
    text = request_text.lower().strip()
    if verification_status == "FAIL": return 0.35
    if any(word in text for word in ["urgent", "unknown", "maybe", "possibly"]): return 0.55
    if len(text) > 20: return 0.88
    return 0.72


def assess_risk(parsed, request_text, task_type, policies=None):
    policies = policies or get_policies()
    intent = parsed["intent"]
    fields = parsed["fields"]
    text = request_text.lower()
    if intent == "send_email":
        email_analysis = analyze_email_content(
            subject=fields.get("subject", ""),
            sender=fields.get("recipient") or fields.get("email_address") or "",
            body=fields.get("content") or fields.get("message_body") or request_text,
        )
        return email_analysis["risk_level"], email_analysis
    if intent == "transfer_money":
        amount = fields.get("amount") or 0
        return ("HIGH" if amount >= policies["high_transfer"] else "MEDIUM" if amount >= policies["medium_transfer"] else "LOW"), None
    if intent == "approve_loan":
        amount = fields.get("amount") or 0
        return ("HIGH" if amount >= policies["high_loan"] else "MEDIUM" if amount >= policies["medium_loan"] else "LOW"), None
    if intent == "customer_support": return "MEDIUM", None
    return "LOW", None


def choose_handler(confidence_score, verification_status, risk_level, email_analysis=None, policies=None):
    policies = policies or get_policies()
    if verification_status == "FAIL" and policies["force_human_failed_verification"]:
        return "HUMAN"
    if risk_level == "HIGH" and policies["force_human_high_risk"]:
        return "HUMAN"
    if email_analysis:
        if email_analysis.get("sensitive") and policies["email_sensitive_human"]:
            return "HUMAN"
        if email_analysis.get("suspicious") and policies["email_suspicious_human"]:
            return "HUMAN"
    if risk_level == "LOW" and confidence_score >= policies["ai_low_risk_confidence"]: return "AI"
    if risk_level == "MEDIUM" and confidence_score >= policies["ai_medium_risk_confidence"]: return "AI"
    return "HUMAN"


def process_decision(request_text, task_type):
    parsed, parser_used = get_parsed_request(request_text)
    policies = get_policies()
    proposed_action = generate_proposed_action(parsed, request_text, task_type)
    verification_status, missing_fields = verify_action(parsed)
    confidence_score = min(1.0, max(0.0, float(parsed.get("confidence", compute_confidence(request_text, verification_status))))) if parsed.get("confidence") is not None else compute_confidence(request_text, verification_status)
    if verification_status == "FAIL":
        confidence_score = min(confidence_score, 0.35)
    risk_level, email_analysis = assess_risk(parsed, request_text, task_type, policies)
    history = get_recent_decision_stats()
    anomaly_score, anomaly_reason = assess_behavioral_anomaly(request_text, risk_level, history)
    chosen_handler = choose_handler(confidence_score, verification_status, risk_level, email_analysis, policies)
    trust_score = compute_trust_score(confidence_score, verification_status, risk_level, anomaly_score)
    explanation = explain_decision(verification_status, confidence_score, risk_level, anomaly_score, anomaly_reason, policies)

    return {
        "request_text": request_text,
        "task_type": task_type,
        "parsed_intent": parsed["intent"],
        "parsed_fields": str(parsed["fields"]),
        "missing_fields": str(missing_fields),
        "proposed_action": proposed_action,
        "verification_status": verification_status,
        "confidence_score": confidence_score,
        "risk_level": risk_level,
        "chosen_handler": chosen_handler,
        "parser_used": parser_used,
        "trust_score": trust_score,
        "anomaly_score": anomaly_score,
        "anomaly_reason": anomaly_reason,
        "decision_reasons": explanation,
        "email_analysis": email_analysis,
        "policies_snapshot": policies,
    }
