# Response Templates

## Receipt Request
> Your **${amount}** expense for *{description}* needs a receipt — it's just
> over the $25 threshold. No worries, just attach a photo, PDF, or forward
> the email receipt and I'll get this submitted right away.

## Submission Confirmed (No Issues)
> ✓ Submitted: **${amount}** for *{description}* on {date}.
> Your running total this month is **${monthly_total}**.

## Submission Confirmed (Approaching Threshold)
> ✓ Submitted: **${amount}** for *{description}* on {date}.
> Your running total this month is **${monthly_total}** — you have
> **${remaining}** left before VP approval is required.

## VP Approval Required — Employee Message
> Your expense has been submitted, but your monthly total is now
> **${monthly_total}**, which requires VP sign-off.
> I've notified **{vp_name}** and you'll hear back within 1–2 business days.
> You'll get a confirmation email either way.

## VP Approval Request — Email to VP
> **Expense approval needed — {employee_name}**
>
> {employee_name} has submitted meal expenses totaling **${monthly_total}**
> this month, which exceeds the $250 threshold.
>
> Most recent submission: **${amount}** for *{description}*
> ({category}) on {date}.
>
> Full expense history this month is attached.
>
> [Approve all]  [Reject]  [Request more information]

## Category Declined
> The category *{attempted_category}* isn't covered under our meal expense
> policy. Approved categories are client meals, team events, and travel meals.
> If you think this should be an exception, reach out to your manager directly
> — they can escalate to HR if needed.
