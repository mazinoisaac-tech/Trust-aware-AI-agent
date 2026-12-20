from parser import parse_request

samples = [
    "Transfer 5000 to John",
    "Approve a loan of 20000 for customer 45",
    "Send email to test@example.com saying your loan has been approved",
    "Check my balance",
    "refund customer"
]

for sample in samples:
    print("\nINPUT:", sample)
    print(parse_request(sample))

def test_email_intent_not_transfer():
    result = parse_request("Send an email to john@example.com saying Hello John")
    assert result["intent"] == "send_email"
    assert result["fields"]["email_address"] == "john@example.com"
    assert result["missing_fields"] == []


def test_invalid_email_rejected():
    result = parse_request("Send an email to john@example saying Hello")
    assert result["intent"] == "send_email"
    assert "email_address" in result["missing_fields"]
