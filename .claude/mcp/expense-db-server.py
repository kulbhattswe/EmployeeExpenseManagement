#!/usr/bin/env python3
"""
expense-db-server.py — local MCP server for testing the expense system.
Backs the four expense tools with SQLite. No real database required.

Install:  pip install mcp
Run:      python3 .claude/mcp/expense-db-server.py
Config:   set EXPENSE_DB_PATH to change the SQLite file (default: expenses.db)

Tool names exposed (matched by hooks and agents):
  record_expense           → mcp__expense-db__record_expense
  get_expense              → mcp__expense-db__get_expense
  get_employee_expenses    → mcp__expense-db__get_employee_expenses
  update_expense_status    → mcp__expense-db__update_expense_status
"""

import os
import sqlite3
from datetime import datetime
from typing import Optional

from mcp.server.fastmcp import FastMCP

DB_PATH = os.environ.get("EXPENSE_DB_PATH", "expenses.db")
app = FastMCP("expense-db")


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS expenses (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id           TEXT    NOT NULL,
            date                  TEXT    NOT NULL,
            amount                REAL    NOT NULL,
            category              TEXT    NOT NULL,
            description           TEXT    NOT NULL,
            receipt_provided      INTEGER NOT NULL DEFAULT 0,
            receipt_url           TEXT,
            status                TEXT    NOT NULL DEFAULT 'pending_receipt',
            approval_requested_at TEXT,
            vp_notified           INTEGER NOT NULL DEFAULT 0,
            created_at            TEXT    NOT NULL
        );
    """)
    conn.commit()


@app.tool()
def record_expense(
    employee_id: str,
    date: str,
    amount: float,
    category: str,
    description: str,
    receipt_provided: bool = False,
    receipt_url: Optional[str] = None,
) -> dict:
    """Record a new meal expense for an employee.

    category must be one of: client_meals, team_events, travel_meals
    date format: YYYY-MM-DD
    """
    conn = _conn()
    cur = conn.execute(
        """
        INSERT INTO expenses
            (employee_id, date, amount, category, description,
             receipt_provided, receipt_url, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_receipt', ?)
        """,
        (
            employee_id, date, amount, category, description,
            int(receipt_provided), receipt_url,
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    expense_id = cur.lastrowid
    conn.close()
    return {
        "expense_id": expense_id,
        "status": "pending_receipt",
        "employee_id": employee_id,
        "amount": amount,
        "date": date,
        "receipt_provided": receipt_provided,
    }


@app.tool()
def get_expense(expense_id: int) -> dict:
    """Fetch a single expense record by ID."""
    conn = _conn()
    row = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return {"error": f"Expense {expense_id} not found"}
    return dict(row)


@app.tool()
def get_employee_expenses(
    employee_id: str,
    month: str,
    statuses: Optional[list] = None,
) -> dict:
    """Fetch all expenses for an employee in a given month.

    month format: YYYY-MM
    statuses: optional list filter, e.g. ['approved', 'pending_approval']
    """
    conn = _conn()
    if statuses:
        placeholders = ",".join("?" * len(statuses))
        rows = conn.execute(
            f"""
            SELECT * FROM expenses
            WHERE employee_id = ?
              AND strftime('%Y-%m', date) = ?
              AND status IN ({placeholders})
            ORDER BY date
            """,
            [employee_id, month] + list(statuses),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT * FROM expenses
            WHERE employee_id = ?
              AND strftime('%Y-%m', date) = ?
            ORDER BY date
            """,
            (employee_id, month),
        ).fetchall()
    conn.close()
    expenses = [dict(r) for r in rows]
    total = sum(e["amount"] for e in expenses)
    return {"expenses": expenses, "total": round(total, 2), "count": len(expenses)}


@app.tool()
def update_expense_status(
    expense_id: int,
    status: str,
    approval_requested_at: Optional[str] = None,
    vp_notified: bool = False,
) -> dict:
    """Update the status of an expense record.

    Valid statuses: pending_receipt, pending_approval, approved, rejected
    """
    valid = {"pending_receipt", "pending_approval", "approved", "rejected"}
    if status not in valid:
        return {"error": f"Invalid status '{status}'. Must be one of: {sorted(valid)}"}
    conn = _conn()
    conn.execute(
        """
        UPDATE expenses
        SET status                = ?,
            approval_requested_at = COALESCE(?, approval_requested_at),
            vp_notified           = ?
        WHERE id = ?
        """,
        (status, approval_requested_at, int(vp_notified), expense_id),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return {"error": f"Expense {expense_id} not found after update"}
    return dict(row)


if __name__ == "__main__":
    app.run()
