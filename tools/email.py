import json
import os
from datetime import datetime

LOG_PATH = os.environ.get("EMAIL_LOG_PATH", "sent-emails.jsonl")
VP_EMAIL = os.environ.get("VP_EMAIL", "vp@acme-corp.example.com")


def send_email(to: str, subject: str, body: str) -> dict:
    record = {
        "to": to,
        "subject": subject,
        "body": body,
        "sent_at": datetime.utcnow().isoformat(),
        "message_id": f"stub-{int(datetime.utcnow().timestamp())}",
    }
    with open(LOG_PATH, "a") as fh:
        fh.write(json.dumps(record) + "\n")
    return {"sent": True, "to": to, "message_id": record["message_id"]}
