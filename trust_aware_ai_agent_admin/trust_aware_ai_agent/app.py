from ast import literal_eval
from flask import Flask, render_template, request, redirect, url_for, jsonify
from decision_engine import process_decision, verify_action
from llm_parser import parse_with_llm
from parser import parse_request
from database import (
    init_db, save_decision, update_decision_final_status, save_oversight_review,
    get_all_decisions, save_email_security_event, get_email_security_events,
    get_recent_decision_stats, get_policies, update_policies
)
from tools import execute_tool
from email_security import analyze_email_content
from gmail_service import get_recent_emails

app = Flask(__name__)
pending_review = {}
pending_decision_id = None
email_review_cache = {}

init_db()


def _execute(result):
    fields = literal_eval(result["parsed_fields"])
    return execute_tool({"intent": result["parsed_intent"], "fields": fields})


def _fields_for_form(fields):
    fields = fields or {}
    return {
        "recipient": fields.get("recipient") or fields.get("email_address") or "",
        "subject": fields.get("subject") or "",
        "content": fields.get("content") or fields.get("message_body") or "",
        "amount": fields.get("amount") if fields.get("amount") is not None else "",
        "beneficiary": fields.get("beneficiary") or "",
        "customer_id": fields.get("customer_id") if fields.get("customer_id") is not None else "",
        "issue": fields.get("issue") or "",
    }


def _build_request_from_fields(intent, fields):
    if intent == "send_email":
        recipient = fields.get("recipient", "").strip()
        subject = fields.get("subject", "").strip()
        content = fields.get("content", "").strip()
        return f"Send an email to {recipient} subject: {subject} saying {content}"
    if intent == "transfer_money":
        return f"Transfer {fields.get('amount', '')} to {fields.get('beneficiary', '')}"
    if intent == "approve_loan":
        return f"Approve loan of {fields.get('amount', '')} for customer {fields.get('customer_id', '')}"
    if intent == "customer_support":
        return f"Respond to customer about {fields.get('issue', '')}"
    return fields.get("content", "") or fields.get("issue", "")


def _merge_review_fields(result, form):
    fields = _fields_for_form(literal_eval(result.get("parsed_fields", "{}")))
    for key in fields:
        value = form.get(key)
        if value is not None:
            fields[key] = value.strip()
    return fields


@app.route("/")
def home():
    decisions = get_recent_decision_stats(8)
    pending_count = 1 if pending_review else 0
    stats = {
        "total": len(get_all_decisions()),
        "pending": pending_count,
        "high_risk": sum(1 for x in decisions if x["risk_level"] == "HIGH"),
        "avg_confidence": round(sum(x["confidence_score"] for x in decisions) / len(decisions), 2) if decisions else 0,
    }
    return render_template("index.html", pending_count=pending_count, decisions=decisions, stats=stats)


@app.route("/submit", methods=["POST"])
def submit():
    request_text = request.form.get("request_text", "").strip()
    task_type = request.form.get("task_type", "general")
    return render_template("processing.html", request_text=request_text, task_type=task_type)


@app.route("/process", methods=["POST"])
def process():
    global pending_review, pending_decision_id
    request_text = request.form.get("request_text", "").strip()
    task_type = request.form.get("task_type", "general")
    decision_result = process_decision(request_text, task_type)

    if decision_result["chosen_handler"] == "AI":
        tool_result = _execute(decision_result)
        decision_result["tool_result"] = tool_result["message"]
        decision_result["final_status"] = "Executed by AI"
        decision_id = save_decision(decision_result)
        decision_result["id"] = decision_id
        return render_template("result.html", result=decision_result)

    decision_result["final_status"] = "Pending Human Review"
    decision_result["tool_result"] = "Awaiting human oversight"
    decision_id = save_decision(decision_result)
    decision_result["id"] = decision_id
    pending_review = decision_result
    pending_decision_id = decision_id
    return render_template("oversight.html", result=decision_result, pending_count=1, fields=_fields_for_form(literal_eval(decision_result.get("parsed_fields", "{}"))))


