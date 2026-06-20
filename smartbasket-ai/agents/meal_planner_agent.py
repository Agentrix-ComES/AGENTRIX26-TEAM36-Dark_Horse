"""
Meal Planner Agent for generating meal plans based on user preferences and constraints.
Integrates ChromaDB retrieval and Gemini 2.5 Flash RAG.
"""
import os
import json
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load system prompts and LLM integration
try:
    from prompts.templates import MEAL_PLANNER_SYSTEM_PROMPT
except ImportError:
    MEAL_PLANNER_SYSTEM_PROMPT = (
        "You are the Meal Planner Agent. Your job is to plan meals for users in Sri Lanka, "
        "taking into local culinary preferences and budget constraints in Sri Lankan Rupees (LKR)."
    )

load_dotenv()


class MealPlanItem(BaseModel):
    day: int = Field(description="The day number of the meal plan (e.g., 1, 2, 3, etc.)")
    meal: str = Field(description="The meal type: 'Breakfast', 'Lunch', or 'Dinner'")
    recipe: str = Field(description="The name of the selected authentic Sri Lankan recipe.")


class MealPlanOutput(BaseModel):
    meal_plan: List[MealPlanItem] = Field(description="List of daily meals planned.")
    reasoning: str = Field(description="Explanation of how the meal plan fits the budget, family size, and preferences.")


def heuristic_meal_plan(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fallback recipe planner when Gemini LLM is unavailable or fails.
    Selects recipes directly from the JSON dataset based on cost level.
    """
    days = state.get("days", 7)
    budget = state.get("budget", 10000.0)
    shopping_mode = state.get("shopping_mode", "Balanced")

    # Load local recipes directly
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    recipes_file = os.path.join(base_dir, "data", "recipes.json")
    
    try:
        with open(recipes_file, "r", encoding="utf-8") as f:
            recipes = json.load(f)
    except Exception:
        # Emergency backup if file is missing
        recipes = [
            {"name": "Parippu (Dhal Curry) with Rice", "cost_level": "Low", "vegetarian": True},
            {"name": "Pol Roti with Lunu Miris", "cost_level": "Low", "vegetarian": True},
            {"name": "Egg Hopper (Biththara Appa)", "cost_level": "Low", "vegetarian": False},
            {"name": "Chicken Curry with Rice", "cost_level": "Medium", "vegetarian": False}
        ]

    # Filter recipes by cost level based on budget/mode
    # For budget mode, prioritize Low cost recipes
    if shopping_mode == "Budget" or budget < 5000:
        candidates = [r for r in recipes if r.get("cost_level") == "Low"]
    else:
        candidates = [r for r in recipes if r.get("cost_level") in ["Low", "Medium"]]
        
    if not candidates:
        candidates = recipes

    # Segregate by meal type suitability (heuristic keywords)
    breakfast_cand = [r for r in candidates if any(k in r["name"].lower() for k in ["roti", "appa", "hopper", "pittu", "idiyappam", "thosai", "idli", "sambol", "kiribath"])]
    lunch_dinner_cand = [r for r in candidates if r not in breakfast_cand or len(breakfast_cand) < 3]

    if not breakfast_cand:
        breakfast_cand = candidates
    if not lunch_dinner_cand:
        lunch_dinner_cand = candidates

    meal_plan = []
    reasoning_parts = [f"Heuristic plan generated for {days} days."]

    for d in range(1, days + 1):
        # Choose meals sequentially using modulo arithmetic
        b_recipe = breakfast_cand[(d - 1) % len(breakfast_cand)]["name"]
        l_recipe = lunch_dinner_cand[(d * 2) % len(lunch_dinner_cand)]["name"]
        d_recipe = lunch_dinner_cand[(d * 2 + 1) % len(lunch_dinner_cand)]["name"]

        meal_plan.append({"day": d, "meal": "Breakfast", "recipe": b_recipe})
        meal_plan.append({"day": d, "meal": "Lunch", "recipe": l_recipe})
        meal_plan.append({"day": d, "meal": "Dinner", "recipe": d_recipe})

    return {
        "meal_plan": meal_plan,
        "reasoning": "[Heuristic Meal Planner]: " + " ".join(reasoning_parts)
    }


def plan_meals(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates a personalized meal plan by retrieving candidate recipes from
    ChromaDB and executing a RAG prompt using Gemini 2.5 Flash.

    Args:
        state: The current state containing budget, family_size, days,
               shopping_mode, and user_request.

    Returns:
        The updated state with the 'meal_plan' list and updated 'reasoning'.
    """
    user_request = state.get("user_request", "")
    budget = state.get("budget", 10000.0)
    family_size = state.get("family_size", 4)
    days = state.get("days", 7)
    shopping_mode = state.get("shopping_mode", "Balanced")

    # 1. Retrieve Candidate Recipes from ChromaDB
    retrieved_recipes = []
    try:
        from rag.build_vector_store import query_recipes
        # Determine filter to apply based on shopping mode
        filter_dict = {}
        if shopping_mode == "Budget":
            filter_dict["cost_level"] = "Low"
            
        # Build query string based on user request or fallbacks
        search_query = user_request if user_request else "popular Sri Lankan daily meal curry"
        
        # Retrieve 15 candidate recipes to give the model choices
        retrieved_recipes = query_recipes(search_query, k=15, filter_dict=filter_dict if filter_dict else None)
    except Exception as e:
        print(f"ChromaDB retrieval warning: {e}. Falling back to default retrieval.")
        
    # Format retrieved recipes into context text
    recipes_context = ""
    if retrieved_recipes:
        for idx, r in enumerate(retrieved_recipes):
            recipes_context += f"Candidate {idx+1}:\n{r['description']}\n\n"
    else:
        recipes_context = "No candidate recipes retrieved from database."

    # 2. Check for Gemini API key to run LLM RAG
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from graph.llm import llm
            from langchain_core.prompts import ChatPromptTemplate
            
            # Setup structured output binding
            structured_llm = llm.with_structured_output(MealPlanOutput)
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", f"{MEAL_PLANNER_SYSTEM_PROMPT}\n\n"
                           f"Design a structured meal plan for a family of {family_size} for {days} days, "
                           f"staying within a budget of Rs. {budget:,.2f} LKR. "
                           f"Optimization mode: {shopping_mode}.\n\n"
                           f"Here are candidate recipes retrieved from the vector store for inspiration:\n"
                           f"{recipes_context}"),
                ("human", "Plan Breakfast, Lunch, and Dinner for each of the {days} days using the provided recipes or closely related classic Sri Lankan dishes. User query: {user_request}")
            ])
            
            chain = prompt | structured_llm
            result = chain.invoke({
                "days": days,
                "user_request": user_request if user_request else "Plan daily meals."
            })
            
            # Parse result into list of dicts
            formatted_plan = [
                {"day": item.day, "meal": item.meal, "recipe": item.recipe}
                for item in result.meal_plan
            ]
            
            return {
                "meal_plan": formatted_plan,
                "reasoning": f"[Gemini Meal Planner]: {result.reasoning}"
            }
            
        except Exception as e:
            # Fall back to heuristic planner if LLM call fails
            fallback_res = heuristic_meal_plan(state)
            fallback_res["reasoning"] = f"[LLM Failed - {str(e)}] {fallback_res['reasoning']}"
            return fallback_res
    else:
        # Fall back to heuristic planner if no API key
        return heuristic_meal_plan(state)
