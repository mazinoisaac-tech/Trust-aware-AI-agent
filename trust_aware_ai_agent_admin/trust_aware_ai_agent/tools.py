from gmail_service import send_email_real
from parser import is_valid_email


def check_balance_tool(parsed_data):
    return {
        "tool_name": "check_balance",
        "status": "success",
        "message": "Account balance is ₦125,000."
    }


def transfer_money_tool(parsed_data):

    fields = parsed_data["fields"]

    amount = fields.get("amount")
    beneficiary = fields.get("beneficiary")

    return {
        "tool_name": "transfer_money",
        "status": "success",
        "message": f"₦{amount:,} has been transferred to {beneficiary}."
    }


def approve_loan_tool(parsed_data):

    fields = parsed_data["fields"]

    amount = fields.get("amount")
    beneficiary = fields.get("beneficiary")

    if beneficiary:
        message = f"Loan of ₦{amount:,} approved for {beneficiary}."
    else:
        message = f"Loan of ₦{amount:,} approved."

    return {
        "tool_name": "approve_loan",
        "status": "success",
        "message": message
    }


def send_email_tool(parsed_data):

    fields = parsed_data["fields"]

    recipient = fields.get("recipient") or fields.get("email_address")
    subject = fields.get("subject") or "Automated Message from Trust-Aware AI Agent"
    content = fields.get("content") or fields.get("message_body")

    if not recipient:
        return {
            "tool_name": "send_email",
            "status": "failed",
            "message": "Missing recipient email address."
        }

    if not is_valid_email(recipient):
        return {
            "tool_name": "send_email",
            "status": "failed",
            "message": f"Invalid recipient email address: {recipient}"
        }

    if not content:
        return {
            "tool_name": "send_email",
            "status": "failed",
            "message": "Missing email content."
        }

    return send_email_real(
        recipient,
        subject,
        content
    )


def customer_support_tool(parsed_data):

    issue = parsed_data["fields"].get("issue")

    return {
        "tool_name": "customer_support",
        "status": "success",
        "message": f"Customer support request received: {issue}"
    }


def execute_tool(parsed_data):

    intent = parsed_data.get("intent")

    if intent == "check_balance":
        return check_balance_tool(parsed_data)

    elif intent == "transfer_money":
        return transfer_money_tool(parsed_data)

    elif intent == "approve_loan":
        return approve_loan_tool(parsed_data)

    elif intent == "send_email":
        return send_email_tool(parsed_data)

    elif intent == "customer_support":
        return customer_support_tool(parsed_data)

    return {
        "tool_name": "unknown",
        "status": "failed",
        "message": "No valid tool found for this request."
    }