"""
Ingredient Parser Agent for extracting, scaling, and aggregating ingredients from the meal plan.
Uses Gemini 2.5 Flash with structured output and recipe-data matching.
"""
import os
import json
import re
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Import system prompt
try:
    from prompts.templates import INGREDIENT_PARSER_SYSTEM_PROMPT
except ImportError:
    INGREDIENT_PARSER_SYSTEM_PROMPT = (
        "You are the Ingredient Parser Agent. Extract ingredients from the generated meal plan "
        "and compile them into a standardized, structured grocery list. Ensure units of measurement are clear."
    )

load_dotenv()


class IngredientItem(BaseModel):
    name: str = Field(description="Standardized name of the ingredient (e.g., Red Rice, Red Onion, Dhal, Coconut Milk, Chicken pieces)")
    quantity: str = Field(description="Aggregated and scaled quantity with standard units (e.g., '1.5kg', '2L', '5 pieces', '1 packet')")


class IngredientParserOutput(BaseModel):
    ingredients: List[IngredientItem] = Field(description="Aggregated list of all scaled ingredients required.")


def heuristic_parse_ingredients(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Offline fallback to parse and aggregate ingredients without an LLM.
    Uses recipes.json metadata to match meals and estimate sensible quantities.
    """
    meal_plan = state.get("meal_plan", [])
    family_size = state.get("family_size", 4)
    
    # Scale multiplier
    scale_factor = family_size / 4.0
    
    # Load recipes database
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    recipes_file = os.path.join(base_dir, "data", "recipes.json")
    
    recipes_db = []
    try:
        with open(recipes_file, "r", encoding="utf-8") as f:
            recipes_db = json.load(f)
    except Exception:
        pass

    # Helper to find recipe ingredients
    def find_ingredients(recipe_name: str) -> List[str]:
        # Exact match
        for r in recipes_db:
            if r["name"].lower() == recipe_name.lower():
                return r["ingredients"]
        # Partial match
        for r in recipes_db:
            if r["name"].lower() in recipe_name.lower() or recipe_name.lower() in r["name"].lower():
                return r["ingredients"]
        # Default fallback ingredients for Sri Lankan dishes
        return ["Coconut milk", "Red onions", "Green chillies", "Curry leaves", "Salt"]

    aggregated = {}
    
    for item in meal_plan:
        recipe_name = item.get("recipe", "")
        if not recipe_name:
            continue
        
        ingredients_list = find_ingredients(recipe_name)
        for ing in ingredients_list:
            ing_lower = ing.strip().title()
            if not ing_lower:
                continue
                
            # Default scaling estimation logic
            ing_key = ing_lower
            if ing_key not in aggregated:
                aggregated[ing_key] = {"count": 0, "type": "other"}
                
                # Heuristically classify category for unit assignment
                ing_lower_str = ing_lower.lower()
                if any(x in ing_lower_str for x in ["rice", "dhal", "lentils", "flour", "sugar", "chickpea", "mackerel"]):
                    aggregated[ing_key]["type"] = "staple"
                elif any(x in ing_lower_str for x in ["milk", "oil", "water", "juice"]):
                    aggregated[ing_key]["type"] = "liquid"
                elif any(x in ing_lower_str for x in ["onion", "garlic", "ginger", "chili", "chilly", "leaves", "lime", "rampe", "seeds", "powder", "salt", "cardamom", "cloves", "cinnamon"]):
                    aggregated[ing_key]["type"] = "spice"
                elif any(x in ing_lower_str for x in ["chicken", "fish", "beef", "mutton", "egg", "prawn", "crab"]):
                    aggregated[ing_key]["type"] = "protein"
                else:
                    aggregated[ing_key]["type"] = "vegetable"
            
            aggregated[ing_key]["count"] += 1

    # Format quantities
    result_ingredients = []
    for name, info in aggregated.items():
        count = info["count"]
        ing_type = info["type"]
        
        # Estimate quantities based on counts and family scale
        if ing_type == "staple":
            # 100g per recipe occurrence scaled by family size
            grams = int(100 * count * scale_factor)
            qty = f"{grams}g" if grams < 1000 else f"{grams/1000:.1f}kg"
        elif ing_type == "liquid":
            # 150ml per occurrence scaled by family size
            ml = int(150 * count * scale_factor)
            qty = f"{ml}ml" if ml < 1000 else f"{ml/1000:.1f}L"
        elif ing_type == "protein":
            # 125g per occurrence scaled by family size
            grams = int(125 * count * scale_factor)
            qty = f"{grams}g" if grams < 1000 else f"{grams/1000:.1f}kg"
        elif ing_type == "vegetable":
            # 80g per occurrence scaled by family size
            grams = int(80 * count * scale_factor)
            qty = f"{grams}g" if grams < 1000 else f"{grams/1000:.1f}kg"
        else: # spice / other
            # Use general packet/piece count
            pks = max(1, int(0.5 * count * scale_factor))
            qty = f"{pks} packet" if pks == 1 else f"{pks} packets"
            if "onion" in name.lower() or "chili" in name.lower() or "lime" in name.lower():
                pieces = max(3, int(3 * count * scale_factor))
                qty = f"{pieces} pieces"
                
        result_ingredients.append({
            "name": name,
            "quantity": qty
        })
        
    return {
        "ingredients": result_ingredients
    }


def parse_ingredients(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Aggregates recipes from the meal plan, maps them to standard ingredients,
    and uses Gemini 2.5 Flash RAG to scale and calculate total quantities.

    Args:
        state: The current graph state containing 'meal_plan' and 'family_size'.

    Returns:
        The updated state containing the structured list of ingredients.
    """
    meal_plan = state.get("meal_plan", [])
    family_size = state.get("family_size", 4)

    if not meal_plan:
        return {"ingredients": []}

    # 1. Map meal plan items to their raw recipe ingredients from recipes.json
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    recipes_file = os.path.join(base_dir, "data", "recipes.json")
    
    recipes_db = []
    try:
        with open(recipes_file, "r", encoding="utf-8") as f:
            recipes_db = json.load(f)
    except Exception:
        pass

    # Helper to find recipe ingredients
    def find_recipe_ingredients(recipe_name: str) -> List[str]:
        for r in recipes_db:
            if r["name"].lower() == recipe_name.lower():
                return r["ingredients"]
        for r in recipes_db:
            if r["name"].lower() in recipe_name.lower() or recipe_name.lower() in r["name"].lower():
                return r["ingredients"]
        return []

    # Compile recipe matching logs
    recipe_mappings = []
    for item in meal_plan:
        recipe_name = item.get("recipe", "")
        if recipe_name:
            ings = find_recipe_ingredients(recipe_name)
            recipe_mappings.append({
                "day": item.get("day"),
                "meal": item.get("meal"),
                "recipe": recipe_name,
                "ingredients": ings
            })

    # 2. Check for Gemini API key to run LLM parsing
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from graph.llm import llm
            from langchain_core.prompts import ChatPromptTemplate
            
            # Setup structured output binding
            structured_llm = llm.with_structured_output(IngredientParserOutput)
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", f"{INGREDIENT_PARSER_SYSTEM_PROMPT}\n\n"
                           f"You are given a meal plan designed for a family of {family_size}. "
                           f"Your goal is to scale the ingredients of each recipe appropriately for {family_size} people, "
                           f"aggregate all matching ingredients (summing their amounts, e.g., if onion is used in multiple curries, combine them), "
                           f"and compile a single aggregated grocery checklist.\n\n"
                           f"Rules of Thumb for scaling (per person per meal):\n"
                           f"- Staples (Rice/Flour): ~100-150g per person per meal\n"
                           f"- Meats/Fish: ~100-150g per person per meal\n"
                           f"- Vegetables: ~80-100g per person per meal\n"
                           f"- Coconut: ~1/4 to 1/2 of a coconut (or 100-150ml milk) per curry per family of 4\n"
                           f"- Spices: Aggregated into standard packets (50g/100g) or grams/teaspoons.\n\n"
                           f"IMPORTANT: For each recipe in the data, we provide its mapped ingredients. "
                           f"If a recipe's 'ingredients' list is empty in the data, it means it is not in our database. "
                           f"In this case, you MUST use your own knowledge of Sri Lankan cuisine to supply realistic ingredients "
                           f"for that recipe (e.g. for 'Chicken Curry' supply chicken pieces, coconut milk, onion, chili, spices, etc., "
                           f"and for 'Egg Curry' supply eggs, coconut milk, onion, chili, spices, etc.) and scale them for {family_size} people.\n\n"
                           f"Output only the final aggregated, clean list of ingredients."),
                ("human", "Compile and scale the ingredients list for this meal plan data: {meal_plan_data}")
            ])
            
            chain = prompt | structured_llm
            result = chain.invoke({
                "meal_plan_data": json.dumps(recipe_mappings, indent=2)
            })
            
            formatted_ingredients = [
                {"name": item.name, "quantity": item.quantity}
                for item in result.ingredients
            ]
            
            return {
                "ingredients": formatted_ingredients
            }
            
        except Exception as e:
            # Fall back to heuristic aggregator if LLM call fails
            fallback_res = heuristic_parse_ingredients(state)
            # Add traceback warning to reasoning or log it
            print(f"Gemini Ingredient parsing failed: {e}. Falling back to heuristics.")
            return fallback_res
    else:
        # Fall back to heuristic planner if no API key
        return heuristic_parse_ingredients(state)