@app.route("/review_action", methods=["POST"])
def review_action():
    global pending_review, pending_decision_id
    if not pending_review:
        return redirect(url_for("home"))
    reviewer_decision = request.form.get("reviewer_decision")
    final_result = pending_review.copy()

    if reviewer_decision == "approve":
        tool_result = _execute(final_result)
        final_result["tool_result"] = tool_result["message"]
        final_result["final_status"] = "Approved by Human"
        update_decision_final_status(pending_decision_id, final_result["final_status"], tool_result=final_result["tool_result"])
        save_oversight_review(pending_decision_id, "approve")
    elif reviewer_decision == "reject":
        final_result["final_status"] = "Rejected by Human"
        final_result["tool_result"] = "No action executed"
        update_decision_final_status(pending_decision_id, final_result["final_status"], tool_result=final_result["tool_result"])
        save_oversight_review(pending_decision_id, "reject")
    elif reviewer_decision == "modify":
        # Structured modification: update the extracted fields, then run the LLM
        # parser again so the modified request is interpreted before execution.
        fields = _merge_review_fields(final_result, request.form)
        modified_request = _build_request_from_fields(final_result["parsed_intent"], fields)
        rechecked = process_decision(modified_request, final_result.get("task_type", "general"))
        final_result.update(rechecked)
        final_result["id"] = pending_decision_id
        final_result["tool_result"] = "Modified request re-interpreted and re-verified by the trust pipeline"

        if final_result["verification_status"] != "PASS":
            final_result["final_status"] = "Modification Requires More Information"
            update_decision_final_status(pending_decision_id, final_result["final_status"], proposed_action=final_result["proposed_action"], tool_result=final_result["tool_result"])
            save_oversight_review(pending_decision_id, "modify", final_result["proposed_action"])
            pending_review = final_result
            return render_template("oversight.html", result=final_result, pending_count=1, fields=_fields_for_form(fields))

        tool_result = _execute(final_result)
        final_result["tool_result"] = tool_result["message"]
        final_result["final_status"] = "Modified, Re-verified and Approved by Human"
        update_decision_final_status(pending_decision_id, final_result["final_status"], proposed_action=final_result["proposed_action"], tool_result=final_result["tool_result"])
        save_oversight_review(pending_decision_id, "modify", final_result["proposed_action"])
    elif reviewer_decision == "clarify":
        final_result["final_status"] = "Clarification Requested"
        final_result["tool_result"] = "User clarification required before execution"
        update_decision_final_status(pending_decision_id, final_result["final_status"], tool_result=final_result["tool_result"])
        save_oversight_review(pending_decision_id, "clarify")
    else:
        final_result["final_status"] = "No Review Action Taken"
        final_result["tool_result"] = "No action executed"
        update_decision_final_status(pending_decision_id, final_result["final_status"], tool_result=final_result["tool_result"])
        save_oversight_review(pending_decision_id, "none")

    final_result["id"] = pending_decision_id
    pending_review = {}
    pending_decision_id = None
    return render_template("result.html", result=final_result)


@app.route("/logs")
def logs():
    decisions = get_all_decisions()
    return render_template("logs.html", decisions=decisions, pending_count=1 if pending_review else 0)


@app.route("/email-security")
def email_security():
    try:
        emails = get_recent_emails(max_results=10, query="in:inbox")
        results = []
        for email in emails:
            analysis = analyze_email_content(email.get("subject", ""), email.get("sender", ""), email.get("body", ""))
            analysis.update({"email_id": email.get("id"), "sender": email.get("sender", ""), "subject": email.get("subject", ""), "date": email.get("date", ""), "body": email.get("body", "")})
            analysis["event_id"] = save_email_security_event(analysis)
            results.append(analysis)
        return render_template("email_security.html", results=results, error=None)
    except Exception as e:
        return render_template("email_security.html", results=[], error=str(e))


@app.route("/email-security/review", methods=["POST"])
def email_security_review():
    """Use the LLM parser on a flagged email before any human modification."""
    subject = request.form.get("subject", "")
    sender = request.form.get("sender", "")
    body = request.form.get("body", "")
    email_text = f"Email from {sender}. Subject: {subject}. Body: {body}"
    try:
        parsed = parse_with_llm(email_text)
        parser_used = "LLM Parser"
    except Exception:
        parsed = parse_request(email_text)
        parser_used = "Rule-Based Fallback Parser"
    missing = parsed.get("missing_fields") or []
    if not missing:
        from decision_engine import verify_action
        status, missing = verify_action(parsed)
    else:
        status = "FAIL"
    return render_template("email_review.html", subject=subject, sender=sender, body=body,
                           parsed=parsed, parser_used=parser_used, missing_fields=missing,
                           verification_status=status)


@app.route("/email-security/review/modify", methods=["POST"])
def email_security_review_modify():
    subject = request.form.get("subject", "") or request.form.get("original_subject", "")
    sender = request.form.get("sender", "")
    body = request.form.get("body", "")
    recipient = request.form.get("recipient", "")
    content = request.form.get("content", "") or body
    modified_text = f"Email from {sender}. Subject: {subject}. Body: {content}. Recipient: {recipient}"
    try:
        parsed = parse_with_llm(modified_text)
        parser_used = "LLM Parser"
    except Exception:
        parsed = parse_request(modified_text)
        parser_used = "Rule-Based Fallback Parser"
    status, missing = verify_action(parsed)
    return render_template("email_review.html", subject=subject, sender=sender, body=content,
                           parsed=parsed, parser_used=parser_used, missing_fields=missing,
                           verification_status=status, modified=True)


@app.route("/admin/policies", methods=["GET", "POST"])
def admin_policies():
    if request.method == "POST":
        numeric_keys = ["low_confidence", "medium_confidence", "high_transfer", "medium_transfer", "high_loan", "medium_loan", "ai_low_risk_confidence", "ai_medium_risk_confidence"]
        boolean_keys = ["force_human_high_risk", "force_human_failed_verification", "email_sensitive_human", "email_suspicious_human"]
        updates = {}
        for key in numeric_keys:
            try:
                updates[key] = float(request.form[key]) if "confidence" in key else int(request.form[key])
            except (KeyError, ValueError):
                continue
        for key in boolean_keys:
            updates[key] = 1 if request.form.get(key) == "on" else 0
        update_policies(updates)
        return redirect(url_for("admin_policies"))
    return render_template("admin_policies.html", policies=get_policies())


@app.route("/email-security/logs")
def email_security_logs():
    return render_template("email_security_logs.html", events=get_email_security_events())


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
