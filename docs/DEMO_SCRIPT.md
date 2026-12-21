# CampusBite — 2–3 minute demo script

Speak in a calm product voice. Keep Swiggy on screen language honest: simulated MCP is labelled.

## 0:00–0:20 — The hostel problem

“Five friends in a PG want dinner. One is veg, two will only spend ₹100, nobody wants to pay a full delivery fee five times. WhatsApp turns into a spreadsheet. That’s the order Swiggy never receives.”

Show: landing page hero.

## 0:20–0:50 — Create and join

“Asha opens CampusBite, names the hostel and group, and gets a room code. Bala joins on another phone with his own budget cap. Every wallet stays visible.”

Show: dashboard → create group → join with code → member list with budget bars.

## 0:50–1:20 — Discover + fairness engine

“Instead of dumping a generic menu, we run the Budget Fairness Engine. It reserves GST and a fair delivery share first, then fills each plate without crossing a cap. If someone can’t be fed, we name the conflict and suggest a cheaper dish — we never auto-overcharge.”

Show: AI tab → Recommend combinations → explanation steps → Apply best plan.

## 1:20–1:50 — Cart, confirm, track

“The group cart shows who ordered what and the exact rupee split. Each student confirms their contribution. Tracking starts only after that. This walkthrough is a simulated Swiggy-style journey until Food MCP OAuth is live — we will not fake a real order.”

Show: cart totals, confirm buttons, simulated tracking timeline banner.

## 1:50–2:20 — CampusBite AI + Swiggy MCP

Type: `We are 5 friends. Our budget is ₹100 each. Suggest dinner.`

“The assistant is the same engine, in conversation. Under the hood it maps to official Swiggy Food MCP tools: search_restaurants, menus, cart, coupons, place_food_order, track_food_order — after PKCE OAuth, not with invented tokens.”

## 2:20–2:45 — Why Swiggy should build this

“CampusBite is not a competing delivery network. It is a student-group layer that should increase completed group checkouts, basket size versus five abandoned chats, and retention in hostels — the densest dinner graph in Indian cities.”

Close on slide 4/5 of the deck.

## Do not say

- “Order placed on Swiggy” unless live MCP `place_food_order` actually succeeded.
- Invented survey percentages.
- “We have 62 tools in production” — say “Swiggy Food MCP documents these tools; we call only those.”
