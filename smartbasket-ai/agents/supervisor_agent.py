"""
Supervisor Agent for orchestrating the SmartBasket AI workflow.
Extracts user constraints and preferences, and classifies intent.
"""
import os
import re
from typing import Dict, Any, Literal, List
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Import system prompt template
try:
    from prompts.templates import SUPERVISOR_SYSTEM_PROMPT
except ImportError:
    SUPERVISOR_SYSTEM_PROMPT = (
        "You are the Supervisor Agent for SmartBasket AI, a grocery and meal planning assistant for Sri Lanka. "
        "Your task is to analyze the user request and classify their intent."
    )

# Load environment variables
load_dotenv()


class IngredientExtraction(BaseModel):
    """
    Structured extraction of a single ingredient from user request.
    """
    name: str = Field(description="Standardized name of the ingredient (e.g. Red Rice, Dhal, Sugar)")
    quantity: str = Field(description="Quantity with unit if specified (e.g. 1kg, 500g, 2 pieces)")


class RequestDetails(BaseModel):
    """
    Structured extraction of user preferences and constraints from their grocery request.
    """
    intent: Literal["greeting", "help", "meal_planning", "shopping_list", "general_conversation"] = Field(
        description="The classified intent of the user message."
    )
    budget: float = Field(
        description="The maximum budget in Sri Lankan Rupees (LKR). Default is 10000.0 if not specified.", 
        default=10000.0
    )
    family_size: int = Field(
        description="The size of the family or number of people. Default is 4 if not specified.",
        default=4
    )
    days: int = Field(
        description="Number of days the plan should cover. Default is 7 if not specified.",
        default=7
    )
    shopping_mode: Literal["Budget", "Balanced", "Convenience"] = Field(
        description="The shopping mode preference: Budget (minimizing cost), Convenience (saving time), Balanced. Default is Balanced.",
        default="Balanced"
    )
    ingredients: List[IngredientExtraction] = Field(
        description="For shopping_list intent, list of items to buy from user query. For other intents, keep empty.",
        default=[]
    )
    reasoning: str = Field(
        description="Friendly direct response text for greeting/help/general_conversation. Extraction explanation for meal_planning/shopping_list."
    )


def heuristic_extract_ingredients(user_request: str) -> List[dict]:
    """
    Heuristically extracts ingredients and quantities from user request text.
    Supports both "Quantity Name" (e.g. "2kg rice") and "Name Quantity" (e.g. "rice 2kg") patterns.
    """
    req_lower = user_request.lower()
    ingredients = []
    stop_words = {"under", "for", "using", "balanced", "mode", "budget", "pax", "days", "day", "family", "people"}
    
    # Pattern A: Quantity first (e.g., "2kg rice", "12 eggs", "1 packet salt")
    pattern_a = r'(\d+(?:\.\d+)?\s*(?:kg|g|l|ml|pieces|piece|packets|packet|bottles|bottle|tins|tin|eggs|egg)?)\s+([a-zA-Z]+)'
    matches_a = re.findall(pattern_a, req_lower)
    for qty, name in matches_a:
        name_clean = name.strip()
        if name_clean and name_clean not in stop_words:
            ingredients.append({
                "name": name_clean.title(),
                "quantity": qty.strip().lower()
            })
            
    # Pattern B: Name first (e.g., "rice 2kg", "eggs 12", "salt 1 packet")
    pattern_b = r'([a-zA-Z]+)\s+(\d+(?:\.\d+)?\s*(?:kg|g|l|ml|pieces|piece|packets|packet|bottles|bottle|tins|tin|eggs|egg)?)'
    matches_b = re.findall(pattern_b, req_lower)
    for name, qty in matches_b:
        name_clean = name.strip()
        if name_clean and name_clean not in stop_words and not any(ing["name"].lower() == name_clean for ing in ingredients):
            ingredients.append({
                "name": name_clean.title(),
                "quantity": qty.strip().lower()
            })
            
    # Default fallback list if no ingredients could be parsed
    if not ingredients:
        ingredients = [
            {"name": "White Rice", "quantity": "1kg"},
            {"name": "Red Lentils (Dhal)", "quantity": "500g"},
            {"name": "Fresh Coconut", "quantity": "2 pieces"},
            {"name": "Table Salt", "quantity": "1 packet"}
        ]
        
    return ingredients


