from typing import Annotated, Optional

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class ExpenseState(TypedDict):
    messages: Annotated[list, add_messages]
    employee_id: str
    amount: Optional[float]
    category: Optional[str]       # client_meals | team_events | travel_meals
    description: Optional[str]
    date: Optional[str]           # YYYY-MM-DD
    receipt_provided: bool
    receipt_url: Optional[str]
    monthly_total: float
    status: str
    expense_id: Optional[int]
