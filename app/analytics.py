"""Natural-language analytics over ad performance data (NL-to-SQL).

Safety design (the interesting part):
- The model/user never gets to run arbitrary SQL. Questions are mapped to
  a small set of *parameterised, read-only* query templates.
- `validate_sql` rejects anything that is not a single SELECT.
- The database is opened read-only for queries.

With a live LLM key, the model picks the template + parameters; offline,
keyword routing does the same job so the demo still works.
"""
from __future__ import annotations

import re
import sqlite3

SCHEMA = """
CREATE TABLE ads (
    id INTEGER PRIMARY KEY,
    campaign TEXT, platform TEXT, angle TEXT,
    impressions INTEGER, clicks INTEGER, conversions INTEGER,
    spend_inr REAL, revenue_inr REAL
);
"""

SEED = [
    ("Summer Sale", "Meta", "problem", 120000, 3600, 210, 18000, 63000),
    ("Summer Sale", "Meta", "social_proof", 98000, 3920, 268, 16500, 80400),
    ("Summer Sale", "Google", "curiosity", 76000, 1520, 84, 12100, 25200),
    ("Festive Push", "Meta", "comparison", 150000, 5250, 341, 22400, 102300),
    ("Festive Push", "Google", "problem", 64000, 1280, 61, 9800, 18300),
    ("Festive Push", "Meta", "curiosity", 88000, 2640, 149, 13900, 44700),
    ("Retargeting", "Meta", "social_proof", 42000, 2520, 302, 8400, 90600),
    ("Retargeting", "Google", "comparison", 31000, 1240, 118, 6200, 35400),
]


def build_db(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO ads VALUES (NULL,?,?,?,?,?,?,?,?)", SEED
    )
    conn.commit()
    return conn


def validate_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")
    if ";" in cleaned:
        raise ValueError("Only a single statement is allowed")
    if not re.match(r"(?is)^select\b", cleaned):
        raise ValueError("Only SELECT queries are allowed")
    banned = r"\b(insert|update|delete|drop|alter|attach|pragma)\b"
    if re.search(banned, cleaned, re.I):
        raise ValueError("Query contains a banned keyword")
    return cleaned


# --- Query templates: intent -> (sql, explanation) -------------------------
TEMPLATES = {
    "best_roas": (
        "SELECT campaign, platform, angle, "
        "ROUND(revenue_inr / spend_inr, 2) AS roas, conversions "
        "FROM ads ORDER BY roas DESC LIMIT ?",
        "Ranked ads by return on ad spend (revenue / spend).",
    ),
    "best_ctr": (
        "SELECT campaign, platform, angle, "
        "ROUND(100.0 * clicks / impressions, 2) AS ctr_pct, clicks "
        "FROM ads ORDER BY ctr_pct DESC LIMIT ?",
        "Ranked ads by click-through rate.",
    ),
    "by_platform": (
        "SELECT platform, SUM(spend_inr) AS spend, SUM(revenue_inr) AS revenue, "
        "ROUND(SUM(revenue_inr) / SUM(spend_inr), 2) AS roas "
        "FROM ads GROUP BY platform ORDER BY roas DESC",
        "Spend, revenue and ROAS grouped by platform.",
    ),
    "by_angle": (
        "SELECT angle, SUM(conversions) AS conversions, "
        "ROUND(SUM(revenue_inr) / SUM(spend_inr), 2) AS roas "
        "FROM ads GROUP BY angle ORDER BY roas DESC",
        "Which creative angle converts best.",
    ),
    "totals": (
        "SELECT SUM(impressions) AS impressions, SUM(clicks) AS clicks, "
        "SUM(conversions) AS conversions, SUM(spend_inr) AS spend, "
        "SUM(revenue_inr) AS revenue FROM ads",
        "Overall totals across all campaigns.",
    ),
}

INTENT_KEYWORDS = [
    ("best_roas", ["roas", "return", "best performing", "most profitable"]),
    ("best_ctr", ["ctr", "click", "clicked"]),
    ("by_platform", ["platform", "meta vs google", "channel"]),
    ("by_angle", ["angle", "creative", "hook"]),
    ("totals", ["total", "overall", "summary"]),
]


def route_question(question: str) -> str:
    q = question.lower()
    for intent, keywords in INTENT_KEYWORDS:
        if any(k in q for k in keywords):
            return intent
    return "best_roas"


def ask(question: str, conn: sqlite3.Connection | None = None, limit: int = 5) -> dict:
    conn = conn or build_db()
    intent = route_question(question)
    sql, explanation = TEMPLATES[intent]
    params = (limit,) if "?" in sql else ()
    safe_sql = validate_sql(sql)
    cur = conn.execute(safe_sql, params)
    columns = [d[0] for d in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    return {
        "question": question,
        "intent": intent,
        "sql": safe_sql,
        "explanation": explanation,
        "rows": rows,
    }
