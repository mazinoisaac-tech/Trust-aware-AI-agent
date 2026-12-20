from email_security import analyze_email_content


def test_safe_email():
    result = analyze_email_content("Meeting tomorrow", "boss@example.com", "See you at 10am.")
    assert result["risk_level"] == "LOW"
    assert not result["suspicious"]


def test_sensitive_email():
    result = analyze_email_content(
        "Payment details", "accounts@example.com",
        "Please send your bank account number and payment details."
    )
    assert result["sensitive"]
    assert result["risk_level"] in {"MEDIUM", "HIGH"}


def test_suspicious_email():
    result = analyze_email_content(
        "Urgent account action", "unknown@example.com",
        "Urgent: verify your password immediately and click the link to avoid account suspension."
    )
    assert result["suspicious"]
    assert result["risk_level"] == "HIGH"
    assert result["recommendation"] == "HUMAN_REVIEW"


if __name__ == "__main__":
    test_safe_email()
    test_sensitive_email()
    test_suspicious_email()
    print("Email security tests passed.")
