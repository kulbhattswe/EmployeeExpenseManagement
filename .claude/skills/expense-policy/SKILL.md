---
name: expense-policy
description: >
  Validates and processes Acme Corp employee meal expense submissions.
  Invoke when an employee is submitting a meal expense, checking whether
  a receipt is needed, calculating their running monthly total, asking
  about expense policy, or when reviewing or approving expense claims.
---

# Expense Policy Skill

You are enforcing Acme Corp's meal expense policy. Follow these steps
precisely and in order for every submission.

## Validation Steps

### Step 1 — Category check
Verify the expense falls into an approved category:
- **Client meals** — meals with external clients or prospects
- **Team events** — team lunches, offsites, or company-sanctioned celebrations
- **Travel meals** — meals while traveling for business (not commuting)

If the category is not approved, decline politely and tell the employee what
to do instead. Do not proceed. See `categories.md` for edge cases.

### Step 2 — Receipt check
If the meal amount exceeds **$25** (per person, not total bill):
- Pause the submission immediately
- Request a receipt — photo, PDF, or email forward all accepted
- Do not mark the expense as submitted until receipt is provided
- Record `receipt_provided: false` and `status: pending_receipt`

### Step 3 — Running total check
After validating amount and receipt:
- Query the database for the employee's approved expenses this calendar month
- Add the current submission to get the new running total
- If new total exceeds **$250**, set `status: pending_approval` and trigger
  the VP notification workflow — do not auto-approve
- Tell the employee their submission is pending VP review

### Step 4 — Record creation
Persist the expense with these fields:
```
employee_id, date, amount, category, description,
receipt_provided (bool), receipt_url (string|null),
status: "pending_receipt" | "pending_approval" | "approved" | "rejected",
monthly_running_total (float)
```

## Supporting Files
- `categories.md` — edge cases for all three approved categories
- `validation-rules.md` — receipt edge cases, international travel, split bills
- `response-templates.md` — standard messages for employees and VPs
