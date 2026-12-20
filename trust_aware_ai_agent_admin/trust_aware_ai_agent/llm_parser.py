import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"

SYSTEM_PROMPT = """
You are the Natural Language Understanding module of a Trust-Aware AI Agent.

Your job is to extract structured information.

Supported intents are:

- transfer_money
- send_email
- approve_loan
- customer_support
- unknown

Always return ONLY valid JSON.

Use EXACTLY this schema:

{
    "intent": "...",

    "fields": {
        "amount": null,
        "beneficiary": null,
        "recipient": null,
        "subject": null,
        "content": null,
        "issue": null
    },

    "confidence": 0.95
}

Rules:

- amount must be a number
- beneficiary is the person receiving money
- recipient is an email address
- subject is the email subject if available
- content is the email body
- issue is the customer's problem
- confidence must be between 0 and 1
- Missing values must be null
- Never include markdown
- Never explain anything
- Output JSON only
"""

def normalize_result(result):
    """Ensure every parsed result has the same schema."""

    default = {
        "intent": "unknown",
        "fields": {
            "amount": None,
            "beneficiary": None,
            "recipient": None,
            "subject": None,
            "content": None,
            "issue": None
        },
        "confidence": 0.0
    }

    # Intent
    default["intent"] = result.get("intent", "unknown")

    # Confidence
    default["confidence"] = result.get("confidence", 0.0)

    # Merge fields
    fields = result.get("fields", {})

    for key in default["fields"]:
        if key in fields:
            default["fields"][key] = fields[key]
    recipient = default["fields"]["recipient"]

    if recipient:
        if recipient.startswith("[") and "mailto:" in recipient:
            start = recipient.find("mailto:") + len("mailto:")
            end = recipient.find(")", start)
            default["fields"]["recipient"] = recipient[start:end]
    return default

def parse_with_llm(user_request):

    prompt = SYSTEM_PROMPT + "\n\nRequest:\n" + user_request

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "qwen2.5:3b",
            "prompt": prompt,
            "stream": False
        }
    )

    response.raise_for_status()

    result = response.json()

    parsed = json.loads(result["response"])

    return normalize_result(parsed)

