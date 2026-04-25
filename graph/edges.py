from graph.state import ExpenseState

APPROVAL_THRESHOLD = 250.0


def _has_missing(state: ExpenseState) -> bool:
    return (
        state.get("amount") is None
        or not state.get("category")
        or not state.get("description")
        or not state.get("date")
    )


def after_collect(state: ExpenseState) -> str:
    return "collect_info" if _has_missing(state) else "validate_category"


def after_validate(state: ExpenseState) -> str:
    return "collect_info" if state.get("status") == "invalid_category" else "check_receipt"


def after_receipt_check(state: ExpenseState) -> str:
    return "request_receipt" if state.get("status") == "pending_receipt" else "check_total"


def after_total(state: ExpenseState) -> str:
    return "notify_vp" if (state.get("monthly_total") or 0) > APPROVAL_THRESHOLD else "submit_expense"
