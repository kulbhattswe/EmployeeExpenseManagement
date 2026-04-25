import os
import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH = os.environ.get("EXPENSE_DB_PATH", "expenses.db")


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


def record_expense(
    employee_id: str,
    date: str,
    amount: float,
    category: str,
    description: str,
    receipt_provided: bool = False,
    receipt_url: Optional[str] = None,
) -> dict:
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
    return {"expense_id": expense_id}


def get_employee_expenses(
    employee_id: str,
    month: str,
    statuses: Optional[list] = None,
) -> dict:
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
    return {"expenses": expenses, "total": round(sum(e["amount"] for e in expenses), 2)}


def update_expense_status(
    expense_id: int,
    status: str,
    approval_requested_at: Optional[str] = None,
    vp_notified: bool = False,
) -> None:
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
    conn.close()
