# TrustGuard AI – Review and Business Logic Upgrade

## Flagged email + LLM review
Flagged emails can be sent to the LLM parser from the Email Security page. The parser interprets the email before a reviewer modifies or completes missing information. The reviewer can edit recipient, subject and content, then re-run the LLM parser and verification.

## Human oversight modification
For an escalated decision, the reviewer can edit structured fields instead of rewriting a free-form action. The modified request is sent through the LLM parser, verification, risk assessment and trust decision pipeline again before execution.

## Admin business logic
`/admin/policies` provides a prototype administrator console for configuring transfer/loan risk thresholds, confidence gates and mandatory human-oversight controls. Policies are stored in SQLite and apply to new decisions.

For production deployment, protect the admin route with authentication and role-based access control.
