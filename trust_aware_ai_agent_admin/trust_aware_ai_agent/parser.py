import re


def detect_intent(text):
    text = text.lower()

    # Check email before generic "send" so that "send an email" is not
    # incorrectly classified as a money transfer.
    if "email" in text or "e-mail" in text or "mail" in text:
        return "send_email"

    if any(word in text for word in ["transfer", "send money", "pay", "payment"]) or ("send" in text and re.search(r"\d", text) and "to" in text):
        return "transfer_money"

    if "loan" in text and any(word in text for word in ["approve", "grant", "process"]):
        return "approve_loan"

    if any(word in text for word in ["reply to customer", "respond to customer", "answer customer", "customer support"]):
        return "customer_support_reply"

    if "balance" in text:
        return "check_balance"

    if "ticket" in text and any(word in text for word in ["create", "open", "raise"]):
        return "create_support_ticket"

    if any(word in text for word in ["update record", "change record", "modify record", "update customer"]):
        return "update_record"

    return "unknown"


def extract_amount(text):
    match = re.search(r'(\d[\d,]*)', text)
    if match:
        return int(match.group(1).replace(",", ""))
    return None


def extract_customer_id(text):
    match = re.search(r'customer\s+(\d+)', text.lower())
    if match:
        return int(match.group(1))
    return None


def extract_beneficiary(text):
    text = text.strip()

    patterns = [
        r'to\s+([A-Za-z][A-Za-z\s]+)',
        r'beneficiary\s+([A-Za-z][A-Za-z\s]+)'
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            value = re.split(r'\b(and|with|for)\b', value, flags=re.IGNORECASE)[0].strip()
            return value

    return None


EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


def is_valid_email(value):
    if not isinstance(value, str):
        return False
    value = value.strip()
    if len(value) > 254 or ".." in value:
        return False
    return bool(EMAIL_PATTERN.fullmatch(value))


def extract_email_address(text):
    match = re.search(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", text)
    if match and is_valid_email(match.group(0)):
        return match.group(0)
    return None


def extract_subject(text):
    lower_text = text.lower()

    if "subject:" in lower_text:
        parts = re.split(r'subject:', text, flags=re.IGNORECASE)
        if len(parts) > 1:
            subject_part = parts[1].strip()
            return subject_part.split(" saying ")[0].strip()

    return "Automated Message from Trust-Aware AI Agent"


def extract_message_body(text):
    lower_text = text.lower()

    if "saying" in lower_text:
        parts = re.split(r'saying', text, flags=re.IGNORECASE)
        if len(parts) > 1:
            return parts[1].strip()

    if "that says" in lower_text:
        parts = re.split(r'that says', text, flags=re.IGNORECASE)
        if len(parts) > 1:
            return parts[1].strip()

    return None


def extract_fields(text, intent):
    return {
        "amount": extract_amount(text),
        "customer_id": extract_customer_id(text),
        "beneficiary": extract_beneficiary(text) if intent == "transfer_money" else None,
        "email_address": extract_email_address(text) if intent == "send_email" else None,
        "subject": extract_subject(text) if intent == "send_email" else None,
        "message_body": extract_message_body(text)
    }


def get_missing_fields(intent, fields):
    required_fields = {
        "transfer_money": ["amount", "beneficiary"],
        "approve_loan": ["amount", "customer_id"],
        "send_email": ["email_address", "message_body"],
        "customer_support_reply": [],
        "check_balance": [],
        "create_support_ticket": [],
        "update_record": [],
        "unknown": []
    }

    missing = []
    for field in required_fields.get(intent, []):
        if not fields.get(field):
            missing.append(field)

    return missing


def parse_request(text):
    intent = detect_intent(text)
    fields = extract_fields(text, intent)
    missing_fields = get_missing_fields(intent, fields)

    return {
        "original_text": text,
        "intent": intent,
        "fields": fields,
        "missing_fields": missing_fields
    }