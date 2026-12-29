import json
import os
import sqlite3
from datetime import datetime


DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "codeauth_history.db",
)

MAX_STORED_CODE_CHARS = 100000


def get_connection(db_path=None):
    """Open a SQLite connection with row access by column name."""
    target = db_path or DB_PATH
    conn = sqlite3.connect(target, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=None):
    """Create the analysis_history table if it does not exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source_name TEXT NOT NULL,
                code_snippet TEXT NOT NULL,
                line_count INTEGER NOT NULL,
                human_likelihood REAL NOT NULL,
                ai_likelihood REAL NOT NULL,
                authorship_classification TEXT NOT NULL,
                authorship_status TEXT NOT NULL,
                quality_score REAL NOT NULL,
                quality_classification TEXT NOT NULL,
                gemini_status TEXT NOT NULL,
                full_result_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def verify_connection(db_path=None):
    """Verify SQLite connectivity and schema availability."""
    target = db_path or DB_PATH
    init_db(target)
    with get_connection(target) as conn:
        conn.execute("SELECT COUNT(*) FROM analysis_history").fetchone()
    return True, target


def save_analysis(code, result, source_name="Pasted code", db_path=None):
    """Persist a completed analysis result and return its new record ID."""
    init_db(db_path)

    authorship = result.get("authorship", {})
    quality = result.get("quality", {})
    preprocessing = result.get("preprocessing", {})

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stored_code = (
        code
        if len(code) <= MAX_STORED_CODE_CHARS
        else code[:MAX_STORED_CODE_CHARS]
        + "\n# ... [Stored code preview truncated] ..."
    )

    line_count = int(preprocessing.get("total_lines", len(code.splitlines())))
    human_likelihood = float(authorship.get("human_likelihood", 50))
    ai_likelihood = float(authorship.get("ai_likelihood", 50))
    authorship_classification = str(
        authorship.get("classification", "Mixed / Uncertain")
    )
    authorship_status = str(result.get("authorship_status", "Unknown"))
    quality_score = float(quality.get("overall_quality_score", 0))
    quality_classification = str(
        quality.get("quality_classification", "Unknown")
    )
    gemini_status = str(quality.get("gemini_status", "Unknown"))
    full_result_json = json.dumps(result)

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analysis_history (
                timestamp,
                source_name,
                code_snippet,
                line_count,
                human_likelihood,
                ai_likelihood,
                authorship_classification,
                authorship_status,
                quality_score,
                quality_classification,
                gemini_status,
                full_result_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                source_name or "Pasted code",
                stored_code,
                line_count,
                human_likelihood,
                ai_likelihood,
                authorship_classification,
                authorship_status,
                quality_score,
                quality_classification,
                gemini_status,
                full_result_json,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_analysis_history(limit=100, db_path=None):
    """Return recent saved analysis summaries ordered newest first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                timestamp,
                source_name,
                line_count,
                human_likelihood,
                ai_likelihood,
                authorship_classification,
                authorship_status,
                quality_score,
                quality_classification,
                gemini_status
            FROM analysis_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(row) for row in rows]


def get_analysis_by_id(record_id, db_path=None):
    """Fetch a single saved analysis record including its parsed report JSON."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT *
            FROM analysis_history
            WHERE id = ?
            """,
            (int(record_id),),
        ).fetchone()

    if row is None:
        return None

    item = dict(row)
    try:
        item["result"] = json.loads(item["full_result_json"])
    except json.JSONDecodeError:
        item["result"] = None
    return item


def delete_analysis(record_id, db_path=None):
    """Delete a single history entry by ID. Returns True if deleted."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM analysis_history WHERE id = ?",
            (int(record_id),),
        )
        conn.commit()
        return cursor.rowcount > 0


def clear_analysis_history(db_path=None):
    """Delete all saved analysis records. Returns number of deleted rows."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM analysis_history")
        conn.commit()
        return cursor.rowcount


if __name__ == "__main__":
    ok, path = verify_connection()
    print(f"SQLite connection verified: {ok} ({path})")
    print(f"Saved records: {len(get_analysis_history())}")
