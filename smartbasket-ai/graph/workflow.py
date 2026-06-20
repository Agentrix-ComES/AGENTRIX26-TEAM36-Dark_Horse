"""
LangGraph workflow definition for SmartBasket AI.
Supports conditional intent-based routing.
"""
from langgraph.graph import StateGraph, END, START
from graph.state import AgentState
from agents.supervisor_agent import run_supervisor
from agents.meal_planner_agent import plan_meals
from agents.ingredient_agent import parse_ingredients
from agents.basket_optimizer_agent import optimize_basket


def route_intent(state: AgentState) -> str:
    """
    Conditional routing function based on supervisor classified intent.
    
    Returns:
        "meal_planner", "basket_optimizer", or "end"
    """
    intent = state.get("intent", "meal_planning")
    if intent == "meal_planning":
        return "meal_planner"
    elif intent == "shopping_list":
        return "basket_optimizer"
    else:
        return "end"


def create_workflow() -> StateGraph:
    """
    Creates and compiles the LangGraph workflow.
    
    Graph Routing:
    START -> supervisor
               ↓ (conditional)
               ├─> meal_planner -> ingredient_parser -> basket_optimizer -> END
               ├─> basket_optimizer -> END
               └─> END
               
    Returns:
        The compiled LangGraph StateGraph instance.
    """
    # 1. Initialize StateGraph with the AgentState schema
    workflow = StateGraph(AgentState)

    # 2. Add agent nodes
    workflow.add_node("supervisor", run_supervisor)
    workflow.add_node("meal_planner", plan_meals)
    workflow.add_node("ingredient_parser", parse_ingredients)
    workflow.add_node("basket_optimizer", optimize_basket)

    # 3. Add edges representing the data flow
    workflow.add_edge(START, "supervisor")
    
    # Conditional routing from supervisor
    workflow.add_conditional_edges(
        "supervisor",
        route_intent,
        {
            "meal_planner": "meal_planner",
            "basket_optimizer": "basket_optimizer",
            "end": END
        }
    )
    
    # Routing edges from other nodes
    workflow.add_edge("meal_planner", "ingredient_parser")
    workflow.add_edge("ingredient_parser", "basket_optimizer")
    workflow.add_edge("basket_optimizer", END)

    # 4. Compile the workflow
    compiled_app = workflow.compile()
    
    return compiled_app
