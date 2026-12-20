import sqlite3


DATABASE_NAME = "database.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_text TEXT NOT NULL,
            task_type TEXT NOT NULL,
            parsed_intent TEXT,
            parsed_fields TEXT,
            missing_fields TEXT,
            proposed_action TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            confidence_score REAL NOT NULL,
            risk_level TEXT NOT NULL,
            chosen_handler TEXT NOT NULL,
            final_status TEXT,
            tool_result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS oversight_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            decision_id INTEGER NOT NULL,
            reviewer_decision TEXT NOT NULL,
            modified_action TEXT,
            reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (decision_id) REFERENCES decisions (id)
        )
    """)


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_security_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id TEXT,
            sender TEXT,
            subject TEXT,
            risk_level TEXT NOT NULL,
            risk_score INTEGER NOT NULL,
            sensitive INTEGER NOT NULL,
            suspicious INTEGER NOT NULL,
            categories TEXT,
            indicators TEXT,
            recommendation TEXT NOT NULL,
            analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    for column, definition in [
        ("parser_used", "TEXT"),
        ("trust_score", "REAL"),
        ("anomaly_score", "REAL"),
        ("anomaly_reason", "TEXT"),
        ("decision_reasons", "TEXT"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE decisions ADD COLUMN {column} {definition}")
        except sqlite3.OperationalError:
            pass

    conn.commit()
    conn.close()


def save_decision(result):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO decisions (
            request_text,
            task_type,
            parsed_intent,
            parsed_fields,
            missing_fields,
            proposed_action,
            verification_status,
            confidence_score,
            risk_level,
            chosen_handler,
            final_status,
            tool_result, parser_used, trust_score, anomaly_score, anomaly_reason, decision_reasons
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        result["request_text"],
        result["task_type"],
        result.get("parsed_intent"),
        result.get("parsed_fields"),
        result.get("missing_fields"),
        result["proposed_action"],
        result["verification_status"],
        result["confidence_score"],
        result["risk_level"],
        result["chosen_handler"],
        result.get("final_status"),
        result.get("tool_result"),
        result.get("parser_used"),
        result.get("trust_score"),
        result.get("anomaly_score"),
        result.get("anomaly_reason"),
        " | ".join(result.get("decision_reasons", [])),
    ))

    decision_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return decision_id


def update_decision_final_status(decision_id, final_status, proposed_action=None, tool_result=None):
    conn = get_connection()
    cursor = conn.cursor()

    if proposed_action is not None and tool_result is not None:
        cursor.execute("""
            UPDATE decisions
            SET final_status = ?, proposed_action = ?, tool_result = ?
            WHERE id = ?
        """, (final_status, proposed_action, tool_result, decision_id))
    elif proposed_action is not None:
        cursor.execute("""
            UPDATE decisions
            SET final_status = ?, proposed_action = ?
            WHERE id = ?
        """, (final_status, proposed_action, decision_id))
    else:
        cursor.execute("""
            UPDATE decisions
            SET final_status = ?
            WHERE id = ?
        """, (final_status, decision_id))

    conn.commit()
    conn.close()


def save_oversight_review(decision_id, reviewer_decision, modified_action=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO oversight_reviews (
            decision_id,
            reviewer_decision,
            modified_action
        ) VALUES (?, ?, ?)
    """, (decision_id, reviewer_decision, modified_action))

    conn.commit()
    conn.close()


def get_all_decisions():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM decisions
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()
    conn.close()
    return rows

def save_email_security_event(result):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO email_security_events (
            email_id, sender, subject, risk_level, risk_score, sensitive,
            suspicious, categories, indicators, recommendation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        result.get("email_id"), result.get("sender"), result.get("subject"),
        result["risk_level"], result["risk_score"], int(result["sensitive"]),
        int(result["suspicious"]), ", ".join(result.get("categories", [])),
        ", ".join(result.get("indicators", [])), result["recommendation"]
    ))
    event_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return event_id


def get_email_security_events():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM email_security_events ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_recent_decision_stats(limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT risk_level, confidence_score, chosen_handler, final_status FROM decisions ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_policies():
    """Return current business policies, creating defaults when necessary."""
    from policy import DEFAULT_POLICIES
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS business_policies (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    for key, value in DEFAULT_POLICIES.items():
        cursor.execute("INSERT OR IGNORE INTO business_policies (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    cursor.execute("SELECT key, value FROM business_policies")
    rows = cursor.fetchall()
    conn.close()
    result = DEFAULT_POLICIES.copy()
    for row in rows:
        key, value = row["key"], row["value"]
        if key in result:
            try:
                result[key] = float(value) if "." in value else int(value)
            except ValueError:
                result[key] = value
    return result


def update_policies(updates):
    from policy import DEFAULT_POLICIES
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS business_policies (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    for key, value in updates.items():
        if key not in DEFAULT_POLICIES:
            continue
        cursor.execute("INSERT INTO business_policies (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP", (key, str(value)))
    conn.commit()
    conn.close()
    return get_policies()
