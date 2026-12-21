# CampusBite

**AI-powered smart group food ordering for college students.**  
Competition prototype for Swiggy Food for Thought 2.0 (2026–27).

CampusBite is not a generic delivery clone. It is a **budget-fairness layer** that helps hostel groups agree on one restaurant, stay inside every student’s declared cap, and hand a coherent cart to Swiggy.

Official Swiggy Food MCP docs: [https://mcp.swiggy.com/builders/docs/](https://mcp.swiggy.com/builders/docs/)

## Why this exists

- Students want to order together; WhatsApp cannot split veg rules, wallets and delivery.
- Solo orders multiply delivery fees.
- Swiggy already has restaurants, logistics and Food MCP tools. CampusBite organises the *group decision*.

## What the prototype does

1. Student dashboard — create / join a group with a room code  
2. Member budgets and veg preferences  
3. Restaurant + menu discovery (labelled sample catalog, mapped to MCP tools)  
4. **Budget Fairness Engine** — transparent optimiser, conflicts, cheaper alternatives  
5. Group cart with per-person contribution (integer paise, no silent drift)  
6. Per-member confirmation + simulated tracking (never claimed as a live Swiggy order)  
7. CampusBite AI assistant  
8. Swiggy Food MCP client: OAuth 2.1 PKCE + documented `tools/call` only  

Live MCP stays off until you put a real token in `.env`. The UI shows **Simulated Swiggy Food MCP mode**.

## Stack

- Frontend: React 18 + Vite  
- Backend: Python FastAPI  
- Database: SQLite  
- Tests: pytest (budget maths + group-order API)

## Setup

```bash
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy ..\.env.example .env       # macOS/Linux: cp ../.env.example .env
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Vite proxies `/api` to port 8000.

## Tests

```bash
cd backend
pytest -q
```

## Swiggy Food MCP

| Mode | When | Behaviour |
| --- | --- | --- |
| `simulated` (default) | No OAuth token | Sample campus catalog. Place/track are labelled simulated. |
| `live` | `SWIGGY_MCP_MODE=live` and `SWIGGY_MCP_ACCESS_TOKEN` | JSON-RPC `tools/call` to `POST https://mcp.swiggy.com/food`. Failures return errors. No fake success. |

Auth flow (docs): [Authenticate](https://mcp.swiggy.com/builders/docs/start/authenticate/)

Documented Food tools used as the integration map:

- Discover: `search_restaurants`, `get_restaurant_menu`, `search_menu`, addresses  
- Cart: `update_food_cart`, `get_food_cart`, `flush_food_cart`, `fetch_food_coupons`, `apply_food_coupon`  
- Order: `get_payment_options`, `place_food_order`, `check_payment_status`, `confirm_order`  
- Track: `track_food_order`, `get_food_delivery_status`, `get_food_order_details`, `get_food_orders`

CampusBite does **not** invent tools, credentials, or successful transactions.

Start OAuth locally: `GET /api/mcp/oauth/start` (redirect URI must be allowlisted; `http://localhost` is permitted for development).

## Research honesty

Survey: in-app `/survey` and `docs/SURVEY.md`.  
Results: `docs/RESEARCH.md` — placeholders until you run campus fieldwork. Do not present fictional percentages.

## Submission pack

| File | Purpose |
| --- | --- |
| `presentation/CampusBite_Business_Case.pptx` | 5-slide business case |
| `docs/DEMO_SCRIPT.md` | 2–3 minute video script |
| `docs/SCREENSHOTS.md` | Shot list |
| `docs/DEPLOYMENT.md` | Public hosting |
| `docs/SURVEY.md` | Field survey |

Regenerate the deck:

```bash
cd backend
python scripts/generate_pptx.py
```

## Demo path (judges)

1. Enter as **Asha**, Maple PG. Create group `Floor 3`, budget ₹150, veg.  
2. Copy the room code. Switch student → enter as **Bala**, join with ₹100, any.  
3. AI tab → Recommend → Apply best plan. Read the explanation.  
4. Confirm both contributions (switch student if needed). Lock group.  
5. Tracking shows a **simulated** banner.  
6. Assistant: “We are 5 friends. Our budget is ₹100 each. Suggest dinner.”

## License

Prototype for a student competition. Swiggy, restaurant names in the sample catalog, and MCP are used as a complementary integration case — sample dishes are fictional campus kitchens, not scraped Swiggy listings.
