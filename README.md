# SmartBasket AI

SmartBasket AI is a LangGraph-powered grocery planning and vendor marketplace demo for Sri Lanka. It combines a genuinely conversational chatbot, Gemini-generated meal planning, deterministic basket optimization, location-aware travel cost, vendor price publishing, and CSV catalog ingestion in one FastAPI application.

## Agent workflow

The Supervisor first classifies intent:

- Greetings and ordinary questions route to the **Conversation Agent** without creating an unwanted plan. Session facts such as the user's name are remembered in SQLite.
- Planning requests follow `Supervisor -> Gemini Meal Planner -> Ingredient Parser -> Basket Optimizer -> Vendor Recommender -> Response Composer`.

- **Supervisor** uses structured Gemini extraction, with a validated offline parser for greetings, weeks, budget, family size, diet, and optimization mode.
- **Meal Planner** uses Gemini to create varied meals grounded exclusively in the SQL product catalog. The offline fallback also contains varied localized meals.
- **Ingredient Parser** scales and aggregates quantities for the household.
- **Basket Optimizer** evaluates product cost plus estimated return travel cost.
- **Vendor Recommender** creates the ranked split-vendor route.
- **Response Composer** returns the unified chatbot answer.

## Security

Before running, copy `.env.example` to `.env` and fill it in. **`.env` is not tracked by git** - never commit it.

- `GEMINI_API_KEY` - your Gemini key.
- `ADMIN_API_KEY` - shared secret for marketplace writes. Generate with
  `python -c "import secrets; print(secrets.token_urlsafe(24))"`.
  If it is unset, vendor/price/scraper endpoints return **503** rather than being publicly writable.

Access model:

- **Marketplace writes** (`POST /api/vendors`, `POST /api/prices`, `POST /shop-owner/update-price`,
  `POST /api/scraper/run`) require the `X-Admin-Key` header. Paste the key once in the
  Vendor studio -> Admin access card; it is kept in browser storage only.
- **Chats** are scoped to an opaque per-browser `X-Owner-Token`. A visitor can only list, read,
  continue or delete their own conversations; everyone else gets `404`. Chats created before this
  scoping existed have no owner and are unreachable by design.
- **Rate limits**: 15 chats/min and 60 writes/min per caller, returning `429` with `Retry-After`.
- Messages are capped at 2000 characters. Internal exception text is never returned to clients.
- Deleting a chat now also deletes its remembered facts and agent traces.

## Run locally

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Persistence

SQLite stores vendors, products, recipes, current prices, price history, chat sessions, chat messages, agent execution traces, and scraper import runs in `grocery.db`.

Demo scraper feeds are in `data/demo_feeds/`. Run them from the **Scraper lab** in the UI; the importer can create missing vendors/products and update existing prices while retaining a price audit trail.

## Main API routes

- `POST /api/chat` - run the complete LangGraph workflow
- `GET /api/chats` - list saved conversations
- `POST /api/vendors` - register a marketplace vendor
- `POST /api/prices` - publish or update a vendor price
- `POST /api/scraper/run` - ingest a bundled demo CSV
- `GET /api/agent-runs` - inspect persisted node executions
- `GET /api/dashboard` - marketplace summary

The original planning and AI-report routes are retained for compatibility.
