# Validation Rules — Edge Cases

## Receipt Rules
- The $25 threshold is per meal, not per day
  - Two $20 meals on the same day → no receipts required for either
  - One $30 meal → receipt required
- Accepted formats: photo, PDF, screenshot, email forward
- Lost receipt: employee submits a written statement; flag for manager
  review (not VP approval) regardless of amount

## Running Total Calculation
- Use calendar month, not a rolling 30-day window
- Only **approved** expenses count toward the total — not pending or rejected
- Total resets on the 1st of each month at midnight UTC
- After VP approval, subsequent submissions in the same month still accumulate
  toward the $250 threshold

## Multiple Submissions in One Session
- Treat each meal as a separate line item
- Apply the $25 receipt check per item individually
- Apply the $250 check on the cumulative total after processing all items
- Each meal needs its own receipt — do not batch

## International Travel
- Convert to USD at the exchange rate on the date of the meal
- Use any reputable public rate (e.g. Google Finance, XE)
- Record original currency and amount in the description field
- Same $25 and $250 thresholds apply after conversion

## Near-Threshold Behavior
- If total equals exactly $250, VP approval is NOT required (threshold is >$250)
- If employee asks "how much can I still expense?", calculate and give the
  exact remaining amount
- Always check remaining budget before confirming a submission; warn the
  employee if the submission will trigger VP review before submitting
