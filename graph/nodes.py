from datetime import datetime
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from graph.llm import get_llm
from graph.state import ExpenseState
from tools.db import get_employee_expenses, record_expense, update_expense_status
from tools.email import VP_EMAIL, send_email

APPROVED = {"client_meals", "team_events", "travel_meals"}
CATEGORY_LABELS = {
    "client_meals": "client meals",
    "team_events": "team events",
    "travel_meals": "travel meals",
}
RECEIPT_THRESHOLD = 25.0
APPROVAL_THRESHOLD = 250.0


class _Details(BaseModel):
    amount: Optional[float] = Field(None, description="Meal amount in USD")
    category: Optional[str] = Field(
        None, description="One of: client_meals, team_events, travel_meals"
    )
    description: Optional[str] = Field(None, description="Brief description of the meal")
    date: Optional[str] = Field(None, description="Date as YYYY-MM-DD")


def _extract(messages: list, state: ExpenseState) -> dict:
    today = datetime.now().strftime("%Y-%m-%d")
    system = (
        f"Extract meal expense details from the conversation. Today is {today}.\n"
        "Map natural language to categories: 'team event/lunch/offsite' → team_events, "
        "'client meal/dinner/lunch' → client_meals, 'travel/airport/hotel meal' → travel_meals.\n"
        "Convert relative dates ('today', 'yesterday') to YYYY-MM-DD.\n"
        "Only extract fields clearly stated. Return null for anything uncertain.\n"
        f"Already known: amount={state.get('amount')}, category={state.get('category')}, "
        f"description={state.get('description')}, date={state.get('date')}"
    )
    llm = get_llm().with_structured_output(_Details)
    result = llm.invoke([SystemMessage(content=system)] + list(messages))
    return {k: v for k, v in result.model_dump().items() if v is not None}


def _missing(state: ExpenseState) -> list[str]:
    out = []
    if state.get("amount") is None:
        out.append("amount (USD)")
    if not state.get("category"):
        out.append("category — client meals, team events, or travel meals")
    if not state.get("description"):
        out.append("description")
    if not state.get("date"):
        out.append("date")
    return out


def collect_info(state: ExpenseState) -> dict:
    msgs = list(state.get("messages") or [])
    extracted = _extract(msgs, state) if msgs else {}
    merged = {**state, **extracted}
    missing = _missing(merged)

    if not missing:
        return extracted

    prompt = "I need a few more details:\n" + "\n".join(f"  • {f}" for f in missing)
    user_input = interrupt(prompt)

    new_msg = HumanMessage(content=user_input)
    re_extracted = _extract(msgs + [new_msg], merged)
    return {"messages": [new_msg], **re_extracted}


def validate_category(state: ExpenseState) -> dict:
    if state.get("category") in APPROVED:
        return {}
    ai_msg = AIMessage(
        content=(
            f"'{state.get('category')}' is not a valid category.\n"
            f"Please use one of: {', '.join(CATEGORY_LABELS.values())}."
        )
    )
    return {"messages": [ai_msg], "category": None, "status": "invalid_category"}


def check_receipt(state: ExpenseState) -> dict:
    if (state.get("amount") or 0) > RECEIPT_THRESHOLD and not state.get("receipt_provided"):
        return {"status": "pending_receipt"}
    return {"status": "receipt_ok"}


def request_receipt(state: ExpenseState) -> dict:
    prompt = (
        f"A receipt is required for expenses over ${RECEIPT_THRESHOLD:.0f}.\n"
        "Provide a path to your receipt (photo or PDF), or type 'lost' if unavailable."
    )
    user_input = interrupt(prompt)
    new_msg = HumanMessage(content=user_input)

    if user_input.strip().lower() == "lost":
        ai_msg = AIMessage(content="No receipt provided — expense flagged for manager review.")
        return {
            "messages": [new_msg, ai_msg],
            "receipt_provided": False,
            "receipt_url": None,
            "status": "receipt_ok",
        }

    ai_msg = AIMessage(content="Receipt received.")
    return {
        "messages": [new_msg, ai_msg],
        "receipt_provided": True,
        "receipt_url": user_input.strip(),
        "status": "receipt_ok",
    }


def check_total(state: ExpenseState) -> dict:
    month = state["date"][:7]
    data = get_employee_expenses(
        state["employee_id"], month, statuses=["approved", "pending_approval"]
    )
    return {"monthly_total": round(data["total"] + state["amount"], 2)}


def submit_expense(state: ExpenseState) -> dict:
    rec = record_expense(
        employee_id=state["employee_id"],
        date=state["date"],
        amount=state["amount"],
        category=state["category"],
        description=state["description"],
        receipt_provided=state.get("receipt_provided", False),
        receipt_url=state.get("receipt_url"),
    )
    update_expense_status(rec["expense_id"], "approved")
    ai_msg = AIMessage(
        content=(
            f"Expense submitted and approved (ID {rec['expense_id']}).\n"
            f"  Amount: ${state['amount']:.2f}  |  "
            f"Category: {CATEGORY_LABELS.get(state['category'], state['category'])}\n"
            f"  Month-to-date total: ${state['monthly_total']:.2f}"
        )
    )
    return {"messages": [ai_msg], "expense_id": rec["expense_id"], "status": "approved"}


def notify_vp(state: ExpenseState) -> dict:
    rec = record_expense(
        employee_id=state["employee_id"],
        date=state["date"],
        amount=state["amount"],
        category=state["category"],
        description=state["description"],
        receipt_provided=state.get("receipt_provided", False),
        receipt_url=state.get("receipt_url"),
    )
    now = datetime.utcnow().isoformat()
    update_expense_status(
        rec["expense_id"], "pending_approval",
        approval_requested_at=now, vp_notified=True,
    )
    send_email(
        to=VP_EMAIL,
        subject=f"VP Approval Required — {state['employee_id']}",
        body=(
            f"Employee: {state['employee_id']}\n"
            f"Expense: ${state['amount']:.2f} — {state['description']} on {state['date']}\n"
            f"Category: {state['category']}\n"
            f"Month-to-date total: ${state['monthly_total']:.2f} "
            f"(exceeds ${APPROVAL_THRESHOLD:.0f} threshold)\n"
            f"Expense ID: {rec['expense_id']}"
        ),
    )
    ai_msg = AIMessage(
        content=(
            f"Expense submitted (ID {rec['expense_id']}) — pending VP approval.\n"
            f"Your month-to-date total of ${state['monthly_total']:.2f} exceeds the "
            f"${APPROVAL_THRESHOLD:.0f} threshold. Your VP has been notified."
        )
    )
    return {"messages": [ai_msg], "expense_id": rec["expense_id"], "status": "pending_approval"}
