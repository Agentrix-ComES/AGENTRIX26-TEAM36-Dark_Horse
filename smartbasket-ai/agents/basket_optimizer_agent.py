"""
Basket Optimizer Agent for mapping ingredients to products and optimizing shopping costs.
Implements exact mathematical optimization for Budget, Balanced, and Convenience modes.
"""
import os
import json
import re
import itertools
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()

# Travel cost constant in LKR per km (round-trip factor accounted for in calculations)
COST_PER_KM = 150.0


def get_match_score(ing_name: str, prod_name: str) -> float:
    """
    Computes a similarity score between ingredient name and product name
    using word overlap and substring matching.
    """
    ing_words = set(re.findall(r'\w+', ing_name.lower()))
    prod_words = set(re.findall(r'\w+', prod_name.lower()))
    
    if not ing_words:
        return 0.0
        
    overlap = ing_words.intersection(prod_words)
    if not overlap:
        return 0.0
        
    score = len(overlap) / len(ing_words)
    
    # Boost if ingredient name is found exactly in product name
    if ing_name.lower() in prod_name.lower():
        score += 0.5
        
    return score


def optimize_basket(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Optimizes the basket shopping plan by comparing prices, distance,
    and vendor counts based on the active shopping mode.

    Args:
        state: The current state containing 'ingredients' and 'shopping_mode'.

    Returns:
        The updated state with 'shopping_plan', 'total_cost', and 'reasoning'.
    """
    ingredients = state.get("ingredients", [])
    shopping_mode = state.get("shopping_mode", "Balanced")

    if not ingredients:
        return {
            "shopping_plan": {"items": [], "stores_visited": [], "product_cost": 0.0, "travel_cost": 0.0},
            "total_cost": 0.0,
            "reasoning": "No ingredients available to optimize."
        }

    # 1. Load Local Data (Products & Vendors)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    products_file = os.path.join(base_dir, "data", "products.json")
    vendors_file = os.path.join(base_dir, "data", "vendors.json")

    products = []
    vendors = []
    
    try:
        with open(products_file, "r", encoding="utf-8") as f:
            products = json.load(f)
        with open(vendors_file, "r", encoding="utf-8") as f:
            vendors = json.load(f)
    except Exception as e:
        print(f"Error loading products or vendors data: {e}")
        
    if not vendors:
        # Emergency backup vendors if file is empty
        vendors = [
            {"name": "Keells", "distance": 1.2, "rating": 4.5},
            {"name": "Cargills", "distance": 2.5, "rating": 4.2},
            {"name": "Sunil Stores", "distance": 0.8, "rating": 3.9}
        ]

    # 2. Map Ingredients to Products in DB
    mapped_items = []
    for ing in ingredients:
        best_prod = None
        best_score = -1.0
        
        for prod in products:
            score = get_match_score(ing["name"], prod["name"])
            if score > best_score:
                best_score = score
                best_prod = prod
                
        # If no score matches, create a default estimated product matching the ingredient
        if best_score <= 0 or best_prod is None:
            best_prod = {
                "name": ing["name"],
                "category": "Other",
                "prices": {
                    "Keells": 300.0,
                    "Cargills": 310.0,
                    "Sunil Stores": 280.0
                }
            }
        mapped_items.append((ing, best_prod))

    # 3. Formulate Optimization across Subsets of Vendors
    vendor_map = {v["name"]: v for v in vendors}
    vendor_names = list(vendor_map.keys())
    
    subsets = []
    for r in range(1, len(vendor_names) + 1):
        for subset in itertools.combinations(vendor_names, r):
            subsets.append(list(subset))

    best_eval_score = float('inf')
    best_plan = None
    best_subset = None
    best_product_cost = 0.0
    best_travel_cost = 0.0

    for subset in subsets:
        # Travel Cost = round trip distance to each visited store
        travel_cost = sum(vendor_map[name]["distance"] * 2 * COST_PER_KM for name in subset)
        
        # Inconvenience penalty for visiting multiple stores based on mode
        penalty = 0.0
        if shopping_mode == "Balanced":
            # Add LKR 500 penalty per additional store to discourage excessive splitting
            penalty = (len(subset) - 1) * 500.0
        elif shopping_mode == "Convenience":
            # Force single-store visit by adding massive penalty to multi-store plans
            if len(subset) > 1:
                penalty = float('inf')

        product_cost = 0.0
        item_assignments = []
        possible = True

        for ing, prod in mapped_items:
            # Find cheapest price within this specific subset of vendors
            cheapest_vendor = None
            cheapest_price = float('inf')
            
            for v_name in subset:
                price = prod["prices"].get(v_name)
                if price is not None and price < cheapest_price:
                    cheapest_price = price
                    cheapest_vendor = v_name
            
            if cheapest_vendor is None:
                possible = False
                break
                
            product_cost += cheapest_price
            item_assignments.append({
                "ingredient": ing["name"],
                "quantity": ing["quantity"],
                "matched_product": prod["name"],
                "vendor": cheapest_vendor,
                "price": cheapest_price,
                "all_prices": prod.get("prices", {})
            })

        if not possible:
            continue

        # Total evaluation score includes product + travel + penalty
        eval_score = product_cost + travel_cost + penalty

        if eval_score < best_eval_score:
            best_eval_score = eval_score
            best_plan = item_assignments
            best_subset = subset
            best_product_cost = product_cost
            best_travel_cost = travel_cost

    final_total_cost = best_product_cost + best_travel_cost

    # 4. Generate Explainable Reasoning using Gemini 2.5 Flash
    api_key = os.environ.get("GEMINI_API_KEY")
    reasoning = ""
    
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from graph.llm import llm
            from langchain_core.prompts import ChatPromptTemplate
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", "You are the Basket Optimizer Agent for SmartBasket AI in Sri Lanka. "
                           "Your goal is to explain why the selected shopping plan is mathematically optimal. "
                           "Detail the trade-offs between product prices, store travel distance, and convenience (number of stores)."),
                ("human", "Explain the optimal shopping plan generated. "
                           "Optimization Mode: {shopping_mode}\n"
                           "Stores Visited: {stores_visited}\n"
                           "Product Cost: Rs. {product_cost:,.2f} LKR\n"
                           "Travel Cost (at LKR 150/km round trip): Rs. {travel_cost:,.2f} LKR\n"
                           "Total Cost: Rs. {total_cost:,.2f} LKR\n"
                           "Grocery Items Matched: {plan_data}\n"
                           "Provide a professional, clear, and explainable summary.")
            ])
            
            chain = prompt | llm
            response = chain.invoke({
                "shopping_mode": shopping_mode,
                "stores_visited": ", ".join(best_subset),
                "product_cost": best_product_cost,
                "travel_cost": best_travel_cost,
                "total_cost": final_total_cost,
                "plan_data": json.dumps(best_plan, indent=2)
            })
            
            reasoning = f"[Gemini Basket Optimizer]: {response.content}"
            
        except Exception as e:
            print(f"Gemini Basket optimization reasoning failed: {e}. Falling back to default.")
            
    if not reasoning:
        # Offline fallback explanation
        reasoning = (
            f"[Mathematical Optimizer Fallback]: Selected optimal store subset {best_subset} "
            f"under '{shopping_mode}' mode. Minimizes sum of Product Cost (Rs. {best_product_cost:,.2f}) "
            f"and Travel Cost (Rs. {best_travel_cost:,.2f}) at LKR 150/km round trip."
        )

    shopping_plan = {
        "items": best_plan,
        "stores_visited": best_subset,
        "product_cost": best_product_cost,
        "travel_cost": best_travel_cost
    }

    return {
        "shopping_plan": shopping_plan,
        "total_cost": final_total_cost,
        "reasoning": reasoning
    }
