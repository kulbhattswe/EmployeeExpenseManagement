#!/usr/bin/env python3
"""
Hook:   check-receipt
Event:  PreToolUse  →  mcp__expense-db__record_expense
Fires:  BEFORE the expense is written to the database.
Action: If amount > $25 and no receipt is attached, DENY the tool call
        and tell Claude to ask the employee for one before retrying.
"""

import json
import sys


def main() -> None:
    data = json.load(sys.stdin)
    tool_input = data.get("tool_input", {})

    amount: float = float(tool_input.get("amount", 0))
    receipt_provided: bool = bool(tool_input.get("receipt_provided", False))

    if amount > 25 and not receipt_provided:
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    f"This expense (${amount:.2f}) exceeds the $25 receipt threshold. "
                    "The record cannot be saved until a receipt is provided. "
                    "Please ask the employee to attach one — a photo, PDF, or email "
                    "forward all work — then retry the submission."
                ),
            }
        }
        print(json.dumps(result))
        sys.exit(2)   # exit 2 = hard deny; Claude cannot override

    # Amount is ≤ $25, or receipt is already present — allow the tool call.
    sys.exit(0)


if __name__ == "__main__":
    main()
