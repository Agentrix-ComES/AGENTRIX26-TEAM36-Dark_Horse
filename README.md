# AGENTRIX26-TEAM36-Dark_Horse

SmartBasket AI is a multi-agent grocery and meal-planning assistant tailored for Sri Lanka.  
It converts a natural-language request into:

- a structured meal plan,
- an aggregated ingredient list scaled for family size,
- an optimized shopping plan across local vendors.

## Project Overview

The system uses a workflow of specialized agents:

- **Supervisor Agent**: extracts budget, family size, planning days, and shopping mode from user text.
- **Meal Planner Agent**: generates a daily meal schedule using recipe retrieval (RAG) + LLM (or heuristics).
- **Ingredient Parser Agent**: maps recipes to ingredients and scales quantities.
- **Basket Optimizer Agent**: matches ingredients to products and optimizes vendor selection by cost/travel/convenience.
- **Streamlit UI**: chat + dashboard for meals, shopping matrix, and checklist.

## Key Features

- Natural-language input for planning constraints
- Sri Lankan recipe and product context
- RAG-backed recipe retrieval using Chroma
- Cost optimization with store-distance trade-offs
- Fallback heuristics when LLM is unavailable
- Interactive dashboard (meal schedule, pricing matrix, checklist)

## Architecture (Textual)

### Runtime Layers

- **Presentation Layer**
  - Streamlit app receives user query and displays results.
- **Orchestration Layer**
  - LangGraph runs a sequential pipeline:
    - `supervisor -> meal_planner -> ingredient_parser -> basket_optimizer`
- **Intelligence Layer**
  - Gemini model for structured extraction/generation/explanations
  - Heuristic fallback logic in each critical stage
- **Data & Retrieval Layer**
  - JSON datasets: recipes, products, vendors
  - Chroma vector store built from recipes
- **Configuration Layer**
  - Environment variables via `.env` (notably `GEMINI_API_KEY`)

### End-to-End Flow

1. User submits request in the UI.
2. Supervisor extracts constraints.
3. Meal planner retrieves recipe candidates and generates plan.
4. Ingredient parser aggregates and scales grocery needs.
5. Basket optimizer computes best vendor allocation and final cost.
6. UI renders plan, item-level price comparison, and checklist.

## Data Model (ER Information)

### Core Entities

- **UserRequest**
  - `user_request` (text)
- **PlanContext**
  - `budget`, `family_size`, `days`, `shopping_mode`, `reasoning`
- **Recipe**
  - `name`, `ingredients[]`, `cost_level`, `protein_level`, `vegetarian`
- **MealPlanItem**
  - `day`, `meal`, `recipe`
- **IngredientItem**
  - `name`, `quantity`
- **Product**
  - `name`, `category`, `prices {vendor_name: price}`
- **Vendor**
  - `name`, `distance`, `rating`
- **ShoppingPlanItem**
  - `ingredient`, `quantity`, `matched_product`, `vendor`, `price`, `all_prices`
- **ShoppingPlan**
  - `items[]`, `stores_visited[]`, `product_cost`, `travel_cost`, `total_cost`

### Main Relationships

- One **UserRequest** produces one **PlanContext**
- One **PlanContext** produces many **MealPlanItems**
- Each **MealPlanItem** references one **Recipe** name
- Many **MealPlanItems** contribute to many **IngredientItems** (aggregated)
- Each **IngredientItem** is matched to one **Product** in optimization output
- One **Product** contains prices for many **Vendors**
- One optimization run yields one **ShoppingPlan** with many **ShoppingPlanItems**

## Use Case Model (Textual)

### Primary Actor

- **End User**

### Supporting Systems

- Gemini LLM service
- Local data store (recipes/products/vendors)
- Chroma vector store

### Main Use Cases

1. **Submit planning request**
   - User provides budget/family/days/preferences in free text.
2. **Extract constraints**
   - System derives structured planning parameters.
3. **Generate meal plan**
   - System proposes breakfast/lunch/dinner per day.
4. **Generate ingredient checklist**
   - System scales and aggregates quantities.
5. **Optimize shopping basket**
   - System selects store assignments minimizing objective cost.
6. **Review dashboard output**
   - User inspects meals, total cost, store coverage, and item matrix.
7. **Interact with checklist**
   - User marks available-at-home items for practical shopping preparation.

## Repository Structure

```text
smartbasket-ai/
  agents/
    supervisor_agent.py
    meal_planner_agent.py
    ingredient_agent.py
    basket_optimizer_agent.py
  data/
    recipes.json
    products.json
    vendors.json
    chroma_db/
  graph/
    llm.py
    state.py
    workflow.py
  prompts/
    templates.py
  rag/
    build_vector_store.py
  ui/
    app.py
  requirements.txt
```
## Setup

### Prerequisites
- Python 3.10+
- pip
- Optional: Google Gemini API key for LLM-powered behaviour

### Installation
```bash
cd smartbasket-ai
python -m venv .venv
```
Activate venv (Windows Powershell)
```bash
.venv\Scripts\Activate.ps1
```
Install dependencies
```bash
pip install -r requirements.txt
```
Environment Variables
Create a .env file inside smartbasket-ai/:
```text
GEMINI_API_KEY=your_actual_key_here
```
If GEMINI_API_KEY is missing, the system still runs with heuristic fallbacks.

## Build Vector Store (RAG)
Run once (or when recipe data changes):
```bash
python -m rag.build_vector_store
```
This creates/updates persisted Chroma data in data/chroma_db.

## Run the Application
```bash
streamlit run ui/app.py
```
Open the local Streamlit URL shown in terminal.

### Example Prompts
- Plan healthy meals for a family of 4 for 5 days under Rs. 5000 using Balanced mode.
- Suggest low-budget vegetarian meals for 2 people for 3 days.
- Plan weekly meals with chicken for 5 people in Convenience mode.

### Shopping Modes
- Budget: strongest preference for minimizing direct spend
- Balanced: trade-off between cost and practical multi-store usage
- Convenience: discourages multi-store shopping (single-store bias)

### Notes
- Product prices and vendor distances are static sample values from local JSON.
- Matching from ingredient names to products is heuristic and may need domain tuning.
- LLM responses are structured through Pydantic schemas for predictable outputs.

### Troubleshooting
- If vector retrieval fails:
    - ensure dependencies are installed,
    - rerun vector-store build command.
- If Gemini calls fail:
    - verify .env key,
    - app will continue in heuristic mode.
- If Streamlit import errors appear:
    - confirm venv activation and pip install -r requirements.txt.

### Future Improvements
- Dynamic quantity-aware product pricing (unit normalization)
- Improved ingredient-product semantic matching
- User pantry subtraction that recalculates total cost in real time
- Persistent user profiles and preference history
- Expanded vendor network and delivery-time optimization