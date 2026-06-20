import operator
from typing import Annotated, Any, Dict, List, TypedDict


class AgentState(TypedDict, total=False):
    user_request: str
    intent: str
    budget: float
    family_size: int
    days: int
    shopping_mode: str
    city: str
    user_lat: float
    user_lng: float
    diet: str
    dietary_preferences: List[str]
    meal_types: List[str]
    conversation_history: List[Dict[str, Any]]
    memory: Dict[str, Any]
    memory_updates: Dict[str, Any]
    ai_used: bool
    ai_model: str
    planner_ai_used: bool
    planner_model: str
    db: Any
    meal_plan: List[Dict[str, Any]]
    retrieved_recipes: List[Dict[str, Any]]
    ingredients: List[Dict[str, Any]]
    shopping_result: Dict[str, Any]
    vendor_recommendations: List[Dict[str, Any]]
    total_cost: float
    reasoning: str
    meal_plan_reasoning: str
    assistant_response: str
    error: str
    trace: Annotated[List[Dict[str, Any]], operator.add]
