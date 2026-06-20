"""
LangGraph workflow definition for SmartBasket AI.
"""
from langgraph.graph import StateGraph, END, START
from graph.state import AgentState
from agents.supervisor_agent import run_supervisor
from agents.meal_planner_agent import plan_meals
from agents.ingredient_agent import parse_ingredients
from agents.basket_optimizer_agent import optimize_basket


def create_workflow() -> StateGraph:
    """
    Creates and compiles the LangGraph workflow.
    
    Current Graph Structure:
    START -> supervisor -> meal_planner -> ingredient_parser -> basket_optimizer -> END
    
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
    workflow.add_edge("supervisor", "meal_planner")
    workflow.add_edge("meal_planner", "ingredient_parser")
    workflow.add_edge("ingredient_parser", "basket_optimizer")
    workflow.add_edge("basket_optimizer", END)

    # 4. Compile the workflow
    compiled_app = workflow.compile()
    
    return compiled_app
