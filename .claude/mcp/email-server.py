#!/usr/bin/env python3
"""
email-server.py — stub email MCP server for testing.
Logs every send_email call to sent-emails.jsonl in the project root
instead of sending a real email. Inspect the file to see what the
vp-approver subagent would have sent.

Install:  pip install mcp
Run:      python3 .claude/mcp/email-server.py
"""

import json
import os
from datetime import datetime

from mcp.server.fastmcp import FastMCP

LOG_PATH = os.environ.get("EMAIL_LOG_PATH", "sent-emails.jsonl")
app = FastMCP("email")


@app.tool()
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email.

    In this stub, emails are appended to sent-emails.jsonl instead of
    being delivered. Run  cat sent-emails.jsonl | python3 -m json.tool
    to inspect what was sent.
    """
    record = {
        "to": to,
        "subject": subject,
        "body": body,
        "sent_at": datetime.utcnow().isoformat(),
        "message_id": f"stub-{int(datetime.utcnow().timestamp())}",
    }
    with open(LOG_PATH, "a") as fh:
        fh.write(json.dumps(record) + "\n")

    return {
        "sent": True,
        "to": to,
        "message_id": record["message_id"],
        "note": f"Stub mode — email logged to {LOG_PATH}",
    }


if __name__ == "__main__":
    app.run()
