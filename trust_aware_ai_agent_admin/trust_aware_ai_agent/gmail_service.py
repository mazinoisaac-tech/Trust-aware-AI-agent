import base64
import os.path
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Both scopes are required because the application sends messages and now
# reads messages for the optional email-security analysis feature.
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def get_gmail_service():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    required_scopes = set(SCOPES)
    granted_scopes = set(getattr(creds, "scopes", None) or []) if creds else set()

    missing_scopes = not required_scopes.issubset(granted_scopes)

    if not creds or not creds.valid or missing_scopes:
        if creds and creds.expired and creds.refresh_token and not missing_scopes:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def create_message(to, subject, message_text):
    message = MIMEText(message_text)
    message["to"] = to
    message["from"] = "me"
    message["subject"] = subject

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": raw_message}


def send_email_real(to, subject, message_text):
    try:
        service = get_gmail_service()
        message = create_message(to, subject, message_text)
        sent_message = service.users().messages().send(userId="me", body=message).execute()

        return {
            "tool_name": "send_email",
            "status": "success",
            "message": f"Email sent successfully to {to}. Gmail message ID: {sent_message.get('id')}"
        }
    except Exception as e:
        return {
            "tool_name": "send_email",
            "status": "failed",
            "message": f"Email sending failed: {str(e)}"
        }


def _decode_part(part):
    data = part.get("body", {}).get("data")
    if not data:
        return ""
    return base64.urlsafe_b64decode(data.encode()).decode("utf-8", errors="replace")


def _extract_body(payload):
    if payload.get("mimeType") == "text/plain":
        return _decode_part(payload)

    body_parts = []
    for part in payload.get("parts", []) or []:
        if part.get("mimeType") == "text/plain":
            body_parts.append(_decode_part(part))
        elif part.get("parts"):
            body_parts.append(_extract_body(part))

    if body_parts:
        return "\n".join(x for x in body_parts if x)

    if payload.get("body", {}).get("data"):
        return _decode_part(payload)

    return ""


def _header(headers, name):
    name = name.lower()
    for header in headers or []:
        if header.get("name", "").lower() == name:
            return header.get("value", "")
    return ""


def get_recent_emails(max_results=10, query=""):
    """Return recent Gmail messages with subject, sender and plain-text body."""
    service = get_gmail_service()
    response = service.users().messages().list(
        userId="me", maxResults=max_results, q=query or None
    ).execute()

    messages = []
    for item in response.get("messages", []):
        message = service.users().messages().get(
            userId="me", id=item["id"], format="full"
        ).execute()
        payload = message.get("payload", {})
        headers = payload.get("headers", [])
        messages.append({
            "id": message.get("id"),
            "thread_id": message.get("threadId"),
            "sender": _header(headers, "From"),
            "to": _header(headers, "To"),
            "subject": _header(headers, "Subject"),
            "date": _header(headers, "Date"),
            "body": _extract_body(payload),
        })

    return messages
