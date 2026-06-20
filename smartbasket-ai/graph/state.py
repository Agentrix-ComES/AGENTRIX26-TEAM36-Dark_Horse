"""
State definition for the SmartBasket AI LangGraph.
"""
from typing import List, Dict, Any, TypedDict


class AgentState(TypedDict, total=False):
    """
    Represents the state passed between agents in the SmartBasket AI workflow.
    
    Using `total=False` allows nodes in the graph to return partial state updates
    (i.e., only the keys they modify) without violating the TypedDict schema.
    """
    # The original request or query from the user describing their goals/preferences
    user_request: str
    
    # The classified intent of the user request
    intent: str
    
    # Maximum budget constraint in local currency (LKR)
    budget: float
    
    # Number of family members to plan meals and grocery quantities for
    family_size: int
    
    # Number of days the meal plan should cover
    days: int
    
    # Mode of shopping optimization (e.g., 'budget', 'balanced', 'premium', 'organic')
    shopping_mode: str
    
    # The generated recipe/meal plan, structured as a list of daily meal schedules
    meal_plan: List[Dict[str, Any]]
    
    # List of aggregated and quantified ingredients derived from the meal plan
    ingredients: List[Dict[str, Any]]
    
    # Optimized shopping plan detailing specific products, prices, and vendor matches
    shopping_plan: Dict[str, Any]
    
    # Total estimated cost of all items in the shopping plan
    total_cost: float
    
    # Explanatory reasoning behind meal selection, vendor choice, and budget decisions
    reasoning: str


# Alias for modern LangGraph conventions
GraphState = AgentState
