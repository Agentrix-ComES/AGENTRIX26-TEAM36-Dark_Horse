from langgraph.graph import END, START, StateGraph

from agents.basket_optimizer_agent import optimize_basket
from agents.conversation_agent import respond_conversationally
from agents.ingredient_agent import parse_ingredients
from agents.meal_planner_agent import plan_meals
from agents.response_agent import compose_response
from agents.supervisor_agent import run_supervisor
from agents.vendor_recommendation_agent import recommend_vendors
from graph.state import AgentState


def route_after_supervisor(state: AgentState) -> str:
    return "planning" if state.get("intent") == "planning" else "conversation"


def create_workflow():
    workflow = StateGraph(AgentState)
    workflow.add_node("supervisor", run_supervisor)
    workflow.add_node("conversation_agent", respond_conversationally)
    workflow.add_node("meal_planner", plan_meals)
    workflow.add_node("ingredient_parser", parse_ingredients)
    workflow.add_node("basket_optimizer", optimize_basket)
    workflow.add_node("vendor_recommender", recommend_vendors)
    workflow.add_node("response_composer", compose_response)

    workflow.add_edge(START, "supervisor")
    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {"planning": "meal_planner", "conversation": "conversation_agent"},
    )
    workflow.add_edge("conversation_agent", END)
    workflow.add_edge("meal_planner", "ingredient_parser")
    workflow.add_edge("ingredient_parser", "basket_optimizer")
    workflow.add_edge("basket_optimizer", "vendor_recommender")
    workflow.add_edge("vendor_recommender", "response_composer")
    workflow.add_edge("response_composer", END)
    return workflow.compile()


grocery_workflow = create_workflow()
