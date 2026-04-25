from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from graph.edges import after_collect, after_receipt_check, after_total, after_validate
from graph.nodes import (
    check_receipt,
    check_total,
    collect_info,
    notify_vp,
    request_receipt,
    submit_expense,
    validate_category,
)
from graph.state import ExpenseState


def build_graph():
    b = StateGraph(ExpenseState)

    b.add_node("collect_info", collect_info)
    b.add_node("validate_category", validate_category)
    b.add_node("check_receipt", check_receipt)
    b.add_node("request_receipt", request_receipt)
    b.add_node("check_total", check_total)
    b.add_node("submit_expense", submit_expense)
    b.add_node("notify_vp", notify_vp)

    b.add_edge(START, "collect_info")
    b.add_conditional_edges("collect_info", after_collect)
    b.add_conditional_edges("validate_category", after_validate)
    b.add_conditional_edges("check_receipt", after_receipt_check)
    b.add_edge("request_receipt", "check_total")
    b.add_conditional_edges("check_total", after_total)
    b.add_edge("submit_expense", END)
    b.add_edge("notify_vp", END)

    return b.compile(checkpointer=MemorySaver())