def heuristic_intent_and_extraction(user_request: str) -> dict:
    """
    Regex and keyword-based extraction and classification when LLM fails or is disabled.
    """
    req_lower = user_request.lower().strip().strip('?.!')
    
    # Check for greeting
    greetings = {"hi", "hello", "hey", "greetings", "good morning", "good evening", "yo", "greeting"}
    is_greeting = req_lower in greetings or any(req_lower.startswith(g + " ") for g in greetings)
    
    if is_greeting:
        return {
            "intent": "greeting",
            "budget": 10000.0,
            "family_size": 4,
            "days": 7,
            "shopping_mode": "Balanced",
            "ingredients": [],
            "reasoning": (
                "👋 Welcome to SmartBasket AI!\n\n"
                "I can help you:\n\n"
                "🍽 Plan meals based on your budget.\n"
                "🛒 Generate shopping lists.\n"
                "💰 Optimize shopping costs across vendors.\n\n"
                "Try asking:\n\n"
                "• Plan meals for a family of 4 under Rs.5000.\n"
                "• High-protein meals for 5 days.\n"
                "• Vegetarian meals for a week."
            )
        }
        
    # Check for help
    help_words = {"help", "info", "capabilities", "instructions", "how do i", "how to use", "what can you do", "features"}
    if any(w in req_lower for w in help_words):
        return {
            "intent": "help",
            "budget": 10000.0,
            "family_size": 4,
            "days": 7,
            "shopping_mode": "Balanced",
            "ingredients": [],
            "reasoning": (
                "ℹ️ **SmartBasket AI Capabilities**\n\n"
                "I can assist you with automated meal planning and grocery cost optimization:\n"
                "1. **Structured Sri Lankan Meal Planning**: Generates breakfast, lunch, and dinner plans.\n"
                "2. **Ingredient Scaling**: Automatically scales quantities based on family size and plan duration.\n"
                "3. **Store Comparison & Travel Cost Optimization**: Compares items across Keells, Cargills, and local Sunil Stores, factoring in LKR 150/km round-trip distance.\n"
                "4. **Shopping Modes**:\n"
                "   * *Budget Mode*: Minimizes total product and travel costs.\n"
                "   * *Convenience Mode*: Prefers single-store purchases to save time.\n"
                "   * *Balanced Mode*: Balances cost-saving splits with store count convenience.\n\n"
                "**Example Prompts to Try:**\n"
                "* \"Plan traditional meals for 3 people for 4 days in Balanced mode.\"\n"
                "* \"List the shopping items for Rs. 5000 budget under Budget mode.\"\n"
                "* \"Plan a weekly vegetarian menu for a family of 5.\""
            )
        }
        
    # Check for shopping list (either explicit keywords, or presence of quantity units without planning verbs)
    shopping_list_words = {"shopping list", "grocery list", "ingredients only", "just items", "list of items", "items to buy", "shopping items"}
    has_quantity_units = any(u in req_lower for u in ["kg", "g ", "ml", "pcs", "piece", "packet", "bottle", "tin", "can "]) or bool(re.search(r'\d+\s*(?:kg|g|ml|l|packets|pieces|eggs|egg)', req_lower))
    
    is_shopping_list = (
        any(w in req_lower for w in shopping_list_words) or 
        (has_quantity_units and not any(w in req_lower for w in ["plan", "meal", "menu", "schedule", "calendar"]))
    )
    
    # Classify as meal_planning vs general_conversation
    meal_words = {"plan", "meal", "recipe", "cook", "menu", "eat", "food", "breakfast", "lunch", "dinner", "curry", "rice", "roti"}
    has_meal_intent = any(w in req_lower for w in meal_words) or any(char.isdigit() for char in req_lower)
    
    intent = "meal_planning"
    if is_shopping_list:
        intent = "shopping_list"
    elif not has_meal_intent:
        intent = "general_conversation"
        
    # Extract params
    budget = 10000.0
    family_size = 4
    days = 7
    shopping_mode = "Balanced"
    reasoning_parts = []
    
    # Budget extraction
    budget_patterns = [
        r'(?:rs\.?|lkr)\s*(\d+(?:,\d+)*(?:\.\d+)?)',
        r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:rs\.?|lkr)',
        r'(?:budget|limit|max|maximum|cost|price)\s*(?:of|is|limit|to\s+be|at)?\s*(?:rs\.?|lkr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)',
        r'(?:under|below|within|less\s+than)\s*(?:rs\.?|lkr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)',
    ]
    for pattern in budget_patterns:
        match = re.search(pattern, req_lower)
        if match:
            val_str = match.group(1).replace(',', '')
            try:
                budget = float(val_str)
                reasoning_parts.append(f"Extracted budget of Rs. {budget:,.2f} from text.")
                break
            except ValueError:
                pass

    if budget == 10000.0:
        all_numbers = re.findall(r'\b\d+(?:,\d+)*(?:\.\d+)?\b', req_lower)
        for num_str in all_numbers:
            val_clean = num_str.replace(',', '')
            try:
                val = float(val_clean)
                if val >= 500.0:
                    budget = val
                    reasoning_parts.append(f"Heuristically extracted standalone large number Rs. {budget:,.2f} as budget.")
                    break
            except ValueError:
                pass
                
    # Family size extraction
    family_patterns = [
        r'(?:family\s+of|feed|for)\s*(\d+)',
        r'(\d+)\s*(?:person|people|member|family|adult|kid|child|pax)'
    ]
    for pattern in family_patterns:
        match = re.search(pattern, req_lower)
        if match:
            try:
                family_size = int(match.group(1))
                reasoning_parts.append(f"Extracted family size of {family_size} from text.")
                break
            except ValueError:
                pass
                
    # Days extraction
    if "week" in req_lower:
        days = 7
        reasoning_parts.append("Determined 7 days coverage based on 'week' keyword.")
    elif "monthly" in req_lower or "month" in req_lower:
        days = 30
        reasoning_parts.append("Determined 30 days coverage based on 'month' keyword.")
    else:
        days_patterns = [
            r'(\d+)\s*(?:day|days)',
            r'for\s+(\d+)\s+days'
        ]
        for pattern in days_patterns:
            match = re.search(pattern, req_lower)
            if match:
                try:
                    days = int(match.group(1))
                    reasoning_parts.append(f"Extracted {days} days duration from text.")
                    break
                except ValueError:
                    pass
                    
    # Shopping mode extraction
    budget_words = ["cheap", "cheapest", "saver", "low cost", "minimal", "save money", "economical", "budget friendly", "budget-friendly", "on a budget", "tight budget"]
    convenience_words = ["quick", "convenience", "convenient", "fast", "single store", "one vendor", "time saver", "delivery", "immediate"]
    
    has_budget_intent = any(word in req_lower for word in budget_words)
    if has_budget_intent:
        shopping_mode = "Budget"
        reasoning_parts.append("Selected 'Budget' mode due to cost-saving terms.")
    elif any(word in req_lower for word in convenience_words):
        shopping_mode = "Convenience"
        reasoning_parts.append("Selected 'Convenience' mode due to time-saving terms.")
    else:
        shopping_mode = "Balanced"
        reasoning_parts.append("Selected 'Balanced' mode by default.")
        
    reasoning = "[Heuristic Parser]: " + " ".join(reasoning_parts) if reasoning_parts else "Default parameters applied via heuristic parser."
    
    ingredients = []
    if intent == "shopping_list":
        ingredients = heuristic_extract_ingredients(user_request)
        reasoning = f"[Heuristic Parser]: Extracted shopping list ingredients directly from request."
    elif intent == "general_conversation":
        reasoning = (
            "I'm here to help you plan meals and optimize grocery shopping in Sri Lanka. "
            "How can I help you today? You can ask me to plan meals for your family or generate an optimized shopping list."
        )
        
    return {
        "intent": intent,
        "budget": budget,
        "family_size": family_size,
        "days": days,
        "shopping_mode": shopping_mode,
        "ingredients": ingredients,
        "reasoning": reasoning
    }


