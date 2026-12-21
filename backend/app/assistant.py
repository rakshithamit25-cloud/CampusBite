"""CampusBite AI — conversational layer over the fairness engine.

Uses a local parser plus the optimiser. Optional OpenAI if a key is present.
Never claims a live Swiggy order was placed.
"""

from __future__ import annotations

import re

from .money import format_inr, inr_to_paise, paise_to_inr
from .optimizer import ItemInput, MemberInput, optimise_restaurant, result_to_dict


def parse_intent(message: str) -> dict:
    text = message.lower()
    people = 4
    match = re.search(r"(\d+)\s*(friends|people|students|of us|members)", text)
    if match:
        people = int(match.group(1))
    budget = 150
    match = re.search(r"(?:₹|rs\.?\s*|inr\s*)(\d{2,4})", text)
    if not match:
        match = re.search(r"(\d{2,4})\s*(each|per person|budget)", text)
    if match:
        budget = int(match.group(1))
    preference = "any"
    if "jain" in text:
        preference = "veg"
    elif re.search(r"\bveg\b", text) and "non" not in text:
        preference = "veg"
    elif "non-veg" in text or "nonveg" in text or "non veg" in text:
        preference = "nonveg"
    cuisine = ""
    for word in ("biryani", "pizza", "chinese", "burger", "thali", "roll", "dosa", "maggi"):
        if word in text:
            cuisine = word
            break
    return {
        "people": max(2, min(people, 12)),
        "budget_inr": max(40, min(budget, 1000)),
        "preference": preference,
        "cuisine": cuisine,
    }


def suggest_for_prompt(message: str, restaurants: list[dict], menus: dict[str, list[dict]]) -> dict:
    intent = parse_intent(message)
    members = [
        MemberInput(
            student_id=i + 1,
            name=f"Friend {i + 1}",
            budget_paise=inr_to_paise(intent["budget_inr"]),
            preference=intent["preference"],
        )
        for i in range(intent["people"])
    ]
    ranked = []
    for restaurant in restaurants:
        if intent["cuisine"] and intent["cuisine"] not in (restaurant.get("cuisine", "") + restaurant.get("name", "")).lower():
            if intent["cuisine"] not in " ".join(item["name"] for item in menus.get(restaurant["id"], [])).lower():
                continue
        items = [
            ItemInput(
                id=item["id"],
                name=item["name"],
                price_paise=item["price_paise"],
                is_veg=item["is_veg"],
                category=item.get("category", ""),
                shareable=item.get("shareable", False),
                tags=item.get("tags", ""),
            )
            for item in menus.get(restaurant["id"], [])
        ]
        if not items:
            continue
        result = optimise_restaurant(
            members,
            items,
            restaurant["id"],
            restaurant["name"],
            restaurant.get("delivery_paise", 4000),
        )
        ranked.append(result)
    ranked.sort(key=lambda r: (not r.feasible, -r.fairness_score, r.group_total_paise))
    if not ranked:
        reply = (
            "I couldn't match that request to the current campus catalog. "
            "Try a cuisine like biryani, pizza, thali or rolls, and a per-person budget."
        )
        return {"reply": reply, "intent": intent, "plan": None, "simulated": True}

    best = ranked[0]
    payload = result_to_dict(best)
    conflict_text = ""
    if best.conflicts:
        conflict_text = " Conflicts: " + " ".join(c["message"] for c in best.conflicts)
    reply = (
        f"I'll find combinations for {intent['people']} students at "
        f"{format_inr(inr_to_paise(intent['budget_inr']))} each"
        f"{' (veg)' if intent['preference'] == 'veg' else ''}. "
        f"Best fit: {best.restaurant_name}. {best.explanation}"
        f"{conflict_text} "
        "This recommendation uses CampusBite's Budget Fairness Engine on labelled sample menus "
        "unless a live Swiggy MCP session is connected."
    )
    return {"reply": reply, "intent": intent, "plan": payload, "simulated": True}


def fallback_chat(message: str, group_context: dict | None = None) -> str:
    text = message.lower()
    if "why" in text and ("recommend" in text or "this" in text):
        return (
            "The engine reserves delivery + GST first, then fills each plate with the highest-value "
            "dish that still fits that student's leftover budget. It never auto-overspends."
        )
    if "coupon" in text or "offer" in text:
        return (
            "Coupon discovery maps to Swiggy Food MCP tool `fetch_food_coupons` after a live cart exists. "
            "In simulated mode I can only estimate group delivery savings, not live Swiggy offers."
        )
    if group_context:
        total = group_context.get("group_total_inr")
        if total is not None:
            return (
                f"Your current group quote is ₹{total:.2f}. Open the optimiser tab to see each "
                f"student's contribution and any budget conflicts."
            )
    return (
        "Tell me group size, per-person budget and veg/non-veg. Example: "
        "'We are 5 friends. Our budget is ₹100 each. Suggest dinner.'"
    )
