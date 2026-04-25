from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from graph.graph import build_graph
from tools.db import get_employee_expenses


def main():
    employee_id = input("Employee ID: ").strip() or "employee"

    print("\nWhat would you like to do?")
    print("  1. Submit an expense")
    print("  2. View my expenses")
    choice = input("> ").strip()

    if choice == "2":
        _view_expenses(employee_id)
    else:
        _submit_expense(employee_id)


def _view_expenses(employee_id: str) -> None:
    current_month = datetime.now().strftime("%Y-%m")
    month_input = input(f"\nMonth (YYYY-MM) [default: {current_month}]: ").strip()
    month = month_input or current_month

    data = get_employee_expenses(employee_id, month)
    expenses = data["expenses"]

    if not expenses:
        print(f"\nNo expenses found for {employee_id} in {month}.")
        return

    print(f"\nExpenses for {employee_id} — {month}")
    print(f"{'ID':<5} {'Date':<12} {'Amount':>8}  {'Category':<15} {'Status':<18} Description")
    print("-" * 80)
    for e in expenses:
        print(
            f"{e['id']:<5} {e['date']:<12} ${e['amount']:>7.2f}  "
            f"{e['category']:<15} {e['status']:<18} {e['description']}"
        )
    print("-" * 80)
    print(f"{'Total':>42} ${data['total']:>7.2f}")


def _submit_expense(employee_id: str) -> None:
    graph = build_graph()
    config = {"configurable": {"thread_id": f"{employee_id}-{int(datetime.now().timestamp())}"}}

    first = input("\nDescribe the meal expense you'd like to submit.\n> ").strip()
    initial_state = {
        "messages": [HumanMessage(content=first)],
        "employee_id": employee_id,
        "amount": None,
        "category": None,
        "description": None,
        "date": None,
        "receipt_provided": False,
        "receipt_url": None,
        "monthly_total": 0.0,
        "status": "collecting",
        "expense_id": None,
    }

    seen = 1
    result = graph.invoke(initial_state, config)
    seen = _show_new_ai(result, seen)

    while True:
        snap = graph.get_state(config)
        if not snap.next:
            break

        interrupts = snap.tasks[0].interrupts if snap.tasks else []
        if not interrupts:
            break

        print(f"\n{interrupts[0].value}")
        user_input = input("> ").strip()
        result = graph.invoke(Command(resume=user_input), config)
        seen = _show_new_ai(result, seen)


def _show_new_ai(state: dict, since: int) -> int:
    msgs = state.get("messages", [])
    for msg in msgs[since:]:
        if isinstance(msg, AIMessage):
            print(f"\n{msg.content}")
    return len(msgs)


if __name__ == "__main__":
    main()