def run_supervisor(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Supervisor Agent node. Classifies intent and extracts parameters.
    """
    user_request = state.get("user_request", "").strip()
    if not user_request:
        return {
            "intent": "general_conversation",
            "budget": 10000.0,
            "family_size": 4,
            "days": 7,
            "shopping_mode": "Balanced",
            "ingredients": [],
            "reasoning": "How can I help you with your meal planning or grocery list today?"
        }

    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from graph.llm import llm
            from langchain_core.prompts import ChatPromptTemplate
            
            structured_llm = llm.with_structured_output(RequestDetails)
            prompt = ChatPromptTemplate.from_messages([
                ("system", f"{SUPERVISOR_SYSTEM_PROMPT}\n\n"
                           f"You must analyze the user message and extract the following details:\n"
                           f"- Classify user intent: greeting, help, meal_planning, shopping_list, or general_conversation.\n"
                           f"- Extract budget (default 10000.0 LKR), family size (default 4), duration in days (default 7), and shopping mode (default Balanced).\n"
                           f"- For shopping_list intent, parse the list of ingredients and quantities they explicitly want to buy.\n"
                           f"- For greeting, help, or general_conversation, write the direct response in the reasoning field.\n"
                           f"  - greeting response: Write the welcome message exactly as instructed.\n"
                           f"  - help response: Explain SmartBasket AI capabilities and give example prompts.\n"
                           f"  - general_conversation response: Respond naturally and ask how you can help, do not plan meals."),
                ("human", "User message: {user_request}")
            ])
            
            chain = prompt | structured_llm
            result = chain.invoke({"user_request": user_request})
            
            formatted_ing = [
                {"name": ing.name, "quantity": ing.quantity}
                for ing in result.ingredients
            ]
            
            return {
                "intent": result.intent,
                "budget": result.budget,
                "family_size": result.family_size,
                "days": result.days,
                "shopping_mode": result.shopping_mode,
                "ingredients": formatted_ing,
                "reasoning": result.reasoning
            }
        except Exception as e:
            fallback = heuristic_intent_and_extraction(user_request)
            fallback["reasoning"] = f"[Gemini Classifier Failed: {e}] {fallback['reasoning']}"
            return fallback
    else:
        return heuristic_intent_and_extraction(user_request)
