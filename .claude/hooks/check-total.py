#!/usr/bin/env python3
"""
Hook:   check-total
Event:  PostToolUse  →  mcp__expense-db__record_expense
Fires:  AFTER the expense has been successfully written to the database.
Action: Query the employee's monthly total. If it exceeds $250, inject
        additionalContext instructing Claude to trigger VP approval.

DATABASE_URL:
  SQLite  (local testing):  expenses.db  or  sqlite:///expenses.db
  Postgres (production):    postgresql://user:pass@host/dbname
"""

import json
import os
import sys


def get_monthly_total(employee_id: str) -> float:
    db_url = os.environ.get("DATABASE_URL", "expenses.db")

    if db_url.endswith(".db") or db_url.startswith("sqlite"):
        import sqlite3
        path = db_url.replace("sqlite:///", "").replace("sqlite://", "")
        conn = sqlite3.connect(path)
        row = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE employee_id = ?
              AND strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
              AND status IN ('approved', 'pending_approval')
            """,
            (employee_id,),
        ).fetchone()
        conn.close()
        return float(row[0])
    else:
        import psycopg2
        conn = psycopg2.connect(db_url)
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT COALESCE(SUM(amount), 0)
                FROM expenses
                WHERE employee_id = %s
                  AND date_trunc('month', date) = date_trunc('month', CURRENT_DATE)
                  AND status IN ('approved', 'pending_approval')
                """,
                (employee_id,),
            )
            return float(cur.fetchone()[0])
        finally:
            conn.close()


def main() -> None:
    data = json.load(sys.stdin)
    tool_input = data.get("tool_input", {})
    employee_id: str = tool_input.get("employee_id", "")

    if not employee_id:
        sys.exit(0)

    total = get_monthly_total(employee_id)

    if total > 250:
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": (
                    f"POLICY THRESHOLD REACHED: {employee_id}'s monthly total is now "
                    f"${total:.2f}, which exceeds the $250 limit. You must now:\n"
                    "1. Update this expense's status to 'pending_approval' in the DB.\n"
                    "2. Invoke the vp-approver subagent to send the VP notification.\n"
                    "3. Tell the employee their submission is pending VP review."
                ),
            }
        }
        print(json.dumps(result))

    # Always exit 0 from PostToolUse — the write already happened.
    sys.exit(0)


if __name__ == "__main__":
    main()
