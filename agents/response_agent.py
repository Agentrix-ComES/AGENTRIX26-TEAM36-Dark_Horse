import time
from typing import Any, Dict


def compose_response(state: Dict[str, Any]) -> Dict[str, Any]:
    started = time.perf_counter()
    if state.get("error"):
        message = f"I could not complete this plan: {state['error']}"
    else:
        result = state["shopping_result"]
        meal_names = ", ".join(dict.fromkeys(meal["recipe"] for meal in result["meal_plan"]))
        budget_line = (
            f"You stay Rs. {result['remaining_budget']:,.2f} under budget."
            if result["within_budget"]
            else f"This is Rs. {abs(result['remaining_budget']):,.2f} over budget; try Budget mode or fewer meals."
        )
        message = (
            f"I planned {len(result['meal_plan'])} meal(s): {meal_names}. "
            f"The {result['mode'].title()} workflow splits {len(result['ingredients'])} ingredients across "
            f"{result['shop_count']} vendor(s) for an estimated Rs. {result['total_estimated_cost']:,.2f}, "
            f"including Rs. {result['travel_cost']:,.2f} in travel. {budget_line}"
        )
    duration = int((time.perf_counter() - started) * 1000)
    return {
        "assistant_response": message,
        "trace": [{"agent": "Response Composer", "status": "completed", "summary": "Built the unified chatbot response.", "duration_ms": duration}],
    }
