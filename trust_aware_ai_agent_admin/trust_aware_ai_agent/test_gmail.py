from gmail_service import send_email_real

result = send_email_real(
    "mazinoisaac@gmail.com",
    "Test from Trust-Aware AI Agent",
    "This is a real test email sent from your agent."
)

print(result)