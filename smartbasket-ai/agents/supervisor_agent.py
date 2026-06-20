"""
Supervisor Agent for orchestrating the SmartBasket AI workflow.
Extracts user constraints and preferences from free-text requests.
"""
import os
import re
from typing import Dict, Any, Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Import system prompt template
try:
    from prompts.templates import SUPERVISOR_SYSTEM_PROMPT
except ImportError:
    SUPERVISOR_SYSTEM_PROMPT = (
        "You are the Supervisor Agent for SmartBasket AI, a grocery and meal planning assistant for Sri Lanka. "
        "Your task is to analyze the user request and extract key constraints."
    )

# Load environment variables
load_dotenv()


class RequestDetails(BaseModel):
    """
    Structured extraction of user preferences and constraints from their grocery request.
    """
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
        description="The shopping mode preference: Budget (minimizing cost), Convenience (saving time, single vendor), Balanced (good price and quality). Default is Balanced.",
        default="Balanced"
    )
    reasoning: str = Field(
        description="Brief explanation of how the constraints and shopping mode were derived from the user request."
    )


def heuristic_extraction(user_request: str) -> dict:
    """
    Fallback regex and keyword-based extraction when LLM is unavailable or fails.
    """
    req_lower = user_request.lower()
    
    # Default values
    budget = 10000.0
    family_size = 4
    days = 7
    shopping_mode = "Balanced"
    reasoning_parts = []
    
    # 1. Budget extraction (looks for Rs. 15000, 15,000 LKR, LKR 10000, under 5000, max 8000, etc.)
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

    # Heuristic fallback: if budget is still the default (10000.0), look for any standalone number >= 500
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
                
    # 2. Family size extraction (looks for family of 4, feed 3 people, etc.)
    family_patterns = [
        r'(?:family\s+of|feed|for)\s*(\d+)',
        r'(\d+)\s*(?:person|people|member|family|adult|kid|child)'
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
                
    # 3. Days extraction (looks for 7 days, 1 week, weekly, etc.)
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
                    
    # 4. Shopping mode extraction
    budget_words = ["cheap", "cheapest", "saver", "low cost", "minimal", "save money", "economical", "budget friendly", "budget-friendly", "on a budget", "tight budget"]
    convenience_words = ["quick", "convenience", "convenient", "fast", "single store", "one vendor", "time saver", "delivery", "immediate"]
    
    has_budget_intent = any(word in req_lower for word in budget_words)
    if not has_budget_intent and "budget" in req_lower:
        for match in re.finditer(r'\bbudget\b', req_lower):
            before = req_lower[:match.start()]
            after = req_lower[match.end():]
            
            is_preceded_by_limit_key = bool(re.search(r'\b(?:my|the|total|max|maximum|lkr|rs)\s*$', before))
            is_followed_by_limit_key = bool(re.search(r'^\s*(?:is|of|limit|constraint|to\s+be)\b', after))
            
            if not (is_preceded_by_limit_key or is_followed_by_limit_key):
                has_budget_intent = True
                break

    if has_budget_intent:
        shopping_mode = "Budget"
        reasoning_parts.append("Selected 'Budget' mode due to cost-saving terms in request.")
    elif any(word in req_lower for word in convenience_words):
        shopping_mode = "Convenience"
        reasoning_parts.append("Selected 'Convenience' mode due to time-saving or single-store terms in request.")
    else:
        shopping_mode = "Balanced"
        reasoning_parts.append("Selected 'Balanced' mode as no strong cost or convenience constraints were identified.")
        
    reasoning = "[Heuristic Parser]: " + " ".join(reasoning_parts) if reasoning_parts else "Default parameters applied via heuristic parser."
    
    return {
        "budget": budget,
        "family_size": family_size,
        "days": days,
        "shopping_mode": shopping_mode,
        "reasoning": reasoning
    }


def run_supervisor(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Supervisor Agent that reads the user request, extracts budget, family size,
    number of days, and determines the shopping mode.

    Args:
        state: The current graph state containing 'user_request'.

    Returns:
        The updated state with extracted parameters.
    """
    user_request = state.get("user_request", "").strip()
    if not user_request:
        # If no user request is provided, apply defaults
        return {
            "budget": 10000.0,
            "family_size": 4,
            "days": 7,
            "shopping_mode": "Balanced",
            "reasoning": "No user request provided; default state initialized."
        }

    # Check for Gemini API Key to use Structured LLM Extraction
    api_key = os.environ.get("GEMINI_API_KEY")
    
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from graph.llm import llm
            from langchain_core.prompts import ChatPromptTemplate
            
            # Bind the structured output schema to the shared Gemini instance
            structured_llm = llm.with_structured_output(RequestDetails)
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", SUPERVISOR_SYSTEM_PROMPT),
                ("human", "Analyze this request and extract constraints: {user_request}")
            ])
            
            chain = prompt | structured_llm
            result = chain.invoke({"user_request": user_request})
            
            return {
                "budget": result.budget,
                "family_size": result.family_size,
                "days": result.days,
                "shopping_mode": result.shopping_mode,
                "reasoning": f"[Gemini 2.5 Flash Extraction]: {result.reasoning}"
            }
            
        except Exception as e:
            # If LLM execution fails, gracefully log and fall back to heuristics
            fallback_data = heuristic_extraction(user_request)
            fallback_data["reasoning"] = f"[Gemini Failed - {str(e)}] {fallback_data['reasoning']}"
            return fallback_data
    else:
        # Fall back to regex/heuristic extraction
        return heuristic_extraction(user_request)
