# Email Security Feature

The Trust-Aware AI Agent now includes a lightweight email-security analysis feature.

## What it detects
- Financial information and payment requests
- Passwords, PINs, OTPs and API keys
- Personal identifiers
- Confidential-information indicators
- Suspicious credential requests
- Urgent payment language
- Impersonation language
- Account suspension threats
- Suspicious HTTP/shortened URLs

## How to use it
1. Place your Google OAuth client file in the project as `credentials.json`.
2. Run the Flask application.
3. Open `/email-security` from the home page.
4. The system reads recent inbox messages, analyzes their content, and displays the risk classification.
5. High-risk messages receive the `HUMAN_REVIEW` recommendation.
6. Results are stored in the `email_security_events` SQLite table.

## Gmail authorization
The feature requires both `gmail.send` and `gmail.readonly` scopes. Because the previous project token may only contain the send scope, delete the old `token.json` once and authorize the application again when enabling this feature.

## Important
Do not commit `credentials.json` or `token.json` to GitHub or share them publicly.
